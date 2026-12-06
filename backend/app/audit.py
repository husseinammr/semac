"""Audit log with a SHA-256 hash chain. Each record stores the hash of the previous one."""
import hashlib
import json
from sqlalchemy.orm import Session
from .models import AuditLog, Setting
from .util import utcnow

GENESIS = "0" * 64


def compute_hash(prev_hash: str, ts: str, actor_id, actor_name: str, patient_code: str, event: str, details: str) -> str:
    payload = json.dumps([prev_hash, ts, actor_id, actor_name, patient_code, event, details], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def log_event(db: Session, event: str, actor=None, patient_code: str = "", details: str = "", ts: str | None = None, actor_name: str | None = None) -> AuditLog:
    last = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    prev = last.hash if last else GENESIS
    ts = ts or utcnow().isoformat() + "Z"
    aid = actor.id if actor else None
    aname = actor_name or (actor.full_name if actor else "النظام")
    rec = AuditLog(ts=ts, actor_id=aid, actor_name=aname, patient_code=patient_code, event=event,
                   details=details, prev_hash=prev,
                   hash=compute_hash(prev, ts, aid, aname, patient_code, event, details))
    db.add(rec)
    db.commit()
    return rec


def verify_chain(db: Session) -> dict:
    prev = GENESIS
    for rec in db.query(AuditLog).order_by(AuditLog.id).all():
        expected = compute_hash(rec.prev_hash, rec.ts, rec.actor_id, rec.actor_name, rec.patient_code, rec.event, rec.details)
        if rec.prev_hash != prev or rec.hash != expected:
            return {"ok": False, "broken_at": rec.id}
        prev = rec.hash
    return {"ok": True, "broken_at": None}


def get_setting(db: Session, key: str, default: str) -> str:
    s = db.get(Setting, key)
    return s.value if s else default
