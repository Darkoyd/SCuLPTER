from collections import Counter

HUECO = "_"
SALTO = -1


def primero(ranura):
    if not ranura:
        return HUECO
    return ranura[0][0]


def parecido(a, b):
    if primero(a[0]) == HUECO or primero(b[0]) == HUECO:
        puntos = 0
    elif primero(a[0]) == primero(b[0]):
        puntos = 2
    else:
        puntos = -1
    for ranura_a, ranura_b in zip(a[1:], b[1:]):
        if primero(ranura_a) != HUECO and primero(ranura_a) == primero(ranura_b):
            puntos += 1
    return puntos


def alinear(referencia, otra):
    n, m = len(referencia), len(otra)
    tabla = []
    for _ in range(n + 1):
        tabla.append([0] * (m + 1))
    for i in range(1, n + 1):
        tabla[i][0] = i * SALTO
    for j in range(1, m + 1):
        tabla[0][j] = j * SALTO
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            tabla[i][j] = max(
                tabla[i - 1][j - 1] + parecido(referencia[i - 1], otra[j - 1]),
                tabla[i - 1][j] + SALTO,
                tabla[i][j - 1] + SALTO,
            )

    pareja = [None] * n
    i, j = n, m
    while i > 0 and j > 0:
        if tabla[i][j] == tabla[i - 1][j - 1] + parecido(referencia[i - 1], otra[j - 1]):
            pareja[i - 1] = otra[j - 1]
            i -= 1
            j -= 1
        elif tabla[i][j] == tabla[i - 1][j] + SALTO:
            i -= 1
        else:
            j -= 1
    return pareja


def votar_ranura(ranuras):
    puntaje = Counter()
    apoyo = Counter()
    for ranura in ranuras:
        for nombre, valor in ranura:
            puntaje[nombre] += valor
        if ranura:
            apoyo[ranura[0][0]] += 1
    orden = []
    for i, nombre in enumerate(puntaje):
        orden.append((-puntaje[nombre], i, nombre))
    orden.sort()
    votos = []
    for _, _, nombre in orden:
        votos.append((nombre, puntaje[nombre], apoyo[nombre]))
    return votos


def votar(lecturas):
    utiles = []
    for lectura in lecturas:
        if lectura:
            utiles.append(lectura)
    if not utiles:
        return []

    referencia = utiles[0]
    for lectura in utiles:
        if len(lectura) > len(referencia):
            referencia = lectura
    columnas = []
    for instruccion in referencia:
        columnas.append([instruccion])
    for lectura in utiles:
        if lectura is referencia:
            continue
        for columna, pareja in zip(columnas, alinear(referencia, lectura)):
            if pareja is not None:
                columna.append(pareja)

    programa = []
    for columna in columnas:
        if len(columna) * 2 < len(utiles):
            continue
        largos = Counter()
        for instruccion in columna:
            largos[len(instruccion)] += 1
        largo = 0
        veces = 0
        for n, cuantas in largos.items():
            if cuantas > veces or (cuantas == veces and n > largo):
                largo = n
                veces = cuantas
        votada = []
        for posicion in range(largo):
            ranuras = []
            for instruccion in columna:
                if posicion < len(instruccion):
                    ranuras.append(instruccion[posicion])
            votada.append(votar_ranura(ranuras))
        programa.append(votada)
    return programa


def elegir(votada, es_valida, minimo):
    incompleta = False
    for ranura in votada:
        if not ranura or ranura[0][0] == HUECO or ranura[0][2] < minimo:
            incompleta = True

    if incompleta:
        nombres = []
        for ranura in votada:
            if ranura and ranura[0][2] >= minimo:
                nombres.append(ranura[0][0])
            else:
                nombres.append(HUECO)
        return nombres

    combinaciones = [[]]
    for ranura in votada:
        nuevas = []
        for combinacion in combinaciones:
            for voto in ranura[:3]:
                nuevas.append(combinacion + [voto])
        combinaciones = nuevas
    orden = []
    for i, combinacion in enumerate(combinaciones):
        suma = 0.0
        for voto in combinacion:
            suma += voto[1]
        orden.append((-suma, i))
    orden.sort()
    for _, i in orden:
        nombres = []
        for voto in combinaciones[i]:
            nombres.append(voto[0])
        if es_valida(nombres):
            return nombres

    nombres = []
    for ranura in votada:
        nombres.append(ranura[0][0])
    return nombres
