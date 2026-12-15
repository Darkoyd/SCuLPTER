import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np

LADO = 96


def variar(recorte, azar):
    medio = LADO / 2
    imagen = cv2.resize(recorte, (LADO, LADO))
    giro = azar.uniform(-35, 35)
    if azar.random() < 0.6:
        esquinas = np.array([[0, 0], [LADO, 0], [LADO, LADO], [0, LADO]], np.float32)
        movidas = esquinas + azar.uniform(-18, 18, (4, 2)).astype(np.float32)
        imagen = cv2.warpPerspective(imagen, cv2.getPerspectiveTransform(esquinas, movidas), (LADO, LADO), borderMode=cv2.BORDER_REPLICATE)
        giro = azar.uniform(-180, 180)
    matriz = cv2.getRotationMatrix2D((medio, medio), giro, azar.uniform(1, 1.25))
    imagen = cv2.warpAffine(imagen, matriz, (LADO, LADO), borderMode=cv2.BORDER_REPLICATE)
    if azar.random() < 0.4:
        imagen = cv2.GaussianBlur(imagen, (0, 0), azar.uniform(0.8, 4))
    imagen = imagen.astype(np.float32)
    if azar.random() < 0.6:
        imagen *= azar.uniform(0.25, 1.15)
    if azar.random() < 0.35:
        imagen *= azar.uniform((0.5, 0.8, 1), 1)
    imagen += azar.normal(0, azar.uniform(0, 9), imagen.shape)
    return np.clip(imagen, 0, 255).astype(np.uint8)


def preparar(recortes, datos, variantes, azar):
    shutil.rmtree(datos, ignore_errors=True)
    for carpeta in sorted(recortes.iterdir()):
        archivos = sorted(carpeta.glob("*.png"))
        if not archivos:
            continue
        azar.shuffle(archivos)
        aparte = max(1, len(archivos) // 10)
        train = datos / "train" / carpeta.name
        val = datos / "val" / carpeta.name
        train.mkdir(parents=True)
        val.mkdir(parents=True)
        for archivo in archivos[:aparte]:
            shutil.copy(archivo, val)
        for archivo in archivos[aparte:aparte + 700]:
            shutil.copy(archivo, train)
        for i in range(variantes):
            archivo = archivos[azar.integers(aparte, len(archivos))]
            cv2.imwrite(str(train / f"variante{i}.png"), variar(cv2.imread(str(archivo)), azar))
        print(f"{carpeta.name}: {len(archivos)} recortes")


def main():
    parametros = argparse.ArgumentParser()
    parametros.add_argument("--recortes", default="lector/datos/fichas-recortes")
    parametros.add_argument("--destino", default="lector/modelos/fichas.pt")
    parametros.add_argument("--epocas", type=int, default=20)
    parametros.add_argument("--variantes", type=int, default=1800)
    parametros.add_argument("--dispositivo", default="mps", help="mps en Mac, 0 con GPU, cpu si no")
    args = parametros.parse_args()

    from ultralytics import YOLO

    datos = Path("lector/datos/fichas-dataset")
    preparar(Path(args.recortes), datos, args.variantes, np.random.default_rng(0))
    modelo = YOLO("yolo26n-cls.pt")
    resultado = modelo.train(
        data=str(datos),
        epochs=args.epocas,
        imgsz=LADO,
        batch=64,
        device=args.dispositivo,
        fliplr=0,
        project="runs",
        name="fichas",
    )
    shutil.copy(Path(resultado.save_dir) / "weights" / "last.pt", args.destino)
    print(f"Modelo guardado en {args.destino}")


if __name__ == "__main__":
    main()
