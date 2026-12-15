import cv2
import numpy as np

from lector.fichas import Fichas


def modelo_por_color(recortes):
    vectores = np.empty((len(recortes), 3))
    for i, recorte in enumerate(recortes):
        vectores[i] = recorte.reshape(-1, 3).mean(axis=0) + 1
    return vectores / np.linalg.norm(vectores, axis=1, keepdims=True)


def guardar(carpeta, nombre, color):
    destino = carpeta / nombre
    destino.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(destino / "0.png"), np.full((20, 20, 3), color, np.uint8))


def test_la_ficha_mas_parecida_sale_primero(tmp_path):
    guardar(tmp_path, "triangulo", (200, 0, 0))
    guardar(tmp_path, "circulo", (0, 0, 200))
    fichas = Fichas(tmp_path, modelo_por_color)
    rojo = np.full((20, 20, 3), (190, 10, 10), np.uint8)
    azul = np.full((20, 20, 3), (10, 10, 190), np.uint8)
    candidatos = fichas.candidatos([rojo, azul])
    assert candidatos[0][0][0] == "triangulo"
    assert candidatos[0][0][1] > candidatos[0][1][1]
    assert candidatos[1][0][0] == "circulo"


def test_un_recorte_vacio_no_tiene_candidatos(tmp_path):
    guardar(tmp_path, "triangulo", (200, 0, 0))
    fichas = Fichas(tmp_path, modelo_por_color)
    candidatos = fichas.candidatos([np.zeros((0, 5, 3), np.uint8), np.full((5, 5, 3), 200, np.uint8)])
    assert candidatos[0] == []
    assert candidatos[1][0][0] == "triangulo"


def test_sin_fichas_inscritas_no_hay_candidatos(tmp_path):
    fichas = Fichas(tmp_path, modelo_por_color)
    assert fichas.candidatos([np.zeros((5, 5, 3), np.uint8)]) == [[]]
