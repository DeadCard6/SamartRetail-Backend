from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from app.models.db import get_connection          # ← faltaba este import
from app.services.auth import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    verify_access_token,
    verify_refresh_token,
    revoke_refresh_token,
    crear_usuario,
    get_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer()


class LoginRequest(BaseModel):
    username: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class TokenResponse(BaseModel):
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    username:      str
    rol:           str

class CrearUsuarioRequest(BaseModel):
    username: str
    password: str
    rol:      str = "viewer"


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer)
) -> dict:
    payload = verify_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = get_user(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    return user


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    user = authenticate_user(body.username, body.password)
    if not user:
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    return TokenResponse(
        access_token  = create_access_token({"sub": user["username"], "rol": user["rol"]}),
        refresh_token = create_refresh_token(user["username"]),
        username      = user["username"],
        rol           = user["rol"],
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest):
    username = verify_refresh_token(body.refresh_token)
    if not username:
        raise HTTPException(status_code=401, detail="Refresh token inválido o expirado.")
    user = get_user(username)
    return TokenResponse(
        access_token  = create_access_token({"sub": username, "rol": user["rol"]}),
        refresh_token = create_refresh_token(username),
        username      = username,
        rol           = user["rol"],
    )


@router.post("/logout")
def logout(body: RefreshRequest):
    revoke_refresh_token(body.refresh_token)
    return {"mensaje": "Sesión cerrada"}


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return {"username": current_user["username"], "rol": current_user["rol"]}


@router.post("/usuarios")
def crear_usuario_endpoint(
    body: CrearUsuarioRequest,
    current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] != "admin":
        raise HTTPException(status_code=403, detail="Solo los administradores pueden crear usuarios")
    try:
        crear_usuario(body.username, body.password, body.rol)
        return {"mensaje": f"Usuario '{body.username}' creado con rol '{body.rol}'"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/usuarios")
def listar_usuarios(current_user: dict = Depends(get_current_user)):
    if current_user["rol"] != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado")
    conn = get_connection()                        # ← ahora sí importado
    rows = conn.execute(
        "SELECT id, username, rol, activo, creado FROM usuarios ORDER BY creado DESC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@router.patch("/usuarios/{username}/desactivar")
def desactivar_usuario(
    username: str,
    current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado")
    conn = get_connection()
    conn.execute("UPDATE usuarios SET activo = 0 WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    return {"mensaje": f"Usuario '{username}' desactivado"}