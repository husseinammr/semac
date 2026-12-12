from datetime import timedelta
from app.db import SessionLocal
from app.models import EmergencySession, AuditLog
from app.util import utcnow

# dr.ahmed owns P-1001; dr.sara (emergency) owns P-1010 only.


def activate(client, h, code="P-1001", rt="unconscious", text=""):
    return client.post("/api/emergency/activate", json={"patient_code": code, "reason_type": rt, "reason_text": text}, headers=h)


def test_assigned_doctor_sees_full_record(client, login):
    r = client.get("/api/patients/P-1001", headers=login("dr.ahmed"))
    assert r.status_code == 200 and r.json()["mode"] == "full" and r.json()["patient"]["history"]


def test_unassigned_doctor_denied_and_logged(client, login):
    r = client.get("/api/patients/P-1001", headers=login("dr.zainab"))
    assert r.status_code == 403
    assert r.json()["detail"]["can_emergency"] is False
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(event="access_denied", patient_code="P-1001").count() >= 1


def test_normal_doctor_cannot_activate_emergency(client, login):
    assert activate(client, login("dr.zainab")).status_code == 403


def test_emergency_returns_only_emergency_sections(client, login):
    h = login("dr.sara")
    assert client.get("/api/patients/P-1001", headers=h).status_code == 403
    assert activate(client, h).status_code == 200
    r = client.get("/api/patients/P-1001", headers=h)
    assert r.status_code == 200 and r.json()["mode"] == "emergency"
    p = r.json()["patient"]
    assert "history" not in p and "age" not in p
    assert p["blood_type"] and "allergies" in p and "medications" in p and "chronic" in p and "warnings" in p
    assert r.json()["session"]["remaining_seconds"] > 0


def test_other_reason_requires_text(client, login):
    assert activate(client, login("dr.sara"), rt="other", text="").status_code == 400


def test_session_expires_and_blocks_access(client, login):
    h = login("dr.sara")
    activate(client, h)
    with SessionLocal() as db:
        s = db.query(EmergencySession).filter_by(status="active").one()
        sid = s.id
        s.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert client.get("/api/patients/P-1001", headers=h).status_code == 403
    with SessionLocal() as db:
        assert db.get(EmergencySession, sid).status == "expired"
        assert db.query(AuditLog).filter_by(event="emergency_expired").count() >= 1


def test_extension_limit_is_two(client, login):
    h = login("dr.sara")
    sid = activate(client, h).json()["id"]
    for _ in range(2):
        assert client.post(f"/api/emergency/{sid}/extend", json={"reason": "المريض لا يزال حرجاً"}, headers=h).status_code == 200
    assert client.post(f"/api/emergency/{sid}/extend", json={"reason": "مرة ثالثة"}, headers=h).status_code == 400
    assert client.post(f"/api/emergency/{sid}/extend", json={"reason": ""}, headers=h).status_code == 400


def test_admin_revoke_blocks_access(client, login):
    h = login("dr.sara")
    sid = activate(client, h).json()["id"]
    ha = login("admin")
    assert len(client.get("/api/admin/emergency-sessions", headers=ha).json()) == 1
    assert client.post(f"/api/admin/emergency-sessions/{sid}/revoke", headers=ha).status_code == 200
    assert client.get("/api/patients/P-1001", headers=h).status_code == 403


def test_admin_and_auditor_cannot_read_medical_records(client, login):
    assert client.get("/api/patients/P-1001", headers=login("admin")).status_code == 403
    assert client.get("/api/patients/P-1001", headers=login("auditor")).status_code == 403
    assert client.get("/api/admin/users", headers=login("auditor")).status_code == 403
    assert client.get("/api/audit", headers=login("dr.ahmed")).status_code == 403


