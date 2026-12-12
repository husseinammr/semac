from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import current_user
from ..models import User
from ..security import check_password, make_token
from ..audit import log_event
from ..models import AuditLog
from ..util import utcnow
from datetime import timedelta

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


def user_out(u: User) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "department": u.department}


MAX_FAILS = 5
LOCK_MINUTES = 5


def recent_failures(db: Session, username: str) -> int:
    """Failed logins in the lock window since the last successful one."""
    since = (utcnow() - timedelta(minutes=LOCK_MINUTES)).isoformat() + "Z"
    qy = db.query(AuditLog).filter(AuditLog.event == "login_failed", AuditLog.actor_name == username, AuditLog.ts >= since)
    u = db.query(User).filter_by(username=username).first()
    if u:
        ok = db.query(AuditLog).filter(AuditLog.event == "login", AuditLog.actor_id == u.id).order_by(AuditLog.id.desc()).first()
        if ok:
            qy = qy.filter(AuditLog.id > ok.id)
    return qy.count()


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    name = body.username[:50]
    if recent_failures(db, name) >= MAX_FAILS:
        raise HTTPException(429, f"تم قفل الحساب مؤقتاً بعد {MAX_FAILS} محاولات فاشلة — حاول بعد {LOCK_MINUTES} دقائق")
    u = db.query(User).filter_by(username=body.username).first()
    if not u or not u.active or not check_password(body.password, u.password_hash):
        log_event(db, "login_failed", None, "", f"محاولة دخول فاشلة للمستخدم: {body.username}", actor_name=body.username[:50])
        if recent_failures(db, name) >= MAX_FAILS:
            log_event(db, "login_locked", None, "", f"قفل مؤقت للحساب: {name}", actor_name=name)
        raise HTTPException(401, "اسم المستخدم أو كلمة المرور غير صحيحة")
    log_event(db, "login", u, "", "تسجيل دخول ناجح")
    return {"token": make_token(u.id, u.role), "user": user_out(u)}


@router.get("/me")
def me(u: User = Depends(current_user)):
    return user_out(u)
