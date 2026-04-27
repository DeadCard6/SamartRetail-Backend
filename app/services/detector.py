from ultralytics import YOLO
from app.config import MODEL_PATH

model = YOLO(MODEL_PATH)

def detectar(frame):
    return model(frame)[0]