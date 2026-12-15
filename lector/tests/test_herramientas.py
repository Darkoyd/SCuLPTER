import cv2
import numpy as np

from lector.detector import Caja
from lector.herramientas.entrenar import escribir_yaml
from lector.herramientas.entrenar_fichas import preparar
from lector.herramientas.prellenar import renglones
from lector.herramientas.ver import dibujar


def test_las_etiquetas_quedan_en_formato_yolo():
    cajas = [Caja("PUSH", 100, 50, 300, 150)]
    assert renglones(cajas, 1000, 500) == "2 0.200000 0.200000 0.200000 0.200000\n"


def test_el_signo_de_pregunta_es_una_clase_valida_en_yaml(tmp_path):
    texto = escribir_yaml(tmp_path).read_text()
    assert '  7: "?"' in texto
    assert '  15: "conector"' in texto
    assert '  16: "T"' in texto


def test_una_caja_repite_a_otra_de_su_clase_casi_en_el_mismo_lugar():
    caja = Caja("bloque", 0, 0, 100, 30)
    assert caja.repite(Caja("bloque", 5, 0, 105, 30))
    assert not caja.repite(Caja("bloque", 90, 0, 190, 30))
    assert not caja.repite(Caja("PUSH", 5, 0, 105, 30))


def test_dibujar_no_cambia_el_cuadro_original():
    cuadro = np.zeros((200, 400, 3), np.uint8)
    cajas = [
        Caja("bloque", 10, 10, 200, 80),
        Caja("PUSH", 20, 20, 60, 70),
        Caja("parametro", 80, 20, 120, 70),
    ]
    vista = dibujar(cuadro, cajas, None)
    assert vista.shape == cuadro.shape
    assert vista.any()
    assert not cuadro.any()


def test_las_variantes_de_una_ficha_quedan_junto_a_sus_recortes(tmp_path):
    for nombre in ["a", "4"]:
        carpeta = tmp_path / "recortes" / nombre
        carpeta.mkdir(parents=True)
        for i in range(10):
            cv2.imwrite(str(carpeta / f"{i}.png"), np.full((40, 50, 3), 200, np.uint8))
    preparar(tmp_path / "recortes", tmp_path / "datos", 3, np.random.default_rng(0))
    for nombre in ["a", "4"]:
        assert len(list((tmp_path / "datos" / "train" / nombre).glob("*.png"))) == 12
        assert len(list((tmp_path / "datos" / "val" / nombre).glob("*.png"))) == 1
