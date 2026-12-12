from datetime import datetime, timedelta
import csv, io
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import require_roles
from ..models import User, AuditLog, Setting, EmergencySession, EmergencyReview
from ..emergency_core import expire_stale, review_rows
from ..audit import log_event
from pydantic import BaseModel
from fastapi import HTTPException
from ..audit import verify_chain
from ..util import utcnow
import json

router = APIRouter(prefix="/api/audit", tags=["audit"])
aud = require_roles("auditor")


def rec(r: AuditLog, depts: dict) -> dict:
    return {"id": r.id, "ts": r.ts, "actor_id": r.actor_id, "actor_name": r.actor_name, "actor_department": depts.get(r.actor_id, ""),
            "patient_code": r.patient_code, "event": r.event, "details": r.details, "hash": r.hash, "prev_hash": r.prev_hash}


def _filtered(db, actor_id, patient, event, date_from, date_to):
    qy = db.query(AuditLog)
    if actor_id:
        qy = qy.filter(AuditLog.actor_id == actor_id)
    if patient:
        qy = qy.filter(AuditLog.patient_code.contains(patient.strip()))
    if event:
        qy = qy.filter(AuditLog.event == event)
    if date_from:
        qy = qy.filter(AuditLog.ts >= date_from)
    if date_to:
        qy = qy.filter(AuditLog.ts <= date_to + "T23:59:59Z")
    return qy


@router.get("")
def list_logs(actor_id: int | None = None, patient: str = "", event: str = "", date_from: str = "", date_to: str = "",
              u: User = Depends(aud), db: Session = Depends(get_db)):
    depts = {x.id: x.department for x in db.query(User).all()}
    rows = _filtered(db, actor_id, patient, event, date_from, date_to).order_by(AuditLog.id.desc()).limit(500).all()
    return [rec(r, depts) for r in rows]


EVENT_AR = {"login": "دخول", "login_failed": "دخول فاشل", "access_granted": "وصول عادي", "access_denied": "وصول مرفوض",
            "emergency_activated": "تفعيل طوارئ", "emergency_access": "وصول طارئ", "emergency_extended": "تمديد",
            "emergency_expired": "انتهاء", "emergency_revoked": "إلغاء", "settings_changed": "تغيير إعدادات", "card_printed": "طباعة بطاقة",
            "login_locked": "قفل حساب", "review_submitted": "إرسال مبرر", "review_approved": "اعتماد مبرر", "review_rejected": "رفض مبرر"}


@router.get("/export.csv")
def export_csv(actor_id: int | None = None, patient: str = "", event: str = "", date_from: str = "", date_to: str = "",
               u: User = Depends(aud), db: Session = Depends(get_db)):
    depts = {x.id: x.department for x in db.query(User).all()}
    rows = _filtered(db, actor_id, patient, event, date_from, date_to).order_by(AuditLog.id).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "time_utc", "user", "department", "patient", "event", "event_ar", "details", "prev_hash", "hash"])
    for r in rows:
        w.writerow([r.id, r.ts, r.actor_name, depts.get(r.actor_id, ""), r.patient_code, r.event, EVENT_AR.get(r.event, r.event), r.details, r.prev_hash, r.hash])
    last = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    w.writerow([])
    w.writerow(["# last_chain_hash", last.hash if last else "", "chain_ok", verify_chain(db)["ok"], "exported_by", u.full_name])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="semac_audit_log.csv"'})


@router.get("/stats")
def stats(u: User = Depends(aud), db: Session = Depends(get_db)):
    """Numbers for the auditor charts: last 7 days."""
    today = utcnow().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    per = {d.isoformat(): {"date": d.isoformat(), "access": 0, "denied": 0, "emergency": 0} for d in days}
    rows = db.query(AuditLog).filter(AuditLog.ts >= days[0].isoformat()).all()
    depts = {x.id: x.department for x in db.query(User).all()}
    top: dict = {}
    t = {"access_granted": 0, "access_denied": 0, "emergency_access": 0, "emergency_activated": 0}
    for r in rows:
        if r.event in t:
            t[r.event] += 1
        bucket = per.get(r.ts[:10])
        if bucket is not None:
            if r.event == "access_granted":
                bucket["access"] += 1
            elif r.event == "access_denied":
                bucket["denied"] += 1
            elif r.event == "emergency_activated":
                bucket["emergency"] += 1
        if r.event == "emergency_activated":
            k = (r.actor_name, depts.get(r.actor_id, ""))
            top[k] = top.get(k, 0) + 1
    attempts = t["access_granted"] + t["access_denied"] + t["emergency_access"]
    return {"per_day": list(per.values()),
            "top_emergency": [{"name": n, "department": d, "count": c} for (n, d), c in sorted(top.items(), key=lambda x: -x[1])[:5]],
            "denial_rate": round(100 * t["access_denied"] / attempts, 1) if attempts else 0.0,
            "totals": {"granted": t["access_granted"], "denied": t["access_denied"], "emergency": t["emergency_activated"], "attempts": attempts}}


