from dataclasses import dataclass, field

import numpy as np

from lector.detector import OPERACIONES

GEMELAS = {"PUSH": "POP", "POP": "PUSH"}


@dataclass
class Bloque:
    caja: object
    operacion: object = None
    parametros: list = field(default_factory=list)

    @property
    def centro(self):
        return np.array(self.caja.centro)


def agrupar(cajas):
    bloques = []
    for caja in cajas:
        if caja.clase == "bloque":
            bloques.append(Bloque(caja))
    for cara in cajas:
        if cara.clase != "parametro" and cara.clase not in OPERACIONES:
            continue
        punto = np.array(cara.centro)
        dueno = None
        menor = 0.0
        for bloque in bloques:
            if not bloque.caja.contiene(cara.centro):
                continue
            distancia = np.linalg.norm(bloque.centro - punto)
            if dueno is None or distancia < menor:
                dueno = bloque
                menor = distancia
        if dueno is None:
            continue
        if cara.clase == "parametro":
            dueno.parametros.append(cara)
        elif dueno.operacion is None or cara.confianza > dueno.operacion.confianza:
            dueno.operacion = cara
    return bloques


def ordenar_parametros(bloque):
    if bloque.operacion is None:
        return
    inicio = np.array(bloque.operacion.centro)
    distancias = []
    for i, cara in enumerate(bloque.parametros):
        distancias.append((np.linalg.norm(np.array(cara.centro) - inicio), i))
    distancias.sort()
    ordenados = []
    for _, i in distancias:
        ordenados.append(bloque.parametros[i])
    bloque.parametros = ordenados


def direccion(bloque):
    if bloque.operacion is None or not bloque.parametros:
        return None
    inicio = np.array(bloque.operacion.centro)
    centros = []
    for cara in bloque.parametros:
        centros.append(cara.centro)
    vector = np.mean(centros, axis=0) - inicio
    largo = np.linalg.norm(vector)
    if largo == 0:
        return None
    return vector / largo


def encadenar(bloques):
    if len(bloques) < 2:
        return list(bloques)

    centros = []
    for bloque in bloques:
        centros.append(bloque.centro)
    centro = np.mean(centros, axis=0)

    actual = bloques[0]
    lejos = -1.0
    for bloque in bloques:
        distancia = np.linalg.norm(bloque.centro - centro)
        if distancia > lejos:
            lejos = distancia
            actual = bloque

    cadena = [actual]
    pendientes = []
    for bloque in bloques:
        if bloque is not actual:
            pendientes.append(bloque)
    while pendientes:
        cerca = None
        menor = 0.0
        for bloque in pendientes:
            distancia = np.linalg.norm(bloque.centro - cadena[-1].centro)
            if cerca is None or distancia < menor:
                cerca = bloque
                menor = distancia
        cadena.append(cerca)
        pendientes.remove(cerca)

    acuerdo = 0.0
    for anterior, siguiente in zip(cadena, cadena[1:]):
        sentido = direccion(anterior)
        if sentido is not None:
            acuerdo += float(sentido @ (siguiente.centro - anterior.centro))
    if acuerdo < 0:
        cadena.reverse()
    return cadena


def leer(cajas, cuadro, fichas):
    bloques = agrupar(cajas)
    for bloque in bloques:
        ordenar_parametros(bloque)
    cadena = encadenar(bloques)

    recortes = []
    for bloque in cadena:
        for cara in bloque.parametros:
            recortes.append(cara.recortar(cuadro))
    candidatos = fichas.candidatos(recortes)

    instrucciones = []
    k = 0
    for bloque in cadena:
        ranuras = [[]]
        if bloque.operacion is not None:
            clase = bloque.operacion.clase
            confianza = bloque.operacion.confianza
            ranuras[0].append((clase, confianza))
            if clase in GEMELAS:
                ranuras[0].append((GEMELAS[clase], confianza / 2))
        for _ in bloque.parametros:
            ranuras.append(candidatos[k])
            k += 1
        instrucciones.append(ranuras)
    return instrucciones