def test_hash_chain_detects_tampering_and_restore(client, login):
    ha = login("auditor")
    client.get("/api/patients/P-1001", headers=login("dr.zainab"))
    assert client.get("/api/audit/verify", headers=ha).json()["ok"] is True
    t = client.post("/api/audit/simulate-tamper", headers=ha).json()
    v = client.get("/api/audit/verify", headers=ha).json()
    assert v["ok"] is False and v["broken_at"] == t["record_id"]
    client.post("/api/audit/restore", headers=ha)
    assert client.get("/api/audit/verify", headers=ha).json()["ok"] is True


def test_suspicious_alert_after_many_activations(client, login):
    h = login("dr.sara")
    for code in ["P-1001", "P-1002", "P-1003", "P-1004"]:
        assert activate(client, h, code).status_code == 200
    alerts = client.get("/api/audit/alerts", headers=login("auditor")).json()
    assert any("الطارئ" in a["title"] for a in alerts)


def test_no_token_rejected(client):
    assert client.get("/api/patients").status_code == 401


def test_reset_demo_restores_initial_state(client, login):
    h = login("dr.sara")
    activate(client, h)
    ha = login("admin")
    client.put("/api/admin/settings", json={"emergency_minutes": 1}, headers=ha)
    assert client.post("/api/admin/reset-demo", headers=login("dr.ahmed")).status_code == 403
    assert client.post("/api/admin/reset-demo", headers=ha).status_code == 200
    assert client.get("/api/admin/emergency-sessions", headers=ha).json() == []
    assert client.get("/api/admin/settings", headers=ha).json()["emergency_minutes"] == 10
    assert client.get("/api/audit/verify", headers=login("auditor")).json()["ok"] is True


def test_expanded_demo_data(client, login):
    ha = login("admin")
    users = client.get("/api/admin/users", headers=ha).json()
    docs = [u for u in users if u["role"] in ("doctor", "emergency_doctor")]
    assert len(docs) == 10 and all(u["department"] for u in docs)
    from collections import Counter
    c = Counter(u["department"] for u in docs)
    assert c == {"الطوارئ": 3, "الباطنية": 2, "القلبية": 2, "الأطفال": 2, "الجراحة": 1}
    pts = client.get("/api/admin/patients", headers=ha).json()
    assert [p["code"] for p in pts] == [f"P-{n}" for n in range(1001, 1031)]
    # original accounts and ownership preserved
    assert client.get("/api/patients/P-1001", headers=login("dr.ahmed")).json()["mode"] == "full"
    assert client.get("/api/patients/P-1010", headers=login("dr.sara")).json()["mode"] == "full"
    assert client.get("/api/patients/P-1030", headers=login("dr.rana")).json()["mode"] == "full"


def test_seeded_history_chain_and_suspicious_alert(client, login):
    ha = login("auditor")
    assert client.get("/api/audit/verify", headers=ha).json()["ok"] is True
    logs = client.get("/api/audit", headers=ha).json()
    assert len(logs) > 60
    assert {"login", "access_granted", "access_denied", "emergency_activated", "emergency_extended", "emergency_expired", "emergency_revoked"} <= {l["event"] for l in logs}
    alerts = client.get("/api/audit/alerts", headers=ha).json()
    assert len(alerts) == 1 and "د. رنا" in alerts[0]["message"] and "5 مرات" in alerts[0]["message"]


def test_smart_search_by_condition_and_allergy(client, login):
    h = login("dr.ahmed")  # P-1001 diabetes+penicillin, P-1002 thyroid, P-1003 AF
    assert [p["code"] for p in client.get("/api/patients?q=السكري", headers=h).json()] == ["P-1001"]
    assert [p["code"] for p in client.get("/api/patients?q=بنسلين", headers=h).json()] == ["P-1001"]
    assert [p["code"] for p in client.get("/api/patients?q=warfarin", headers=h).json()] == ["P-1003"]
    assert client.get("/api/patients?q=الربو", headers=h).json() == []  # asthma patients belong to others


