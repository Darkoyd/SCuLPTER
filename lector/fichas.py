from pathlib import Path

import cv2
import numpy as np

LADO = 112


class Modelo:
    def __init__(self):
        import torch

        self.torch = torch
        self.dispositivo = "cpu"
        if torch.backends.mps.is_available():
            self.dispositivo = "mps"
        self.red = torch.hub.load("facebookresearch/dinov2", "dinov2_vits14").eval().to(self.dispositivo)
        self.media = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        self.desviacion = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    def __call__(self, recortes):
        lote = np.empty((len(recortes), LADO, LADO, 3), np.float32)
        for i, recorte in enumerate(recortes):
            lote[i] = cv2.cvtColor(cv2.resize(recorte, (LADO, LADO)), cv2.COLOR_BGR2RGB)
        lote = (lote / 255 - self.media) / self.desviacion
        tensor = self.torch.from_numpy(lote.transpose(0, 3, 1, 2)).to(self.dispositivo)
        with self.torch.no_grad():
            vectores = self.red(tensor).cpu().numpy()
        return vectores / np.linalg.norm(vectores, axis=1, keepdims=True)


class Fichas:
    def __init__(self, carpeta, modelo):
        self.modelo = modelo
        self.nombres = []
        imagenes = []
        for archivo in sorted(Path(carpeta).glob("*/*.png")):
            self.nombres.append(archivo.parent.name)
            imagenes.append(cv2.imread(str(archivo)))
        if imagenes:
            self.vectores = modelo(imagenes)

    def candidatos(self, recortes, cuantos=3):
        resultado = []
        validos = []
        posiciones = []
        for i, recorte in enumerate(recortes):
            resultado.append([])
            if recorte.size:
                validos.append(recorte)
                posiciones.append(i)
        if not validos or not self.nombres:
            return resultado

        parecidos = self.modelo(validos) @ self.vectores.T
        for i, fila in zip(posiciones, parecidos):
            mejor = {}
            for nombre, valor in zip(self.nombres, fila):
                if valor > mejor.get(nombre, -1):
                    mejor[nombre] = float(valor)
            orden = []
            for nombre, valor in mejor.items():
                orden.append((-valor, nombre))
            orden.sort()
            for valor, nombre in orden[:cuantos]:
                resultado[i].append((nombre, -valor))
        return resultado


class Clasificador:
    def __init__(self, ruta):
        from ultralytics import YOLO

        self.modelo = YOLO(ruta)

    def candidatos(self, recortes, cuantos=3):
        resultado = []
        validos = []
        posiciones = []
        for i, recorte in enumerate(recortes):
            resultado.append([])
            if recorte.size:
                validos.append(recorte)
                posiciones.append(i)
        if not validos:
            return resultado

        for i, prediccion in zip(posiciones, self.modelo.predict(validos, imgsz=96, device="cpu", verbose=False)):
            orden = []
            for clase, valor in enumerate(prediccion.probs.data.tolist()):
                orden.append((-valor, prediccion.names[clase]))
            orden.sort()
            for valor, nombre in orden[:cuantos]:
                resultado[i].append((nombre, -valor))
        return resultado


def abrir(ruta):
    if str(ruta).endswith(".pt"):
        return Clasificador(ruta)
    return Fichas(ruta, Modelo())
