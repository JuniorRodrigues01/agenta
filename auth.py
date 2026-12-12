import bcrypt
from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from models import Usuario

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    try: return bcrypt.checkpw(password.encode(), hashed.encode())
    except Exception: return False

def require_user(request: Request, db: Session):
    user_id = request.session.get("user_id")
    user = db.get(Usuario, user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user
