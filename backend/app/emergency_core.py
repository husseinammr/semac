from sqlalchemy.orm import Session
from .models import EmergencySession, EmergencyReview
from .audit import log_event, get_setting
from .util import utcnow, iso

REASONS = {
    "unconscious": "فاقد للوعي",
    "accident": "حادث مروري",
    "critical": "حالة حرجة",
    "bleeding": "نزيف حاد",
    "other": "أخرى",
}


def emergency_minutes(db: Session) -> int:
    return int(get_setting(db, "emergency_minutes", "10"))


def expire_stale(db: Session) -> None:
    """Server-side expiry: mark overdue sessions as expired and audit it (once)."""
    now = utcnow()
    for s in db.query(EmergencySession).filter(EmergencySession.status == "active", EmergencySession.expires_at <= now).all():
        s.status = "expired"
        db.commit()
        log_event(db, "emergency_expired", s.doctor, s.patient.code, "انتهت صلاحية الوصول الطارئ تلقائياً")


def active_session(db: Session, doctor_id: int, patient_id: int) -> EmergencySession | None:
    expire_stale(db)
    return (db.query(EmergencySession)
            .filter_by(doctor_id=doctor_id, patient_id=patient_id, status="active")
            .order_by(EmergencySession.id.desc()).first())


def session_dict(s: EmergencySession) -> dict:
    now = utcnow()
    return {
        "id": s.id, "doctor": s.doctor.full_name, "doctor_id": s.doctor_id, "doctor_department": s.doctor.department,
        "patient_code": s.patient.code, "patient_name": s.patient.name,
        "reason": f"{REASONS.get(s.reason_type, s.reason_type)}" + (f" — {s.reason}" if s.reason else ""),
        "started_at": iso(s.started_at), "expires_at": iso(s.expires_at),
        "remaining_seconds": max(0, int((s.expires_at - now).total_seconds())) if s.status == "active" else 0,
        "extensions": s.extensions, "max_extensions": 2, "status": s.status,
    }


def review_rows(db: Session, sessions) -> list[dict]:
    """Ended sessions with their review state (missing / submitted / approved / rejected)."""
    ids = [s.id for s in sessions]
    reviews = {r.session_id: r for r in db.query(EmergencyReview).filter(EmergencyReview.session_id.in_(ids)).all()}
    out = []
    for s in sessions:
        r = reviews.get(s.id)
        out.append({**session_dict(s), "review_status": r.status if r else "missing",
                    "justification": r.justification if r else "", "auditor_note": r.auditor_note if r else ""})
    return out
