from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.models.db import get_connection
from app.routes.auth import get_current_user

router = APIRouter()

class Alerta(BaseModel):
    producto: str
    nivel: str
    user_id: int  # run.py debe enviar el user_id del cliente

@router.post("/alerta")
def crear_alerta(alerta: Alerta):
    conn = get_connection()
    conn.execute(
        "INSERT INTO alertas (user_id, producto, nivel) VALUES (?, ?, ?)",
        (alerta.user_id, alerta.producto, alerta.nivel)
    )
    conn.commit()
    conn.close()
    return {"mensaje": "Alerta guardada"}

@router.get("/notificaciones")
def get_alertas(current_user: dict = Depends(get_current_user)):
    conn = get_connection()

    if current_user["rol"] == "admin":
        rows = conn.execute("""
            SELECT a.*, u.username
            FROM alertas a
            JOIN usuarios u ON u.id = a.user_id
            ORDER BY a.fecha DESC LIMIT 100
        """).fetchall()
    else:
        rows = conn.execute("""
            SELECT * FROM alertas
            WHERE user_id = ?
            ORDER BY fecha DESC LIMIT 50
        """, (current_user["id"],)).fetchall()

    conn.close()
    return [dict(row) for row in rows]