@router.get("/actors")
def actors(u: User = Depends(aud), db: Session = Depends(get_db)):
    return [{"id": x.id, "name": x.full_name, "department": x.department}
            for x in db.query(User).filter(User.role.in_(["doctor", "emergency_doctor"])).all()]


def _clusters(rows, limit: int):
    """Sliding 1-hour window: yield (first_row, count) for each burst with at least `limit` events."""
    rows = sorted(rows, key=lambda r: r.ts)
    times = [datetime.fromisoformat(r.ts.rstrip("Z")) for r in rows]
    i = 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and times[j + 1] - times[i] <= timedelta(hours=1):
            j += 1
        if j - i + 1 >= limit:
            yield rows[i], j - i + 1
            i = j + 1
        else:
            i += 1


@router.get("/alerts")
def alerts(u: User = Depends(aud), db: Session = Depends(get_db)):
    """Suspicious patterns over the last 7 days: >3 emergency activations or >=3 denials within one hour."""
    since = (utcnow() - timedelta(days=7)).isoformat() + "Z"
    recent = db.query(AuditLog).filter(AuditLog.ts >= since).all()
    by: dict = {}
    for r in recent:
        if r.event == "login_locked":
            by.setdefault((r.event, r.actor_name), []).append(r)
        if r.event in ("emergency_activated", "access_denied"):
            by.setdefault((r.event, r.actor_name), []).append(r)
    out = []
    for (event, name), rows in by.items():
        if event == "emergency_activated":
            for first, n in _clusters(rows, 4):
                out.append({"severity": "high", "title": "إفراط في الوصول الطارئ", "when": first.ts,
                            "message": f"{name} فعّل الطوارئ {n} مرات خلال ساعة (الحد 3) — بدءاً من {first.ts[:16].replace('T', ' ')}"})
        elif event == "login_locked":
            out.append({"severity": "high", "title": "محاولة تخمين كلمة مرور", "when": rows[-1].ts,
                        "message": f"تم قفل الحساب {name} مؤقتاً بعد محاولات فاشلة متكررة"})
        else:
            for first, n in _clusters(rows, 3):
                out.append({"severity": "medium", "title": "محاولات وصول مرفوضة متكررة", "when": first.ts,
                            "message": f"{name}: {n} محاولات مرفوضة خلال ساعة — بدءاً من {first.ts[:16].replace('T', ' ')}"})
    return sorted(out, key=lambda a: a["when"], reverse=True)


@router.get("/verify")
def verify(u: User = Depends(aud), db: Session = Depends(get_db)):
    return verify_chain(db)


@router.post("/simulate-tamper")
def tamper(u: User = Depends(aud), db: Session = Depends(get_db)):
    """DEMO ONLY: modifies an old record directly, bypassing the hash chain."""
    if db.get(Setting, "tamper_backup"):
        return {"ok": True, "message": "التلاعب مُفعّل مسبقاً"}
    target = db.query(AuditLog).filter(AuditLog.event == "access_denied").order_by(AuditLog.id).first() \
        or db.query(AuditLog).order_by(AuditLog.id).offset(2).first()
    if not target:
        return {"ok": False, "message": "لا توجد سجلات"}
    db.add(Setting(key="tamper_backup", value=json.dumps({"id": target.id, "details": target.details}, ensure_ascii=False)))
    target.details = "وصول عادي (تم تعديل هذا السجل يدوياً)"
    db.commit()
    return {"ok": True, "record_id": target.id}


@router.post("/restore")
def restore(u: User = Depends(aud), db: Session = Depends(get_db)):
    b = db.get(Setting, "tamper_backup")
    if not b:
        return {"ok": True, "message": "لا يوجد تلاعب لاستعادته"}
    data = json.loads(b.value)
    r = db.get(AuditLog, data["id"])
    r.details = data["details"]
    db.delete(b)
    db.commit()
    return {"ok": True}


class DecisionIn(BaseModel):
    approve: bool
    note: str = ""


@router.get("/reviews")
def review_queue(u: User = Depends(aud), db: Session = Depends(get_db)):
    expire_stale(db)
    rows = db.query(EmergencySession).filter(EmergencySession.status != "active").order_by(EmergencySession.id.desc()).limit(50).all()
    return review_rows(db, rows)


@router.post("/reviews/{sid}")
def decide(sid: int, body: DecisionIn, u: User = Depends(aud), db: Session = Depends(get_db)):
    rv = db.query(EmergencyReview).filter_by(session_id=sid).first()
    if not rv or rv.status != "submitted":
        raise HTTPException(400, "لا يوجد مبرر بانتظار المراجعة")
    note = body.note.strip()
    if not body.approve and len(note) < 3:
        raise HTTPException(400, "اكتب سبب الرفض")
    rv.status, rv.auditor_note, rv.reviewed_at = ("approved" if body.approve else "rejected"), note, utcnow()
    db.commit()
    s = db.get(EmergencySession, sid)
    log_event(db, "review_approved" if body.approve else "review_rejected", u, s.patient.code,
              f"مراجعة وصول {s.doctor.full_name}" + (f": {note}" if note else ""))
    return {"ok": True}
