import time


# Segundos que un estado debe mantenerse estable antes de lanzar alerta
TIEMPO_CONFIRMACION = 5.0  # ajusta según qué tan rápido pasan los clientes

# Cuántas lecturas consecutivas deben coincidir además del tiempo
LECTURAS_CONFIRMACION = 3


class ConfirmadorStock:
    """
    Antes de emitir una alerta, verifica que el estado se haya
    mantenido estable durante TIEMPO_CONFIRMACION segundos Y
    al menos LECTURAS_CONFIRMACION lecturas consecutivas.
    Si el estado cambia antes, reinicia el contador — era una oclusión.
    """

    def __init__(self):
        # {producto: {"nivel": str, "desde": float, "lecturas": int}}
        self._pendientes = {}
        # {producto: str}  — último estado confirmado y enviado
        self._confirmados = {}

    def registrar(self, producto: str, nivel: str) -> bool:
        """
        Registra una lectura. Devuelve True si el estado
        acaba de quedar confirmado y hay que lanzar la alerta.
        """
        ahora = time.time()
        pendiente = self._pendientes.get(producto)

        if pendiente and pendiente["nivel"] == nivel:
            # Mismo estado — acumular tiempo y lecturas
            pendiente["lecturas"] += 1
            tiempo_estable = ahora - pendiente["desde"]

            listo = (
                pendiente["lecturas"] >= LECTURAS_CONFIRMACION
                and tiempo_estable >= TIEMPO_CONFIRMACION
            )

            if listo:
                # Solo emitir si el estado cambió respecto al último confirmado
                if self._confirmados.get(producto) != nivel:
                    self._confirmados[producto] = nivel
                    self._pendientes.pop(producto, None)
                    return True  # ← confirmar y lanzar alerta

        else:
            # Estado distinto al anterior — reiniciar (era oclusión o cambio real)
            self._pendientes[producto] = {
                "nivel": nivel,
                "desde": ahora,
                "lecturas": 1,
            }

        return False

    def estado_pendiente(self, producto: str) -> dict | None:
        """Devuelve info del estado en espera de confirmación, si existe."""
        return self._pendientes.get(producto)

    def reset_producto(self, producto: str):
        """Limpia el historial de un producto (útil en tests)."""
        self._pendientes.pop(producto, None)
        self._confirmados.pop(producto, None)