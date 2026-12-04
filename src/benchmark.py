"""
Experimentos de complexidade (medição empírica para confrontar com a teoria).

  Exp. 1  tokenização:        tempo x tamanho do texto L        esperado: linear, O(L)
  Exp. 2  consulta ao léxico: tempo x tamanho do léxico m        esperado: lista O(m), binária O(log m), hash/trie ~O(1)
  Exp. 3  pipeline completo:  tempo x nº de relatos N            esperado: linear, O(N)

O volume de texto vem de REPETIR o corpus do WineFlow (data/relatos_wineflow.tsv): o benchmark mede tempo,
não qualidade, então o que importa é o tamanho da entrada e não o conteúdo ser inédito.
"""
from __future__ import annotations

import json
import random
import string
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .lexer import PALAVRA, tokenizar, tokenizar_regex
from .lexicon import ESTRUTURAS, carregar_lexico
from .pipeline import LEX, OUT, montar_analisador
from .relatos import carregar

VOLUME = 20_000  # nº de relatos usados nos experimentos 1 e 3


def _tempo(f, reps=3):
    melhor = float("inf")
    for _ in range(reps):
        t0 = time.perf_counter(); f(); melhor = min(melhor, time.perf_counter() - t0)
    return melhor


def _slope(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def rodar() -> dict:
    base = [r["texto"] for r in carregar()]
    textos = (base * (VOLUME // len(base) + 1))[:VOLUME]
    res: dict = {}

    # ---- Exp. 1: tokenização vs L
    corpus = " ".join(textos)
    tamanhos = [1_000, 2_000, 5_000, 10_000, 20_000, 50_000, 100_000, 200_000, 500_000, 1_000_000]
    t_scan, t_re = [], []
    for L in tamanhos:
        s = corpus[:L]
        t_scan.append(_tempo(lambda: tokenizar(s)))
        t_re.append(_tempo(lambda: tokenizar_regex(s)))
    res["exp1"] = {"L": tamanhos, "t_scanner_s": t_scan, "t_regex_s": t_re,
                   "inclinacao_loglog_scanner": _slope(tamanhos, t_scan),
                   "inclinacao_loglog_regex": _slope(tamanhos, t_re)}

    # ---- Exp. 2: consulta ao léxico vs m
    random.seed(1)
    real = carregar_lexico(LEX)
    palavras_corpus = [t.norm for t in tokenizar(" ".join(base)) if t.tipo == PALAVRA]
    consultas = random.choices(palavras_corpus, k=600)
    ms = [100, 300, 1_000, 3_000, 10_000, 30_000, 100_000]
    exp2 = {nome: [] for nome in ESTRUTURAS}
    base_items = list(real.items())
    for m in ms:
        d = dict(base_items[:m])
        while len(d) < m:  # completa com palavras sintéticas
            d["".join(random.choices(string.ascii_lowercase, k=random.randint(4, 10)))] = 1.0
        for nome, Cls in ESTRUTURAS.items():
            est = Cls(d)
            t = _tempo(lambda: [est.get(w) for w in consultas], reps=2)
            exp2[nome].append(t / len(consultas) * 1e6)  # µs por consulta
    res["exp2"] = {"m": ms, "us_por_consulta": exp2,
                   "inclinacao_loglog": {n: _slope(ms, v) for n, v in exp2.items()}}

    # ---- Exp. 3: pipeline completo vs N
    an = montar_analisador(True)
    Ns = [500, 1_000, 2_000, 5_000, 10_000, VOLUME]
    t_pipe = [_tempo(lambda: [an.analisar(t) for t in textos[:N]], reps=2) for N in Ns]
    ntok = [sum(len(tokenizar(t)) for t in textos[:N]) for N in Ns]
    res["exp3"] = {"N": Ns, "tokens_total": ntok, "t_s": t_pipe,
                   "inclinacao_loglog_vs_N": _slope(Ns, t_pipe),
                   "inclinacao_loglog_vs_tokens": _slope(ntok, t_pipe),
                   "us_por_token": [t / k * 1e6 for t, k in zip(t_pipe, ntok)]}

    OUT.mkdir(exist_ok=True)
    (OUT / "benchmark.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    ax[0].loglog(tamanhos, t_scan, "o-", label=f"scanner manual (incl. {res['exp1']['inclinacao_loglog_scanner']:.2f})")
    ax[0].loglog(tamanhos, t_re, "s-", label=f"regex (incl. {res['exp1']['inclinacao_loglog_regex']:.2f})")
    ax[0].loglog(tamanhos, [t_scan[0] * L / tamanhos[0] for L in tamanhos], "k--", lw=0.8, label="referência O(L)")
    ax[0].set(xlabel="tamanho do texto L (caracteres)", ylabel="tempo (s)", title="Exp. 1 – Tokenização")
    ax[0].legend(fontsize=8)
    for nome, v in exp2.items():
        ax[1].loglog(ms, v, "o-", label=f"{nome} (incl. {res['exp2']['inclinacao_loglog'][nome]:.2f})")
    ax[1].set(xlabel="tamanho do léxico m", ylabel="µs por consulta", title="Exp. 2 – Consulta ao léxico")
    ax[1].legend(fontsize=8)
    ax[2].loglog(Ns, t_pipe, "o-", label=f"medido (incl. {res['exp3']['inclinacao_loglog_vs_N']:.2f})")
    ax[2].loglog(Ns, [t_pipe[0] * N / Ns[0] for N in Ns], "k--", lw=0.8, label="referência O(N)")
    ax[2].set(xlabel="nº de relatos N", ylabel="tempo (s)", title="Exp. 3 – Pipeline completo")
    ax[2].legend(fontsize=8)
    for a in ax:
        a.grid(True, which="both", alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "benchmark_complexidade.png", dpi=140); plt.close(fig)
    return res