def test_emergency_card_needs_access_and_is_audited(client, login):
    assert client.post("/api/patients/P-1001/card", headers=login("dr.zainab")).status_code == 403
    r = client.post("/api/patients/P-1001/card", headers=login("dr.ahmed"))
    assert r.status_code == 200 and "history" not in r.json() and r.json()["blood_type"]
    h = login("dr.sara")
    assert client.post("/api/patients/P-1001/card", headers=h).status_code == 403
    activate(client, h)
    assert client.post("/api/patients/P-1001/card", headers=h).status_code == 200
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(event="card_printed").count() == 2


def test_audit_stats_and_csv_export(client, login):
    ha = login("auditor")
    s = client.get("/api/audit/stats", headers=ha).json()
    assert len(s["per_day"]) == 7 and s["top_emergency"][0]["name"].startswith("د. رنا")
    assert 0 < s["denial_rate"] < 100
    r = client.get("/api/audit/export.csv", headers=ha)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "last_chain_hash" in r.text and "emergency_activated" in r.text
    assert client.get("/api/audit/export.csv", headers=login("dr.ahmed")).status_code == 403


def test_account_locks_after_five_failed_logins(client, login):
    for _ in range(5):
        assert client.post("/api/auth/login", json={"username": "dr.omar", "password": "wrong"}).status_code == 401
    r = client.post("/api/auth/login", json={"username": "dr.omar", "password": "demo1234"})
    assert r.status_code == 429
    login("dr.hassan")  # other accounts are not affected
    alerts = client.get("/api/audit/alerts", headers=login("auditor")).json()
    assert any("dr.omar" in a["message"] for a in alerts)


def test_emergency_review_flow(client, login):
    h, ha = login("dr.sara"), login("auditor")
    sid = activate(client, h).json()["id"]
    text = {"text": "المريض فاقد للوعي واحتجت فصيلة الدم والحساسية"}
    assert client.post(f"/api/emergency/{sid}/justify", json=text, headers=h).status_code == 400  # still active
    client.post(f"/api/admin/emergency-sessions/{sid}/revoke", headers=login("admin"))
    assert client.post(f"/api/emergency/{sid}/justify", json={"text": "قصير"}, headers=h).status_code == 400
    assert client.post(f"/api/emergency/{sid}/justify", json=text, headers=login("dr.ali")).status_code == 404
    assert client.post(f"/api/emergency/{sid}/justify", json=text, headers=h).status_code == 200
    assert client.post(f"/api/audit/reviews/{sid}", json={"approve": False}, headers=ha).status_code == 400  # note needed
    assert client.post(f"/api/audit/reviews/{sid}", json={"approve": False, "note": "المبرر غير كافٍ"}, headers=ha).status_code == 200
    assert client.post(f"/api/emergency/{sid}/justify", json=text, headers=h).status_code == 200  # resubmit
    assert client.post(f"/api/audit/reviews/{sid}", json={"approve": True}, headers=ha).status_code == 200
    mine = client.get("/api/emergency/reviews/mine", headers=h).json()
    assert [x for x in mine if x["id"] == sid][0]["review_status"] == "approved"
    assert client.get("/api/audit/verify", headers=ha).json()["ok"] is True


def test_assigned_doctor_is_notified(client, login):
    activate(client, login("dr.sara"), "P-1001")
    mine = client.get("/api/emergency/notifications", headers=login("dr.ahmed")).json()
    assert any(n["patient_code"] == "P-1001" and "سارة" in n["doctor"] for n in mine)
    other = client.get("/api/emergency/notifications", headers=login("dr.zainab")).json()
    assert all(n["patient_code"] != "P-1001" for n in other)


def test_recomputing_hash_without_secret_is_detected(client):
    import hashlib, json
    from app.audit import verify_chain
    with SessionLocal() as db:
        r = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
        r.details = "forged"
        r.hash = hashlib.sha256(json.dumps([r.prev_hash, r.ts, r.actor_id, r.actor_name, r.patient_code, r.event, r.details],
                                           ensure_ascii=False).encode()).hexdigest()
        rid = r.id
        db.commit()
    with SessionLocal() as db:
        assert verify_chain(db) == {"ok": False, "broken_at": rid}


def test_security_headers(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
