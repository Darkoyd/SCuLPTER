from lector.votacion import HUECO, alinear, elegir, votar


def instruccion(nombres, parecido=0.9):
    ranuras = []
    for nombre in nombres:
        ranuras.append([(nombre, parecido)])
    return ranuras


PUSH = instruccion(["PUSH", "a", "2"])
DUP = instruccion(["DUP", "a"])
ADD = instruccion(["ADD", "a"])


def siempre(nombres):
    return True


def sin_mov(nombres):
    return nombres[0] != "MOV"


def nombres(programa, es_valida=siempre, minimo=1):
    elegidos = []
    for votada in programa:
        elegidos.append(elegir(votada, es_valida, minimo))
    return elegidos


def test_dos_lecturas_iguales_se_alinean_una_a_una():
    assert alinear([PUSH, DUP, ADD], [PUSH, DUP, ADD]) == [PUSH, DUP, ADD]


def test_una_camara_que_no_vio_un_bloque_deja_un_hueco_en_la_alineacion():
    assert alinear([PUSH, DUP, ADD], [PUSH, ADD]) == [PUSH, None, ADD]


def test_gana_lo_que_ven_mas_camaras():
    otra = instruccion(["PUSH", "b", "2"])
    programa = votar([[PUSH], [PUSH], [otra]])
    assert nombres(programa) == [["PUSH", "a", "2"]]


def test_lo_que_ve_una_de_dos_camaras_queda_como_hueco():
    programa = votar([[PUSH, DUP], [PUSH]])
    assert nombres(programa, minimo=2) == [["PUSH", "a", "2"], [HUECO, HUECO]]


def test_un_bloque_que_casi_nadie_ve_se_descarta():
    programa = votar([[PUSH, DUP], [PUSH], [PUSH]])
    assert nombres(programa) == [["PUSH", "a", "2"]]


def test_el_lenguaje_descarta_la_combinacion_invalida():
    dudosa = [
        [("MOV", 0.9), ("PUSH", 0.8)],
        [("a", 0.9)],
        [("2", 0.9)],
    ]
    programa = votar([[dudosa], [dudosa]])
    assert nombres(programa, sin_mov, minimo=2) == [["PUSH", "a", "2"]]


def test_sin_lecturas_no_hay_programa():
    assert votar([[], []]) == []


def sin_hueco(nombres):
    return HUECO not in nombres


def test_una_ficha_desconocida_queda_como_hueco():
    desconocida = [[("DIV", 0.9)], [("a", 0.9)], [(HUECO, 0.6), ("3", 0.4)]]
    programa = votar([[desconocida], [desconocida]])
    assert nombres(programa, sin_hueco, minimo=2) == [["DIV", "a", HUECO]]
