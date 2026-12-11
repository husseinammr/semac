from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import current_user, require_roles
from ..models import Patient, User, EmergencySession
from ..audit import log_event
from ..emergency_core import active_session, session_dict, expire_stale
from ..util import utcnow

router = APIRouter(prefix="/api", tags=["patients"])
CLINICAL = ("doctor", "emergency_doctor")


def brief(p: Patient) -> dict:
    return {"code": p.code, "name": p.name, "age": p.age, "gender": p.gender, "blood_type": p.blood_type,
            "chronic": p.chronic, "allergies": p.allergies}


@router.get("/patients")
def my_patients(q: str = "", u: User = Depends(require_roles(*CLINICAL)), db: Session = Depends(get_db)):
    rows = db.query(Patient).filter_by(doctor_id=u.id).order_by(Patient.code).all()
    tokens = q.strip().lower().split()
    if tokens:  # smart search: every word must match code, name, condition, allergy, medication or warning
        def hay(p):
            return " ".join([p.code, p.name, p.gender, p.blood_type, *p.chronic, *p.allergies, *p.medications, *p.warnings]).lower()
        rows = [p for p in rows if all(t in hay(p) for t in tokens)]
    return [brief(p) for p in rows]


@router.get("/stats")
def stats(u: User = Depends(require_roles(*CLINICAL)), db: Session = Depends(get_db)):
    expire_stale(db)
    today = utcnow().replace(hour=0, minute=0, second=0)
    n = db.query(Patient).filter_by(doctor_id=u.id).count()
    e = db.query(EmergencySession).filter(EmergencySession.doctor_id == u.id, EmergencySession.started_at >= today).count()
    a = db.query(EmergencySession).filter_by(doctor_id=u.id, status="active").count()
    return {"my_patients": n, "emergency_today": e, "active_emergency": a}


@router.post("/patients/{code}/card")
def emergency_card(code: str, u: User = Depends(require_roles(*CLINICAL)), db: Session = Depends(get_db)):
    """Data for a printable emergency card (critical sections only). Same authorization as opening the record; audited."""
    p = db.query(Patient).filter_by(code=code).first()
    if p and (p.doctor_id == u.id or active_session(db, u.id, p.id)):
        log_event(db, "card_printed", u, p.code, "طباعة بطاقة طوارئ (الأقسام الحرجة فقط)")
        return {"code": p.code, "name": p.name, "blood_type": p.blood_type, "allergies": p.allergies,
                "medications": p.medications, "chronic": p.chronic, "warnings": p.warnings}
    log_event(db, "access_denied", u, (p.code if p else code[:10]), "محاولة طباعة بطاقة بدون صلاحية")
    raise HTTPException(403, detail={"message": "ليس لديك صلاحية لهذا السجل", "can_emergency": False})


@router.get("/patients/{code}")
def get_patient(code: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(Patient).filter_by(code=code).first()
    if u.role in CLINICAL and p:
        if p.doctor_id == u.id:
            log_event(db, "access_granted", u, p.code, "فتح سجل مريض مسند")
            return {"mode": "full", "patient": {**brief(p), "allergies": p.allergies, "medications": p.medications,
                                                  "warnings": p.warnings, "history": p.history,
                                                  "doctor": p.doctor.full_name}}
        s = active_session(db, u.id, p.id)
        if s:
            log_event(db, "emergency_access", u, p.code, "عرض الأقسام الطارئة فقط")
            # NOTE: full history, demographics beyond blood type are NOT sent in emergency mode
            return {"mode": "emergency",
                    "patient": {"code": p.code, "name": p.name, "blood_type": p.blood_type, "allergies": p.allergies,
                                "medications": p.medications, "chronic": p.chronic, "warnings": p.warnings},
                    "session": session_dict(s)}
    if p:
        log_event(db, "access_denied", u, p.code, "محاولة وصول لمريض غير مسند / بدون إذن")
    else:
        log_event(db, "access_denied", u, code[:10], "محاولة وصول لسجل غير موجود")
    raise HTTPException(403, detail={"message": "ليس لديك صلاحية لهذا السجل",
                                     "can_emergency": u.role == "emergency_doctor" and p is not None})
