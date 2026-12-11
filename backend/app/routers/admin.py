from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import require_roles
from ..models import User, Patient, EmergencySession, Setting, ROLES
from ..security import hash_password
from ..audit import log_event
from ..db import Base, engine
from ..seed import seed
from ..emergency_core import expire_stale, session_dict, emergency_minutes
from .auth import user_out

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin = require_roles("admin")


@router.get("/emergency-sessions")
def active_sessions(u: User = Depends(admin), db: Session = Depends(get_db)):
    expire_stale(db)
    rows = db.query(EmergencySession).filter_by(status="active").order_by(EmergencySession.id.desc()).all()
    return [session_dict(s) for s in rows]


@router.post("/emergency-sessions/{sid}/revoke")
def revoke(sid: int, u: User = Depends(admin), db: Session = Depends(get_db)):
    expire_stale(db)
    s = db.get(EmergencySession, sid)
    if not s or s.status != "active":
        raise HTTPException(404, "الجلسة غير نشطة")
    s.status = "revoked"
    db.commit()
    log_event(db, "emergency_revoked", u, s.patient.code, f"إلغاء فوري لجلسة {s.doctor.full_name}")
    return {"ok": True}


class SettingsIn(BaseModel):
    emergency_minutes: int


@router.get("/settings")
def get_settings(u: User = Depends(admin), db: Session = Depends(get_db)):
    return {"emergency_minutes": emergency_minutes(db)}


@router.put("/settings")
def put_settings(body: SettingsIn, u: User = Depends(admin), db: Session = Depends(get_db)):
    if not 1 <= body.emergency_minutes <= 120:
        raise HTTPException(400, "المدة يجب أن تكون بين 1 و120 دقيقة")
    s = db.get(Setting, "emergency_minutes")
    old = s.value
    s.value = str(body.emergency_minutes)
    db.commit()
    log_event(db, "settings_changed", u, "", f"مدة الطوارئ: {old} ← {body.emergency_minutes} دقيقة")
    return {"emergency_minutes": body.emergency_minutes}


class NewUser(BaseModel):
    username: str
    full_name: str
    password: str
    role: str
    department: str = ""


@router.get("/users")
def users(u: User = Depends(admin), db: Session = Depends(get_db)):
    return [{**user_out(x), "active": x.active} for x in db.query(User).order_by(User.id).all()]


@router.post("/users")
def add_user(body: NewUser, u: User = Depends(admin), db: Session = Depends(get_db)):
    if body.role not in ROLES:
        raise HTTPException(400, "دور غير صالح")
    if len(body.password) < 6 or not body.username.strip() or not body.full_name.strip():
        raise HTTPException(400, "البيانات غير مكتملة (كلمة المرور 6 أحرف على الأقل)")
    if db.query(User).filter_by(username=body.username).first():
        raise HTTPException(400, "اسم المستخدم مستخدم مسبقاً")
    n = User(username=body.username.strip(), full_name=body.full_name.strip(), role=body.role,
             password_hash=hash_password(body.password), department=body.department.strip())
    db.add(n)
    db.commit()
    log_event(db, "settings_changed", u, "", f"إضافة مستخدم {n.username} بدور {n.role}")
    return user_out(n)


class RoleIn(BaseModel):
    role: str


@router.patch("/users/{uid}")
def change_role(uid: int, body: RoleIn, u: User = Depends(admin), db: Session = Depends(get_db)):
    t = db.get(User, uid)
    if not t or body.role not in ROLES:
        raise HTTPException(400, "طلب غير صالح")
    if t.id == u.id:
        raise HTTPException(400, "لا يمكنك تغيير دور حسابك")
    old, t.role = t.role, body.role
    db.commit()
    log_event(db, "settings_changed", u, "", f"تغيير دور {t.username}: {old} ← {t.role}")
    return user_out(t)


@router.get("/patients")
def patients(u: User = Depends(admin), db: Session = Depends(get_db)):
    # administrative view only: no medical data
    return [{"code": p.code, "name": p.name, "doctor_id": p.doctor_id, "doctor": p.doctor.full_name,
             "department": p.doctor.department}
            for p in db.query(Patient).order_by(Patient.code).all()]


class AssignIn(BaseModel):
    doctor_id: int


@router.put("/patients/{code}/assign")
def assign(code: str, body: AssignIn, u: User = Depends(admin), db: Session = Depends(get_db)):
    p = db.query(Patient).filter_by(code=code).first()
    d = db.get(User, body.doctor_id)
    if not p or not d or d.role not in ("doctor", "emergency_doctor"):
        raise HTTPException(400, "طلب غير صالح")
    old = p.doctor.full_name
    p.doctor_id = d.id
    db.commit()
    log_event(db, "settings_changed", u, p.code, f"إسناد المريض: {old} ← {d.full_name}")
    return {"ok": True}


@router.post("/reset-demo")
def reset_demo(u: User = Depends(admin), db: Session = Depends(get_db)):
    """DEMO ONLY: wipe everything and re-seed the original fake data."""
    db.close()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as fresh:
        seed(fresh)
    return {"ok": True}
