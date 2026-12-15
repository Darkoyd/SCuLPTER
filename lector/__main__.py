import argparse
import json
import threading
import time

from lector.camaras import Camara, abrir
from lector.detector import Detector
from lector.fichas import abrir as abrir_fichas
from lector.grafo import Estable, Grafo
from lector.lectura import leer
from lector.lenguaje import Lenguaje, codigo
from lector.servidor import Servidor
from lector.votacion import HUECO, elegir, votar

def main():
    parametros = argparse.ArgumentParser()
    parametros.add_argument("--camaras", nargs="+", default=["0", "1", "3"], help="índices de cámaras del Mac o URLs de celulares")
    parametros.add_argument("--modelo", default="lector/modelos/detector.pt")
    parametros.add_argument("--fichas", default="lector/modelos/fichas.pt", help="clasificador .pt o carpeta de fichas inscritas")
    parametros.add_argument("--minimo", type=int, default=2, help="lecturas que deben coincidir")
    parametros.add_argument("--memoria", type=float, default=8, help="segundos de lecturas que se votan juntas")
    parametros.add_argument("--cps", type=float, default=5, help="rondas por segundo, como máximo")
    args = parametros.parse_args()

    lenguaje = Lenguaje()
    fichas = abrir_fichas(args.fichas)
    servidor = Servidor()
    servidor.arrancar()

    historial = {}

    def votar_ventana(lecturas):
        ahora = 0.0
        for posicion, lectura in enumerate(lecturas):
            if lectura is not None:
                hora, instrucciones = lectura
                historial[(posicion, hora)] = instrucciones
                ahora = max(ahora, hora)
        vigentes = []
        for posicion, hora in sorted(historial):
            if ahora - hora <= args.memoria:
                vigentes.append(historial[(posicion, hora)])
            else:
                del historial[(posicion, hora)]
        if not vigentes:
            return None
        minimo = min(args.minimo, len(vigentes))
        programa = []
        for votada in votar(vigentes):
            programa.append(elegir(votada, lenguaje.es_valida, minimo))
        return ahora, programa

    def validar(entradas):
        programa = entradas[0]
        if programa is None:
            return None
        for nombres in programa:
            if HUECO in nombres:
                return {"programa": programa, "valido": False, "etapa": "incompleto", "mensaje": ""}
        resultado = lenguaje.analizar(codigo(programa))
        resultado["programa"] = programa
        return resultado

    grafo = Grafo()
    lecturas = []
    for origen in args.camaras:
        lecturas.append(grafo.fuente(f"camara {origen}"))
    votado = grafo.derivado("votacion", votar_ventana, lecturas)
    programa = grafo.derivado("programa", Estable(), [votado])
    veredicto = grafo.derivado("veredicto", validar, [programa])

    def mostrar(valor, version):
        if valor["valido"]:
            estado = "válido"
        else:
            estado = valor["etapa"]
        print(f"v{version} {estado}")
        print(codigo(valor["programa"]))
        servidor.enviar(valor["programa"], valor, version)

    grafo.escuchar(veredicto, mostrar)

    nuevas = []
    candado = threading.Lock()

    def agregar(mensaje, conexion):
        if mensaje.get("tipo") != "agregar-camara":
            return
        try:
            camara = Camara(mensaje.get("origen", ""))
        except RuntimeError as error:
            respuesta = {"tipo": "camara", "conectada": False, "mensaje": str(error)}
        else:
            with candado:
                nuevas.append(camara)
            respuesta = {"tipo": "camara", "conectada": True, "mensaje": f"Cámara {camara.nombre} conectada."}
            print(respuesta["mensaje"])
        conexion.send(json.dumps(respuesta))

    servidor.al_recibir = agregar

    detector = Detector(args.modelo)
    camaras = abrir(args.camaras)
    try:
        while True:
            inicio = time.time()
            with candado:
                for camara in nuevas:
                    fuente = grafo.fuente(f"camara {camara.nombre}")
                    camaras.append(camara)
                    lecturas.append(fuente)
                    votado.entradas.append(fuente)
                nuevas.clear()
            vivas = []
            cuadros = []
            for posicion, (fuente, camara) in enumerate(zip(lecturas, camaras)):
                cuadro, hora = camara.ultimo()
                if cuadro is not None:
                    vivas.append((posicion, camara.nombre, fuente, cuadro, hora))
                    cuadros.append(cuadro)
            if cuadros:
                cambios = {}
                vistas = []
                for (posicion, nombre, fuente, cuadro, hora), cajas in zip(vivas, detector.detectar(cuadros)):
                    cambios[fuente] = (hora, leer(cajas, cuadro, fichas))
                    vistas.append((posicion, nombre, cuadro, cajas))
                servidor.enviar_vistas(vistas)
                grafo.propagar(cambios)
            time.sleep(max(0, 1 / args.cps - (time.time() - inicio)))
    except KeyboardInterrupt:
        pass
    finally:
        for camara in camaras:
            camara.cerrar()
        lenguaje.cerrar()


if __name__ == "__main__":
    main()
