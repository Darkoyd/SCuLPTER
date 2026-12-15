import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

from lector.detector import Caja
from lector.herramientas.ver import dibujar
from lector.votacion import HUECO

SIMULADOR = Path(__file__).parents[1] / "simulador"
PUERTO_WEB = 8000
PUERTO_SOCKET = 8765
ANCHO_VISTA = 1280
ALTO_VISTA = 720

SIN_LEER = "<sin leer>"


class Archivos(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SIMULADOR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, formato, *args):
        pass


class Servidor:
    def __init__(self):
        self.conexiones = set()
        self.candado = threading.Lock()
        self.ultimo = None
        self.al_recibir = None

    def arrancar(self):
        web = ThreadingHTTPServer(("localhost", PUERTO_WEB), Archivos)
        threading.Thread(target=web.serve_forever, daemon=True).start()

        socket = serve(self._atender, "localhost", PUERTO_SOCKET)
        threading.Thread(target=socket.serve_forever, daemon=True).start()
        print(f"Simulador en http://localhost:{PUERTO_WEB} (activa «Leer desde las cámaras» en la Mesa)")

    def _atender(self, conexion):
        with self.candado:
            self.conexiones.add(conexion)
            ultimo = self.ultimo
        if ultimo is not None:
            conexion.send(ultimo)
        try:
            for mensaje in conexion:
                if self.al_recibir is not None and isinstance(mensaje, str):
                    self.al_recibir(json.loads(mensaje), conexion)
        except ConnectionClosed:
            pass
        finally:
            with self.candado:
                self.conexiones.discard(conexion)

    def enviar(self, programa, veredicto, version):
        instrucciones = []
        for nombres in programa:
            limpios = []
            for nombre in nombres:
                if nombre == HUECO:
                    limpios.append(SIN_LEER)
                else:
                    limpios.append(nombre)
            instrucciones.append({"token": limpios[0], "operandos": limpios[1:]})
        mensaje = json.dumps({
            "tipo": "programa",
            "version": version,
            "instrucciones": instrucciones,
            "veredicto": veredicto,
        })
        with self.candado:
            self.ultimo = mensaje
            conexiones = list(self.conexiones)
        for conexion in conexiones:
            try:
                conexion.send(mensaje)
            except ConnectionClosed:
                pass

    def enviar_vistas(self, vistas):
        with self.candado:
            conexiones = list(self.conexiones)
        if not conexiones:
            return
        mensajes = []
        for posicion, nombre, cuadro, cajas in vistas:
            alto, ancho = cuadro.shape[:2]
            ex = ANCHO_VISTA / ancho
            ey = ALTO_VISTA / alto
            escaladas = []
            for caja in cajas:
                escaladas.append(Caja(caja.clase, caja.x1 * ex, caja.y1 * ey, caja.x2 * ex, caja.y2 * ey, caja.confianza))
            vista = dibujar(cv2.resize(cuadro, (ANCHO_VISTA, ALTO_VISTA)), escaladas, None)
            cv2.putText(vista, f"camara {nombre}", (20, ALTO_VISTA - 24), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 2)
            _, jpeg = cv2.imencode(".jpg", vista, [cv2.IMWRITE_JPEG_QUALITY, 70])
            mensajes.append(bytes([posicion]) + jpeg.tobytes())
        for conexion in conexiones:
            for mensaje in mensajes:
                try:
                    conexion.send(mensaje)
                except ConnectionClosed:
                    pass
