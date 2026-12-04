"""
Pontuação de sentimento baseada em léxico (estilo VADER/LeIA).

Passagem única sobre os tokens. Para cada palavra do léxico olhamos apenas janelas
de tamanho CONSTANTE (3 palavras para trás: negação e intensificador), então:

    T(n) = O(n) tokens  (n = nº de tokens do comentário), com consulta O(1) no hash
    N comentários  ->  O(N · n̄)
    Espaço extra: O(n) para a lista de valências.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .lexer import PALAVRA, EXCLAMACAO, tokenizar

FATOR_NEGACAO = -0.74
INCR = 0.293
JANELA = 3
LIMIAR = 0.05


@dataclass
class Resultado:
    compound: float
    rotulo: str
    n_tokens: int
    n_no_lexico: int
    termos: list[tuple[str, float]] = field(default_factory=list)


class Analisador:
    def __init__(self, lexico, negadores: set[str], intensificadores: dict[str, int],
                 expressoes: dict[str, float] | None = None):
        self.lex = lexico
        self.expr = expressoes or {}
        self.neg = negadores
        self.intens = intensificadores

    def analisar(self, texto: str) -> Resultado:
        toks = tokenizar(texto)
        palavras = [t for t in toks if t.tipo == PALAVRA]
        n_excl = sum(len(t.lexema) for t in toks if t.tipo == EXCLAMACAO)
        tem_minuscula = any(t.lexema.islower() for t in palavras)

        vals: list[float] = [0.0] * len(palavras)
        termos: list[tuple[str, float]] = []
        achados = 0
        idx_mas = -1

        coberto_ate = -1  # índice até onde uma expressão já consumiu palavras
        for i, p in enumerate(palavras):
            if i <= coberto_ate:
                continue
            if p.norm == "mas" or p.norm == "porem" or p.norm == "contudo":
                idx_mas = i
            # expressões de 3 e 2 palavras: no máximo 2 consultas extras (constante)
            v = None
            nome = p.norm
            for tam in (3, 2):
                if self.expr and i + tam <= len(palavras):
                    chave = " ".join(x.norm for x in palavras[i:i + tam])
                    ve = self.expr.get(chave)
                    if ve is not None:
                        v, nome, coberto_ate = ve, chave, i + tam - 1
                        break
            if v is None:
                v = self.lex.get(p.norm)  # consulta O(1) ao léxico
            if v is None:
                continue
            achados += 1
            # CAIXA ALTA enfatiza ("PÉSSIMO"), só se o texto tem mistura de caixa
            if p.lexema.isupper() and len(p.lexema) > 2 and tem_minuscula:
                v += math.copysign(0.733, v)
            # janela constante (≤3) para trás
            for k in range(1, JANELA + 1):
                if i - k < 0:
                    break
                ant = palavras[i - k].norm
                s = self.intens.get(ant)
                if s:
                    v += math.copysign(INCR * s * (1 - 0.05 * (k - 1)), v)
            if any(palavras[i - k].norm in self.neg for k in range(1, JANELA + 1) if i - k >= 0):
                v *= FATOR_NEGACAO
            vals[i] = v
            termos.append((nome, round(v, 2)))

        # "mas": o que vem antes pesa menos, o que vem depois pesa mais
        if idx_mas >= 0:
            for i in range(len(vals)):
                if i < idx_mas:
                    vals[i] *= 0.5
                elif i > idx_mas:
                    vals[i] *= 1.5

        soma = sum(vals)
        if soma != 0 and n_excl:
            soma += math.copysign(min(n_excl, 4) * 0.292, soma)
        compound = soma / math.sqrt(soma * soma + 15)
        rotulo = "positivo" if compound >= LIMIAR else "negativo" if compound <= -LIMIAR else "neutro"
        return Resultado(round(compound, 4), rotulo, len(toks), achados, termos)
