from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import require_roles
from ..models import Patient, User, EmergencySession, EmergencyReview
from ..audit import log_event
from ..emergency_core import REASONS, active_session, session_dict, emergency_minutes, expire_stale, review_rows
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


class JustifyIn(BaseModel):
    text: str


@router.get("/reviews/mine")
def my_reviews(u: User = Depends(require_roles("emergency_doctor")), db: Session = Depends(get_db)):
    expire_stale(db)
    rows = (db.query(EmergencySession).filter(EmergencySession.doctor_id == u.id, EmergencySession.status != "active")
            .order_by(EmergencySession.id.desc()).limit(20).all())
    return review_rows(db, rows)


@router.post("/{sid}/justify")
def justify(sid: int, body: JustifyIn, u: User = Depends(require_roles("emergency_doctor")), db: Session = Depends(get_db)):
    expire_stale(db)
    s = db.get(EmergencySession, sid)
    if not s or s.doctor_id != u.id:
        raise HTTPException(404, "الجلسة غير موجودة")
    if s.status == "active":
        raise HTTPException(400, "الجلسة ما زالت نشطة — يُكتب المبرر بعد انتهائها")
    text = body.text.strip()
    if len(text) < 10:
        raise HTTPException(400, "اكتب مبرراً لا يقل عن 10 أحرف")
    rv = db.query(EmergencyReview).filter_by(session_id=sid).first()
    if rv and rv.status != "rejected":
        raise HTTPException(400, "تم إرسال المبرر مسبقاً")
    if not rv:
        rv = EmergencyReview(session_id=sid, justification=text, submitted_at=utcnow())
        db.add(rv)
    rv.justification, rv.status, rv.submitted_at = text, "submitted", utcnow()
    db.commit()
    log_event(db, "review_submitted", u, s.patient.code, f"مبرر الوصول الطارئ: {text}")
    return {"ok": True}


@router.get("/notifications")
def notifications(u: User = Depends(require_roles("doctor", "emergency_doctor")), db: Session = Depends(get_db)):
    """The assigned doctor is told who opened their patients' records in emergency mode (last 7 days)."""
    expire_stale(db)
    since = utcnow() - timedelta(days=7)
    rows = (db.query(EmergencySession).join(Patient, EmergencySession.patient_id == Patient.id)
            .filter(Patient.doctor_id == u.id, EmergencySession.doctor_id != u.id, EmergencySession.started_at >= since)
            .order_by(EmergencySession.id.desc()).limit(10).all())
    return [session_dict(s) for s in rows]
