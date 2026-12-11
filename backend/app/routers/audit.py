from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import require_roles
from ..models import User, AuditLog, Setting
from ..audit import verify_chain
from ..util import utcnow
import json

router = APIRouter(prefix="/api/audit", tags=["audit"])
aud = require_roles("auditor")


def rec(r: AuditLog, depts: dict) -> dict:
    return {"id": r.id, "ts": r.ts, "actor_id": r.actor_id, "actor_name": r.actor_name, "actor_department": depts.get(r.actor_id, ""),
            "patient_code": r.patient_code, "event": r.event, "details": r.details, "hash": r.hash, "prev_hash": r.prev_hash}


@router.get("")
def list_logs(actor_id: int | None = None, patient: str = "", event: str = "", date_from: str = "", date_to: str = "",
              u: User = Depends(aud), db: Session = Depends(get_db)):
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
    depts = {x.id: x.department for x in db.query(User).all()}
    return [rec(r, depts) for r in qy.order_by(AuditLog.id.desc()).limit(500).all()]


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
        if r.event in ("emergency_activated", "access_denied"):
            by.setdefault((r.event, r.actor_name), []).append(r)
    out = []
    for (event, name), rows in by.items():
        if event == "emergency_activated":
            for first, n in _clusters(rows, 4):
                out.append({"severity": "high", "title": "إفراط في الوصول الطارئ", "when": first.ts,
                            "message": f"{name} فعّل الطوارئ {n} مرات خلال ساعة (الحد 3) — بدءاً من {first.ts[:16].replace('T', ' ')}"})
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
