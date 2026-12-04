"""
Quatro estruturas de dados para o MESMO léxico (palavra -> valência),
para comparar o custo de uma consulta (q = nº de consultas, m = tamanho do léxico,
L = tamanho médio da palavra):

    ListaLexico    lista não ordenada, busca linear          O(m)   por consulta
    OrdenadoLexico lista ordenada + busca binária (bisect)   O(log m · L)
    HashLexico     dict do Python (tabela hash)              O(L)  (≈ O(1) p/ L pequeno)
    TrieLexico     árvore de prefixos                        O(L)   independe de m

Custo de construção:  Lista O(m) · Ordenado O(m log m) · Hash O(m·L) · Trie O(m·L)
Espaço:               todos O(m·L) (a trie pode compartilhar prefixos)
"""
from __future__ import annotations

import bisect
from pathlib import Path

from .lexer import normalizar_palavra


class ListaLexico:
    nome = "lista (busca linear)"

    def __init__(self, d: dict[str, float]):
        self.itens = list(d.items())

    def get(self, w):
        for k, v in self.itens:  # percorre até m itens
            if k == w:
                return v
        return None


class OrdenadoLexico:
    nome = "ordenado (busca binária)"

    def __init__(self, d: dict[str, float]):
        pares = sorted(d.items())
        self.chaves = [k for k, _ in pares]
        self.valores = [v for _, v in pares]

    def get(self, w):
        i = bisect.bisect_left(self.chaves, w)
        if i < len(self.chaves) and self.chaves[i] == w:
            return self.valores[i]
        return None


class HashLexico:
    nome = "hash (dict)"

    def __init__(self, d: dict[str, float]):
        self.d = dict(d)

    def get(self, w):
        return self.d.get(w)


class TrieLexico:
    nome = "trie"
    _FIM = "$"

    def __init__(self, d: dict[str, float]):
        self.raiz: dict = {}
        for palavra, v in d.items():
            no = self.raiz
            for ch in palavra:
                no = no.setdefault(ch, {})
            no[self._FIM] = v

    def get(self, w):
        no = self.raiz
        for ch in w:
            no = no.get(ch)
            if no is None:
                return None
        return no.get(self._FIM)


ESTRUTURAS = {
    "lista": ListaLexico,
    "ordenado": OrdenadoLexico,
    "hash": HashLexico,
    "trie": TrieLexico,
}


# ---------------------------------------------------------------- carregamento
def _ler_tsv(caminho: Path) -> dict[str, float]:
    """Lê 'palavra<TAB>valência'. Chaves normalizadas (sem acento); colisões -> média."""
    acum: dict[str, list[float]] = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.startswith("#"):
            continue
        partes = linha.split("\t")
        if len(partes) < 2 or " " in partes[0].strip():
            continue  # ignora expressões com mais de uma palavra
        try:
            v = float(partes[1])
        except ValueError:
            continue
        acum.setdefault(normalizar_palavra(partes[0].strip()), []).append(v)
    return {k: sum(vs) / len(vs) for k, vs in acum.items()}


def carregar_lexico(pasta: Path, usar_dominio: bool = True) -> dict[str, float]:
    """Léxico base (LeIA) + léxico de domínio (esteiras de vinícola / manutenção).
    O de domínio SOBRESCREVE o base quando a palavra existe nos dois."""
    base = _ler_tsv(pasta / "lexico_base_leia.tsv")
    if usar_dominio and (pasta / "lexico_dominio_wineflow.tsv").exists():
        base.update(_ler_tsv(pasta / "lexico_dominio_wineflow.tsv"))
    return base


def carregar_negadores(pasta: Path) -> set[str]:
    return {normalizar_palavra(l) for l in (pasta / "negadores.txt").read_text(encoding="utf-8").split() if l}


def carregar_intensificadores(pasta: Path) -> dict[str, int]:
    d = {}
    for linha in (pasta / "intensificadores.tsv").read_text(encoding="utf-8").splitlines():
        if linha.strip():
            w, t = linha.split("\t")
            d[normalizar_palavra(w)] = 1 if t.strip() == "INCR" else -1
    return d


def carregar_expressoes(pasta: Path) -> dict[str, float]:
    """Expressões de 2-3 palavras, ex.: 'antes do prazo' -> 2.5."""
    d: dict[str, float] = {}
    f = pasta / "expressoes_dominio.tsv"
    if not f.exists():
        return d
    for linha in f.read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.startswith("#"):
            continue
        chave, v = linha.split("\t")
        d[" ".join(normalizar_palavra(w) for w in chave.split())] = float(v)
    return d
