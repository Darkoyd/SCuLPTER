import argparse
from collections import Counter
from pathlib import Path

import cv2

from lector.detector import Detector
from lector.lectura import leer
from lector.votacion import elegir, votar


def operaciones(programa):
    nombres = []
    for instruccion in programa:
        nombres.append(instruccion[:1])
    return nombres


def texto(programa):
    lineas = []
    for instruccion in programa:
        lineas.append(" ".join(instruccion))
    return "; ".join(lineas)


def main():
    parametros = argparse.ArgumentParser()
    parametros.add_argument("--sesion", required=True, help="carpeta con una subcarpeta por programa")
    parametros.add_argument("--modelo", default="lector/modelos/detector.pt")
    parametros.add_argument("--fichas", default="lector/modelos/fichas.pt", help="clasificador .pt o carpeta de fichas inscritas")
    parametros.add_argument("--minimo", type=int, default=2, help="lecturas que deben coincidir")
    parametros.add_argument("--ventana", type=int, default=15, help="instantes seguidos que se votan juntos")
    parametros.add_argument("--camaras", nargs="+", help="mide solo estas cámaras, por ejemplo 3")
    args = parametros.parse_args()

    from lector.fichas import abrir as abrir_fichas
    from lector.lenguaje import Lenguaje

    detector = Detector(args.modelo)
    fichas = abrir_fichas(args.fichas)
    lenguaje = Lenguaje()

    total = 0
    exactos = 0
    acertadas = 0
    for archivo in sorted(Path(args.sesion).rglob("programa.txt")):
        meta = []
        for linea in archivo.read_text().splitlines():
            if linea.strip():
                meta.append(linea.split())

        grupos = {}
        for foto in sorted(archivo.parent.glob("*.jpg")):
            if args.camaras and foto.stem.split("_cam")[1] not in args.camaras:
                continue
            grupos.setdefault(foto.name.split("_")[0], []).append(foto)

        errores = Counter()
        bien = 0
        ops = 0
        n = 0
        recientes = []
        for clave in sorted(grupos):
            cuadros = []
            for foto in grupos[clave]:
                cuadros.append(cv2.imread(str(foto)))
            leidas = []
            for cuadro, cajas in zip(cuadros, detector.detectar(cuadros)):
                leidas.append(leer(cajas, cuadro, fichas))
            recientes.append(leidas)
            if len(recientes) < args.ventana:
                continue
            lecturas = []
            for leidas in recientes[-args.ventana:]:
                lecturas.extend(leidas)
            n += 1
            minimo = min(args.minimo, len(lecturas))
            programa = []
            for votada in votar(lecturas):
                programa.append(elegir(votada, lenguaje.es_valida, minimo))
            if operaciones(programa) == operaciones(meta):
                ops += 1
            if programa == meta:
                bien += 1
            else:
                errores[texto(programa)] += 1

        total += n
        exactos += bien
        acertadas += ops
        print(f"{archivo.parent.name}  {texto(meta)}")
        print(f"  {bien}/{n} exactos, {ops}/{n} con las operaciones bien")
        for lectura, veces in errores.most_common(3):
            if not lectura:
                lectura = "(nada)"
            print(f"  {veces}× {lectura}")

    lenguaje.cerrar()
    if total:
        print(f"\nTotal: {exactos}/{total} exactos ({exactos / total:.0%}), {acertadas}/{total} con las operaciones bien ({acertadas / total:.0%})")


if __name__ == "__main__":
    main()
