import argparse
from pathlib import Path

import cv2

from lector.camaras import Camara
from lector.detector import Detector

CARPETA = Path("lector/datos/fichas-recortes")


def main():
    parametros = argparse.ArgumentParser()
    parametros.add_argument("--nombre", required=True)
    parametros.add_argument("--camara", default="0", help="índice de una cámara del Mac o IP de un celular")
    parametros.add_argument("--modelo", default="lector/modelos/detector.pt")
    parametros.add_argument("--cuantos", type=int, default=200)
    args = parametros.parse_args()

    carpeta = CARPETA / args.nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    total = len(list(carpeta.glob("*.png")))
    nuevos = 0
    grabando = False
    anterior = 0.0
    detector = Detector(args.modelo)
    camara = Camara(args.camara)

    while nuevos < args.cuantos:
        tecla = cv2.waitKey(150) & 0xFF
        if tecla == ord("q"):
            break
        if tecla == ord(" "):
            grabando = not grabando
        cuadro, hora = camara.ultimo()
        if cuadro is None or hora == anterior:
            continue
        anterior = hora
        vista = cuadro.copy()
        for caja in detector.detectar([cuadro])[0]:
            recorte = caja.recortar(cuadro)
            if caja.clase != "parametro" or caja.confianza < 0.4 or min(recorte.shape[:2]) < 14:
                continue
            cv2.rectangle(vista, (int(caja.x1), int(caja.y1)), (int(caja.x2), int(caja.y2)), (0, 165, 255), 3)
            if grabando:
                cv2.imwrite(str(carpeta / f"{total + nuevos:04d}.png"), recorte)
                nuevos += 1
        estado = f"{args.nombre}: {nuevos}/{args.cuantos}"
        if not grabando:
            estado += "  ESPACIO para grabar"
        cv2.putText(vista, estado, (30, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 255), 4)
        cv2.imshow("inscribir", vista)

    print(f"{args.nombre}: {total + nuevos} recortes")
    camara.cerrar()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
