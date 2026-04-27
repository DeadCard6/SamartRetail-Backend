from datetime import datetime, timedelta
import os
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.models.db import get_connection
import secrets

SECRET_KEY        = os.getenv("SECRET_KEY", "cambia-esto-en-produccion")
ALGORITHM         = "HS256"
ACCESS_TOKEN_EXP  = 30
REFRESH_TOKEN_EXP = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def get_user(username: str) -> dict | None:
    conn = get_connection()
    row  = conn.execute(
        "SELECT * FROM usuarios WHERE username = ? AND activo = 1",
        (username,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None

def crear_usuario(username: str, password: str, rol: str = "viewer"):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO usuarios (username, hashed_password, rol) VALUES (?, ?, ?)",
            (username, hash_password(password), rol)
        )
        conn.commit()
    except Exception as e:
        raise ValueError(f"Usuario '{username}' ya existe") from e
    finally:
        conn.close()

def authenticate_user(username: str, password: str) -> dict | None:
    user = get_user(username)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user

def create_access_token(data: dict) -> str:
    payload         = data.copy()
    payload["exp"]  = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXP)
    payload["type"] = "access"
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_access_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            return None
        return payload
    except JWTError:
        return None

def create_refresh_token(username: str) -> str:
    token  = secrets.token_urlsafe(64)
    expira = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXP)
    conn   = get_connection()
    conn.execute("DELETE FROM refresh_tokens WHERE username = ?", (username,))
    conn.execute(
        "INSERT INTO refresh_tokens (username, token, expira) VALUES (?, ?, ?)",
        (username, token, expira.isoformat())
    )
    conn.commit()
    conn.close()
    return token

def verify_refresh_token(token: str) -> str | None:
    conn = get_connection()
    row  = conn.execute(
        "SELECT * FROM refresh_tokens WHERE token = ?", (token,)
    ).fetchone()
    conn.close()

    if not row:
        return None

    if datetime.utcnow() > datetime.fromisoformat(row["expira"]):
        conn = get_connection()
        conn.execute("DELETE FROM refresh_tokens WHERE token = ?", (token,))
        conn.commit()
        conn.close()
        return None

    return row["username"]

def revoke_refresh_token(token: str):
    conn = get_connection()
    conn.execute("DELETE FROM refresh_tokens WHERE token = ?", (token,))
    conn.commit()
    conn.close()