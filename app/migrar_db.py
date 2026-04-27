import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.db import get_connection

def migrar():
    conn = get_connection()
    cursor = conn.cursor()

    # Verificar y agregar user_id a inventario
    cols_inv = [r[1] for r in cursor.execute("PRAGMA table_info(inventario)").fetchall()]
    if "user_id" not in cols_inv:
        cursor.execute("ALTER TABLE inventario ADD COLUMN user_id INTEGER DEFAULT 1")
        print("✅ Columna user_id agregada a inventario")
    else:
        print("⚠️  inventario ya tiene user_id")

    # Verificar y agregar user_id a alertas
    cols_alt = [r[1] for r in cursor.execute("PRAGMA table_info(alertas)").fetchall()]
    if "user_id" not in cols_alt:
        cursor.execute("ALTER TABLE alertas ADD COLUMN user_id INTEGER DEFAULT 1")
        print("✅ Columna user_id agregada a alertas")
    else:
        print("⚠️  alertas ya tiene user_id")

    conn.commit()
    conn.close()
    print("✅ Migración completada")

if __name__ == "__main__":
    migrar()