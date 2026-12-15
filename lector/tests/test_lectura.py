import numpy as np

from lector.detector import Caja
from lector.lectura import agrupar, encadenar, leer, ordenar_parametros
from lector.votacion import elegir, votar


def bloque(x, y, operacion_a_la_izquierda=True):
    cajas = [Caja("bloque", x, y, x + 100, y + 30)]
    posiciones = [x + 5, x + 40, x + 70]
    if not operacion_a_la_izquierda:
        posiciones.reverse()
    cajas.append(Caja("PUSH", posiciones[0], y + 5, posiciones[0] + 20, y + 25, 0.8))
    cajas.append(Caja("parametro", posiciones[1], y + 5, posiciones[1] + 20, y + 25))
    cajas.append(Caja("parametro", posiciones[2], y + 5, posiciones[2] + 20, y + 25))
    return cajas


class FichasFalsas:
    def __init__(self):
        self.llamadas = 0

    def candidatos(self, recortes):
        self.llamadas += 1
        resultado = []
        for recorte in recortes:
            resultado.append([(f"pa{int(recorte.mean())}", 1.0)])
        return resultado


def ordenada(cajas):
    bloques = agrupar(cajas)
    for b in bloques:
        ordenar_parametros(b)
    centros = []
    for b in encadenar(bloques):
        centros.append((b.centro[0], b.centro[1]))
    return centros


def primeros(ranuras):
    nombres = []
    for ranura in ranuras:
        nombres.append(ranura[0][0])
    return nombres


def test_cada_cara_queda_en_su_bloque():
    bloques = agrupar(bloque(0, 0) + bloque(200, 0))
    assert len(bloques) == 2
    for b in bloques:
        assert b.operacion is not None
        assert len(b.parametros) == 2


def test_una_cara_fuera_de_todo_bloque_se_ignora():
    cajas = bloque(0, 0) + [Caja("parametro", 500, 500, 520, 520)]
    bloques = agrupar(cajas)
    assert len(bloques[0].parametros) == 2


def test_con_cajas_superpuestas_la_cara_va_al_bloque_mas_cercano():
    a = Caja("bloque", 0, 0, 100, 100)
    b = Caja("bloque", 60, 60, 160, 160)
    cara = Caja("parametro", 80, 80, 90, 90)
    bloques = agrupar([a, b, cara])
    assert bloques[0].parametros == []
    assert bloques[1].parametros == [cara]


def test_un_conector_no_se_toma_como_operacion():
    cajas = [Caja("conector", 2, 2, 30, 28, 0.99)] + bloque(0, 0)
    b = agrupar(cajas)[0]
    assert b.operacion.clase == "PUSH"
    assert len(b.parametros) == 2


def test_los_parametros_se_ordenan_desde_la_operacion():
    b = agrupar(bloque(0, 0, operacion_a_la_izquierda=False))[0]
    ordenar_parametros(b)
    assert b.parametros[0].centro[0] > b.parametros[1].centro[0]


def test_la_cadena_sigue_el_sentido_de_lectura():
    centros = ordenada(bloque(400, 0) + bloque(0, 0) + bloque(200, 0))
    assert centros == [(50, 15), (250, 15), (450, 15)]


def test_la_cadena_al_reves_se_lee_al_reves():
    centros = ordenada(bloque(0, 0, False) + bloque(200, 0, False) + bloque(400, 0, False))
    assert centros == [(450, 15), (250, 15), (50, 15)]


def test_una_cadena_curva_se_recorre_por_vecinos():
    centros = ordenada(bloque(0, 0) + bloque(150, 60) + bloque(300, 160))
    assert centros == [(50, 15), (200, 75), (350, 175)]


def test_leer_arma_una_instruccion_por_bloque():
    cuadro = np.zeros((100, 600, 3), np.uint8)
    for x in range(600):
        cuadro[:, x] = x // 3
    fichas = FichasFalsas()
    instrucciones = leer(bloque(0, 0) + bloque(200, 0), cuadro, fichas)
    assert len(instrucciones) == 2
    assert len(instrucciones[0]) == 3
    assert len(instrucciones[1]) == 3
    assert instrucciones[0][0] == [("PUSH", 0.8), ("POP", 0.4)]
    assert primeros(instrucciones[0][1:]) == ["pa16", "pa26"]
    assert primeros(instrucciones[1][1:]) == ["pa82", "pa92"]
    assert fichas.llamadas == 1


def test_un_bloque_sin_operacion_deja_la_ranura_vacia():
    cajas = []
    for caja in bloque(0, 0):
        if caja.clase != "PUSH":
            cajas.append(caja)
    instrucciones = leer(cajas, np.zeros((100, 600, 3), np.uint8), FichasFalsas())
    assert instrucciones[0][0] == []
    assert len(instrucciones[0]) == 3


def test_un_pop_con_dos_parametros_se_corrige_a_push():
    cajas = []
    for caja in bloque(0, 0):
        if caja.clase == "PUSH":
            caja.clase = "POP"
        cajas.append(caja)
    lecturas = []
    for _ in range(3):
        lecturas.append(leer(cajas, np.zeros((100, 600, 3), np.uint8), FichasFalsas()))
    votada = votar(lecturas)[0]

    def aridad(nombres):
        return len(nombres) == {"PUSH": 3, "POP": 2}[nombres[0]]

    assert elegir(votada, aridad, 3)[0] == "PUSH"
