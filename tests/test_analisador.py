import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.lexer import tokenizar, normalizar_palavra, PALAVRA, EXCLAMACAO, NUMERO
from src.lexicon import ESTRUTURAS
from src.pipeline import montar_analisador


def test_tokens_basicos():
    t = tokenizar("Chegou em 3 dias!!! Péssimo?")
    assert [x.tipo for x in t if x.tipo != "PONTUACAO"] == [PALAVRA, PALAVRA, NUMERO, PALAVRA, EXCLAMACAO, PALAVRA, "INTERROGACAO"]
    assert t[-2].norm == "pessimo"


def test_normalizacao():
    assert normalizar_palavra("MUUUUITO") == "muito"
    assert normalizar_palavra("Não") == "nao"


def test_quatro_estruturas_equivalentes():
    d = {"bom": 1.5, "ruim": -2.0, "otimo": 3.0, "pessimo": -3.0}
    for Cls in ESTRUTURAS.values():
        e = Cls(d)
        assert e.get("bom") == 1.5 and e.get("pessimo") == -3.0
        assert e.get("xyz") is None and e.get("bo") is None


def test_sentimento_negacao_e_dominio():
    an = montar_analisador(True)
    assert an.analisar("entrega excelente").rotulo == "positivo"
    assert an.analisar("entrega não foi excelente").compound < an.analisar("entrega foi excelente").compound
    assert an.analisar("a esteira parou durante a colheita").rotulo == "negativo"
    assert an.analisar("vibração alta no mancal").rotulo == "negativo"
    assert an.analisar("mancal lubrificado e temperatura normal").rotulo == "positivo"
    assert an.analisar("chegou antes do prazo").rotulo == "positivo"
    assert an.analisar("chegou fora do prazo").rotulo == "negativo"
    assert an.analisar("").rotulo == "neutro"
