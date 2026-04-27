import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import threading
import queue
import time
from app.services.detector import detectar
from app.services.tracker import track
from app.services.inventory import (
    calcular_stock_desde_tracks,
    get_nivel,
    enviar_alertas,
    guardar_inventario
)
from app.services.confirmador import ConfirmadorStock
from app.models.db import init_db
from app.config import VIDEO_SOURCE, USER_ID

frame_queue = queue.Queue(maxsize=2)
stop_event = threading.Event()
ultimo_frame_procesado = {"frame": None, "lock": threading.Lock()}
productos_conocidos = set()
confirmador = ConfirmadorStock()

EMOJI = {
    "disponible": "🟢",
    "bajo_stock":  "🟡",
    "agotado":     "🔴",
}


def hilo_captura():
    cap = cv2.VideoCapture(VIDEO_SOURCE)
    if not cap.isOpened():
        print("❌ ERROR: No se pudo abrir el video")
        stop_event.set()
        return

    fps   = cap.get(cv2.CAP_PROP_FPS)
    ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alto  = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    delay = 1.0 / fps if fps > 0 else 1.0 / 30.0

    print(f"✅ Video | {ancho}x{alto} @ {fps:.1f} FPS")
    ultimo_frame_procesado["ancho"] = ancho
    ultimo_frame_procesado["alto"]  = alto

    while not stop_event.is_set():
        t_inicio = time.time()
        ret, frame = cap.read()
        if not ret:
            print("📹 Video terminado")
            stop_event.set()
            break

        if frame_queue.full():
            try:
                frame_queue.get_nowait()
            except queue.Empty:
                pass

        frame_queue.put(frame)

        transcurrido = time.time() - t_inicio
        espera = delay - transcurrido
        if espera > 0:
            time.sleep(espera)

    cap.release()


def hilo_procesamiento():
    global productos_conocidos
    ultimo_guardado = time.time()
    INTERVALO_GUARDADO = 3.0

    while not stop_event.is_set():
        try:
            frame = frame_queue.get(timeout=1.0)
        except queue.Empty:
            continue

        results = detectar(frame)
        detections      = []
        nombres_por_cls = {}

        for box in results.boxes:
            x1, y1, x2, y2 = box.xyxy[0]
            conf   = float(box.conf)
            cls    = int(box.cls)
            nombre = results.names[cls]
            nombres_por_cls[cls] = nombre
            detections.append(([x1, y1, x2 - x1, y2 - y1], conf, cls))
            productos_conocidos.add(nombre)

        tracks = track(detections, frame)
        conteo = calcular_stock_desde_tracks(tracks, nombres_por_cls)

        # — Doble check por producto —
        alertas_confirmadas = []
        estados_consola     = {}

        for producto in productos_conocidos:
            cantidad = conteo.get(producto, 0)
            nivel    = get_nivel(cantidad)

            confirmado = confirmador.registrar(producto, nivel)
            if confirmado:
                alertas_confirmadas.append((producto, nivel))

            # Para el print: mostrar si está esperando confirmación
            pendiente = confirmador.estado_pendiente(producto)
            if pendiente:
                estados_consola[producto] = (
                    f"{EMOJI[nivel]} {nivel} "
                    f"(verificando {pendiente['lecturas']}/{3}...)"
                )
            else:
                estados_consola[producto] = f"{EMOJI[nivel]} {nivel}"

        print("📦", estados_consola)

        # Guardar en DB cada N segundos
        if time.time() - ultimo_guardado >= INTERVALO_GUARDADO:
            ultimo_guardado = time.time()
            conteo_completo = {p: conteo.get(p, 0) for p in productos_conocidos}
            threading.Thread(
                target=_guardar,
                args=(conteo_completo,),
                daemon=True
            ).start()

        # Enviar solo alertas que pasaron el doble check
        if alertas_confirmadas:
            threading.Thread(
                target=_alertar,
                args=(alertas_confirmadas,),
                daemon=True
            ).start()

        with ultimo_frame_procesado["lock"]:
            ultimo_frame_procesado["frame"] = results.plot()


def _guardar(conteo: dict):
    try:
        guardar_inventario(conteo, USER_ID)
        print("💾 Guardado:", conteo)
    except Exception as e:
        print(f"⚠️  Error guardando: {e}")


def _alertar(alertas: list):
    try:
        enviar_alertas(alertas, USER_ID)
        print("🚨 Alertas confirmadas:", alertas)
    except Exception as e:
        print(f"⚠️  Error enviando alertas: {e}")


def hilo_ui():
    print("🖥️  ESC para salir.")
    ventana_configurada = False

    while not stop_event.is_set():
        with ultimo_frame_procesado["lock"]:
            frame = ultimo_frame_procesado["frame"]
            ancho = ultimo_frame_procesado.get("ancho")
            alto  = ultimo_frame_procesado.get("alto")

        if frame is not None:
            if not ventana_configurada and ancho and alto:
                cv2.namedWindow("Retail IA", cv2.WINDOW_NORMAL)
                cv2.resizeWindow("Retail IA", ancho, alto)
                ventana_configurada = True
            cv2.imshow("Retail IA", frame)

        if cv2.waitKey(1) == 27:
            stop_event.set()
            break

        time.sleep(0.01)

    cv2.destroyAllWindows()


def main():
    init_db()
    print("🚀 Iniciando sistema...")

    t_captura = threading.Thread(target=hilo_captura, daemon=True)
    t_proceso = threading.Thread(target=hilo_procesamiento, daemon=True)

    t_captura.start()
    t_proceso.start()

    hilo_ui()

    t_captura.join(timeout=3)
    t_proceso.join(timeout=3)
    print("✅ Sistema detenido")


if __name__ == "__main__":
    main()
