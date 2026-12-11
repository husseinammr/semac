from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..deps import current_user
from ..models import User
from ..security import check_password, make_token
from ..audit import log_event

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


def user_out(u: User) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "department": u.department}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(username=body.username).first()
    if not u or not u.active or not check_password(body.password, u.password_hash):
        log_event(db, "login_failed", None, "", f"محاولة دخول فاشلة للمستخدم: {body.username}", actor_name=body.username[:50])
        raise HTTPException(401, "اسم المستخدم أو كلمة المرور غير صحيحة")
    log_event(db, "login", u, "", "تسجيل دخول ناجح")
    return {"token": make_token(u.id, u.role), "user": user_out(u)}


@router.get("/me")
def me(u: User = Depends(current_user)):
    return user_out(u)
