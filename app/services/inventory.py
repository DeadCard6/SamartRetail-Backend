from collections import Counter
import requests
from app.config import STOCK_MAXIMO, STOCK_BAJO, STOCK_AGOTADO
from app.models.db import get_connection

def guardar_inventario(stock: dict, user_id: int):
    conn = get_connection()
    for producto, cantidad in stock.items():
        conn.execute(
            "INSERT INTO inventario (user_id, producto, cantidad) VALUES (?, ?, ?)",
            (user_id, producto, cantidad)
        )
    conn.commit()
    conn.close()

def guardar_alerta(producto: str, nivel: str, user_id: int):
    conn = get_connection()
    conn.execute(
        "INSERT INTO alertas (user_id, producto, nivel) VALUES (?, ?, ?)",
        (user_id, producto, nivel)
    )
    conn.commit()
    conn.close()

def calcular_stock_desde_tracks(tracks, nombres_por_cls):
    conteo = Counter()
    for track in tracks:
        if not track.is_confirmed():
            continue
        cls_id = int(track.get_det_class()) if track.get_det_class() is not None else None
        if cls_id is not None and cls_id in nombres_por_cls:
            conteo[nombres_por_cls[cls_id]] += 1
    return conteo

def get_nivel(cantidad: int) -> str:
    if cantidad <= STOCK_AGOTADO: return "agotado"
    elif cantidad <= STOCK_BAJO:  return "bajo_stock"
    else:                         return "disponible"

def enviar_alertas(alertas: list, user_id: int):
    for producto, nivel in alertas:
        try:
            requests.post(
                "http://localhost:8000/api/alerta",
                json={"producto": producto, "nivel": nivel, "user_id": user_id},
                timeout=2
            )
        except requests.exceptions.RequestException:
            pass