"""
Analisador léxico (scanner) escrito à mão.

Lê o texto caractere a caractere, UMA única vez, da esquerda para a direita,
e devolve uma lista de tokens. Cada caractere é visitado no máximo O(1) vezes,
então a tokenização custa  T(n) = O(n)  no tamanho do texto, e usa  O(k)
de memória extra para os k tokens produzidos.

Tipos de token:
    PALAVRA      sequência de letras (aceita hífen/apóstrofo no meio: "guarda-roupa")
    NUMERO       sequência de dígitos
    EXCLAMACAO   uma ou mais '!' seguidas
    INTERROGACAO uma ou mais '?' seguidas
    PONTUACAO    . , ; : ... etc.
    SIMBOLO      qualquer outro (emojis, símbolos)
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

PALAVRA = "PALAVRA"
NUMERO = "NUMERO"
EXCLAMACAO = "EXCLAMACAO"
INTERROGACAO = "INTERROGACAO"
PONTUACAO = "PONTUACAO"
SIMBOLO = "SIMBOLO"

_PONTUACAO = set(".,;:…()[]{}\"'«»-–—/\\")
_REPETIDAS = re.compile(r"(.)\1{2,}")


def sem_acento(s: str) -> str:
    """Remove acentos (NFD + descarta marcas combinantes). O(len(s))."""
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def normalizar_palavra(lexema: str) -> str:
    """minúsculas + sem acento + 'muuuuito' -> 'muito'. O(len(lexema))."""
    return _REPETIDAS.sub(r"\1", sem_acento(lexema.lower()))


@dataclass(slots=True)
class Token:
    tipo: str
    lexema: str
    pos: int
    norm: str = ""  # só para PALAVRA


def tokenizar(texto: str) -> list[Token]:
    texto = unicodedata.normalize("NFC", texto)
    n = len(texto)
    i = 0
    out: list[Token] = []
    while i < n:
        c = texto[i]
        if c.isspace():
            i += 1
        elif c.isalpha():
            j = i + 1
            while j < n and (
                texto[j].isalpha()
                or (texto[j] in "-'" and j + 1 < n and texto[j + 1].isalpha())
            ):
                j += 1
            lex = texto[i:j]
            out.append(Token(PALAVRA, lex, i, normalizar_palavra(lex)))
            i = j
        elif c.isdigit():
            j = i + 1
            while j < n and texto[j].isdigit():
                j += 1
            out.append(Token(NUMERO, texto[i:j], i))
            i = j
        elif c == "!" or c == "?":
            j = i + 1
            while j < n and texto[j] == c:
                j += 1
            out.append(Token(EXCLAMACAO if c == "!" else INTERROGACAO, texto[i:j], i))
            i = j
        elif c in _PONTUACAO:
            out.append(Token(PONTUACAO, c, i))
            i += 1
        else:
            out.append(Token(SIMBOLO, c, i))
            i += 1
    return out


# Alternativa com expressão regular (também O(n)); usada só no benchmark.
_RE_TOKEN = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*|\d+|!+|\?+|[^\w\s]", re.UNICODE)


def tokenizar_regex(texto: str) -> list[str]:
    return _RE_TOKEN.findall(unicodedata.normalize("NFC", texto))
