from dataclasses import dataclass

OPERACIONES = ["PUSH", "POP", "MOV", "DUP", "CMP", "?", "JMP", "NEG", "ADD", "SUB", "MUL", "DIV", "MOD"]
CLASES = ["bloque", "parametro"] + OPERACIONES + ["conector", "T"]


@dataclass
class Caja:
    clase: str
    x1: float
    y1: float
    x2: float
    y2: float
    confianza: float = 1.0

    @property
    def centro(self):
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)

    def contiene(self, punto):
        x, y = punto
        return self.x1 <= x <= self.x2 and self.y1 <= y <= self.y2

    def repite(self, otra):
        ancho = min(self.x2, otra.x2) - max(self.x1, otra.x1)
        alto = min(self.y2, otra.y2) - max(self.y1, otra.y1)
        if self.clase != otra.clase or ancho <= 0 or alto <= 0:
            return False
        comun = ancho * alto
        area = (self.x2 - self.x1) * (self.y2 - self.y1)
        otra_area = (otra.x2 - otra.x1) * (otra.y2 - otra.y1)
        return comun > 0.45 * (area + otra_area - comun)

    def recortar(self, cuadro):
        return cuadro[int(self.y1):int(self.y2), int(self.x1):int(self.x2)]


class Detector:
    def __init__(self, ruta_modelo, confianza_minima=0.2):
        import torch
        from ultralytics import YOLO

        self.modelo = YOLO(ruta_modelo)
        self.confianza_minima = confianza_minima
        self.dispositivo = "cpu"
        if torch.backends.mps.is_available():
            self.dispositivo = "mps"

    def detectar(self, cuadros):
        resultados = self.modelo.predict(cuadros, conf=self.confianza_minima, device=self.dispositivo, verbose=False)
        lecturas = []
        for resultado in resultados:
            cajas = []
            for detectada in resultado.boxes:
                x1, y1, x2, y2 = detectada.xyxy[0].tolist()
                clase = resultado.names[int(detectada.cls[0])]
                caja = Caja(clase, x1, y1, x2, y2, float(detectada.conf[0]))
                repetida = False
                for otra in cajas:
                    if caja.repite(otra):
                        repetida = True
                if not repetida:
                    cajas.append(caja)
            lecturas.append(cajas)
        return lecturas
