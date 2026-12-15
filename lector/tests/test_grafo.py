from lector.grafo import Estable, Grafo


def doble(valores):
    return valores[0] * 2


def triple(valores):
    return valores[0] * 3


def positivo(valores):
    return valores[0] > 0


def test_un_nodo_se_calcula_una_vez_por_cambio_aunque_tenga_dos_caminos():
    grafo = Grafo()
    fuente = grafo.fuente("x")
    a = grafo.derivado("doble", doble, [fuente])
    b = grafo.derivado("triple", triple, [fuente])
    vistos = []

    def suma(valores):
        vistos.append((valores[0], valores[1]))
        return valores[0] + valores[1]

    grafo.derivado("suma", suma, [a, b])
    grafo.propagar({fuente: 1})
    grafo.propagar({fuente: 2})
    assert vistos == [(2, 3), (4, 6)]


def test_si_un_valor_no_cambia_no_se_avisa_hacia_adelante():
    grafo = Grafo()
    fuente = grafo.fuente("x")
    signo = grafo.derivado("signo", positivo, [fuente])
    avisos = []

    def avisar(valor, version):
        avisos.append((valor, version))

    grafo.escuchar(signo, avisar)
    for x in [1, 2, 3, -1]:
        grafo.propagar({fuente: x})
    assert avisos == [(True, 1), (False, 2)]


def test_las_camaras_de_una_ronda_se_votan_juntas():
    grafo = Grafo()
    a = grafo.fuente("camara 0")
    b = grafo.fuente("camara 1")
    vistos = []

    def votar(valores):
        vistos.append((valores[0], valores[1]))
        return (valores[0], valores[1])

    grafo.derivado("votacion", votar, [a, b])
    grafo.propagar({a: 1, b: 1})
    grafo.propagar({a: 2, b: 2})
    assert vistos == [(1, 1), (2, 2)]


def test_estable_espera_varias_votaciones_iguales():
    estable = Estable(veces=3)
    programa = [["PUSH", "a", "2"]]
    assert estable([(1, programa)]) is None
    assert estable([(2, programa)]) is None
    assert estable([(3, programa)]) == programa


def test_estable_ignora_un_cuadro_ruidoso_en_medio():
    estable = Estable(veces=2)
    viejo = [["PUSH", "a", "2"]]
    nuevo = [["PUSH", "a", "3"]]
    estable([(1, viejo)])
    estable([(2, viejo)])
    assert estable([(3, nuevo)]) == viejo
    assert estable([(4, viejo)]) == viejo
    estable([(5, nuevo)])
    assert estable([(6, nuevo)]) == nuevo
