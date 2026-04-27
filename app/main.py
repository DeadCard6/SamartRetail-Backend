from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.models.db import init_db
from app.routes import alerts, stock
from app.routes import auth
from app.services.auth import crear_usuario

app = FastAPI(title="Retail AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()
    # Crear usuario admin por defecto si no existe
    try:
        crear_usuario("admin", "admin123", rol="admin")
        print("✅ Usuario admin creado — cambia la contraseña en producción")
    except ValueError:
        pass  # Ya existe

app.include_router(auth.router,         prefix="/api")
app.include_router(alerts.router,       prefix="/api")
app.include_router(stock.router,        prefix="/api")