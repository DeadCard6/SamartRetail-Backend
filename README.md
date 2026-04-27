# SmartRetail Backend

API REST + pipeline de visión por computadora para monitoreo de inventario en tiempo real.

## Stack
- FastAPI + uvicorn
- YOLOv8 (ultralytics) + DeepSort
- SQLite
- JWT (python-jose + passlib)

## Instalación

```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuración

```bash
cp app/config.example.py app/config.py
# Editar app/config.py con tus rutas absolutas y USER_ID
```

## Primer uso — crear usuario admin

```bash
python -m app.crear_usuario
```

## Ejecutar

```bash
# Terminal 1 — API
uvicorn app.main:app --reload

# Terminal 2 — Pipeline de visión
python -m app.run
```

## Variables de entorno opcionales
Puedes crear un archivo `.env` en `backend/` con: