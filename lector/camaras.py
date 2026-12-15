import threading
import time
from urllib.parse import urlparse

import cv2

ANCHO = 1920
ALTO = 1080
ESPERA = [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000]


class Camara:
    def __init__(self, origen):
        origen = str(origen).strip()
        self.nombre = origen
        self.red = not origen.isdigit()
        if self.red:
            if "://" not in origen:
                if ":" not in origen:
                    origen += ":8080"
                origen = "http://" + origen
            if urlparse(origen).path in ("", "/"):
                origen = origen.rstrip("/") + "/video"
            self.nombre = urlparse(origen).hostname
            self.origen = origen
            self.captura = cv2.VideoCapture(origen, cv2.CAP_FFMPEG, ESPERA)
        else:
            self.origen = int(origen)
            self.captura = cv2.VideoCapture(self.origen)
        if not self.captura.isOpened():
            raise RuntimeError(f"No se pudo abrir la cámara {origen}")
        self.captura.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc("M", "J", "P", "G"))
        self.captura.set(cv2.CAP_PROP_FRAME_WIDTH, ANCHO)
        self.captura.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTO)

        self.cuadro = None
        self.hora = 0.0
        self.candado = threading.Lock()
        self.activa = True
        self.hilo = threading.Thread(target=self._leer, daemon=True)
        self.hilo.start()

    def _leer(self):
        while self.activa:
            ok, cuadro = self.captura.read()
            if not ok:
                time.sleep(0.5)
                if self.red:
                    self.captura.open(self.origen, cv2.CAP_FFMPEG, ESPERA)
                continue
            with self.candado:
                self.cuadro = cuadro
                self.hora = time.time()

    def ultimo(self):
        with self.candado:
            return self.cuadro, self.hora

    def cerrar(self):
        self.activa = False
        self.hilo.join(timeout=1)
        self.captura.release()


def abrir(origenes):
    camaras = []
    for origen in origenes:
        camaras.append(Camara(origen))
    return camaras
