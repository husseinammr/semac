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
        s = db.query(EmergencySession).first()
        s.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert client.get("/api/patients/P-1001", headers=h).status_code == 403
    with SessionLocal() as db:
        assert db.query(EmergencySession).first().status == "expired"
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
