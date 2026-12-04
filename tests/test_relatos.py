import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import relatos  # noqa: E402


def test_corpus_carrega_e_tem_tres_classes_nas_duas_partes():
    rs = relatos.carregar()
    assert {r["rotulo_ref"] for r in rs} == {"positivo", "negativo", "neutro"}
    assert {r["parte"] for r in rs} == {"dev", "teste"}
    textos = [r["texto"] for r in rs]
    assert len(textos) == len(set(textos))  # sem relatos duplicados
    assert min(len(t) for t in textos) > 10


def test_metricas_em_caso_pequeno():
    rs = [
        {"rotulo_ref": "positivo", "rotulo_pred": "positivo", "compound": 0.5},
        {"rotulo_ref": "negativo", "rotulo_pred": "negativo", "compound": -0.5},
        {"rotulo_ref": "neutro", "rotulo_pred": "positivo", "compound": 0.2},
        {"rotulo_ref": "negativo", "rotulo_pred": "neutro", "compound": 0.0},
    ]
    m = relatos.metricas(rs)
    assert m["n"] == 4 and m["acuracia_3_classes"] == 0.5
    assert m["acuracia_binaria"] == 0.667  # 2 de 3 (o negativo previsto neutro tem compound 0.0, vira positivo)
