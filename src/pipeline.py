"""Caminhos do projeto e montagem do analisador (léxico + negadores + intensificadores + expressões)."""
from __future__ import annotations

from pathlib import Path

from .lexicon import (HashLexico, carregar_expressoes, carregar_intensificadores,
                      carregar_lexico, carregar_negadores)
from .sentiment import Analisador

RAIZ = Path(__file__).resolve().parent.parent
LEX = RAIZ / "lexicons"
DATA = RAIZ / "data"
OUT = RAIZ / "outputs"


def montar_analisador(usar_dominio: bool = True) -> Analisador:
    lex = HashLexico(carregar_lexico(LEX, usar_dominio))
    expr = carregar_expressoes(LEX) if usar_dominio else {}
    return Analisador(lex, carregar_negadores(LEX), carregar_intensificadores(LEX), expr)
