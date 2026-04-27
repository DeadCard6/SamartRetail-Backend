from fastapi import APIRouter, Depends
from app.models.db import get_connection
from app.routes.auth import get_current_user

router = APIRouter()

@router.get("/stock")
def get_stock(current_user: dict = Depends(get_current_user)):
    conn = get_connection()

    # Admin ve todo, viewer solo lo suyo
    if current_user["rol"] == "admin":
        rows = conn.execute("""
            SELECT u.username, i.producto, i.cantidad, i.fecha AS ultima_actualizacion
            FROM inventario i
            JOIN usuarios u ON u.id = i.user_id
            WHERE i.id IN (
                SELECT MAX(id) FROM inventario GROUP BY user_id, producto
            )
            ORDER BY u.username, i.fecha DESC
        """).fetchall()
    else:
        rows = conn.execute("""
            SELECT producto, cantidad, fecha AS ultima_actualizacion
            FROM inventario
            WHERE user_id = ? AND id IN (
                SELECT MAX(id) FROM inventario
                WHERE user_id = ?
                GROUP BY producto
            )
            ORDER BY fecha DESC
        """, (current_user["id"], current_user["id"])).fetchall()

    conn.close()
    return [dict(row) for row in rows]

@router.get("/stock/historial")
def get_historial(current_user: dict = Depends(get_current_user)):
    conn = get_connection()

    if current_user["rol"] == "admin":
        rows = conn.execute("""
            SELECT u.username, i.producto, i.cantidad, i.fecha
            FROM inventario i
            JOIN usuarios u ON u.id = i.user_id
            ORDER BY i.fecha DESC LIMIT 200
        """).fetchall()
    else:
        rows = conn.execute("""
            SELECT producto, cantidad, fecha
            FROM inventario
            WHERE user_id = ?
            ORDER BY fecha DESC LIMIT 100
        """, (current_user["id"],)).fetchall()

    conn.close()
    return [dict(row) for row in rows]