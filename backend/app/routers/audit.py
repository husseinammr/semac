from datetime import timedelta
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


def rec(r: AuditLog) -> dict:
    return {"id": r.id, "ts": r.ts, "actor_id": r.actor_id, "actor_name": r.actor_name, "patient_code": r.patient_code,
            "event": r.event, "details": r.details, "hash": r.hash, "prev_hash": r.prev_hash}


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
    return [rec(r) for r in qy.order_by(AuditLog.id.desc()).limit(500).all()]


@router.get("/actors")
def actors(u: User = Depends(aud), db: Session = Depends(get_db)):
    return [{"id": x.id, "name": x.full_name} for x in db.query(User).filter(User.role.in_(["doctor", "emergency_doctor"])).all()]


@router.get("/alerts")
def alerts(u: User = Depends(aud), db: Session = Depends(get_db)):
    since = (utcnow() - timedelta(hours=1)).isoformat() + "Z"
    out = []
    recent = db.query(AuditLog).filter(AuditLog.ts >= since).all()
    by: dict = {}
    for r in recent:
        if r.event == "emergency_activated":
            by.setdefault(("em", r.actor_name), []).append(r)
        elif r.event == "access_denied":
            by.setdefault(("den", r.actor_name), []).append(r)
    for (kind, name), rows in by.items():
        if kind == "em" and len(rows) > 3:
            out.append({"severity": "high", "title": "إفراط في الوصول الطارئ",
                        "message": f"{name} فعّل الطوارئ {len(rows)} مرات خلال ساعة (الحد 3)"})
        if kind == "den" and len(rows) >= 3:
            out.append({"severity": "medium", "title": "محاولات وصول مرفوضة متكررة",
                        "message": f"{name}: {len(rows)} محاولات مرفوضة خلال ساعة"})
    return out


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
