from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import require_roles
from ..models import Patient, User, EmergencySession
from ..audit import log_event
from ..emergency_core import REASONS, active_session, session_dict, emergency_minutes
from ..util import utcnow

router = APIRouter(prefix="/api/emergency", tags=["emergency"])
MAX_EXT = 2


class ActivateIn(BaseModel):
    patient_code: str
    reason_type: str
    reason_text: str = ""


class ExtendIn(BaseModel):
    reason: str


@router.post("/activate")
def activate(body: ActivateIn, u: User = Depends(require_roles("emergency_doctor")), db: Session = Depends(get_db)):
    if body.reason_type not in REASONS:
        raise HTTPException(400, "سبب غير صالح")
    text = body.reason_text.strip()
    if body.reason_type == "other" and len(text) < 3:
        raise HTTPException(400, "يجب كتابة السبب عند اختيار (أخرى)")
    p = db.query(Patient).filter_by(code=body.patient_code).first()
    if not p:
        raise HTTPException(404, "المريض غير موجود")
    if p.doctor_id == u.id:
        raise HTTPException(400, "المريض مسند إليك — لا حاجة لوصول طارئ")
    existing = active_session(db, u.id, p.id)
    if existing:
        return session_dict(existing)
    now = utcnow()
    mins = emergency_minutes(db)
    s = EmergencySession(doctor_id=u.id, patient_id=p.id, reason_type=body.reason_type, reason=text,
                         started_at=now, expires_at=now + timedelta(minutes=mins))
    db.add(s)
    db.commit()
    log_event(db, "emergency_activated", u, p.code, f"السبب: {REASONS[body.reason_type]} {text} — مدة {mins} دقيقة")
    return session_dict(s)


@router.post("/{sid}/extend")
def extend(sid: int, body: ExtendIn, u: User = Depends(require_roles("emergency_doctor")), db: Session = Depends(get_db)):
    s = db.get(EmergencySession, sid)
    if not s or s.doctor_id != u.id:
        raise HTTPException(404, "الجلسة غير موجودة")
    s = active_session(db, u.id, s.patient_id) if s.status == "active" else s
    if not s or s.status != "active":
        raise HTTPException(403, "انتهت صلاحية الجلسة الطارئة")
    if len(body.reason.strip()) < 3:
        raise HTTPException(400, "سبب التمديد مطلوب")
    if s.extensions >= MAX_EXT:
        raise HTTPException(400, "تم بلوغ الحد الأقصى للتمديد (مرتان)")
    s.extensions += 1
    s.expires_at = s.expires_at + timedelta(minutes=emergency_minutes(db))
    db.commit()
    log_event(db, "emergency_extended", u, s.patient.code, f"تمديد رقم {s.extensions}: {body.reason.strip()}")
    return session_dict(s)


@router.get("/{sid}/status")
def status(sid: int, u: User = Depends(require_roles("emergency_doctor")), db: Session = Depends(get_db)):
    from ..emergency_core import expire_stale
    expire_stale(db)
    s = db.get(EmergencySession, sid)
    if not s or s.doctor_id != u.id:
        raise HTTPException(404, "الجلسة غير موجودة")
    return session_dict(s)
