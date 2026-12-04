"""
Avaliação no corpus PRÓPRIO do WineFlow (data/relatos_wineflow.tsv): relatos curtos sobre as esteiras,
com rótulo humano (positivo/negativo/neutro) e uma coluna `parte`:
  dev   -> pode olhar os erros para melhorar o léxico
  teste -> só mede; não se ajusta nada olhando os erros daqui
Complexidade: O(N · k̄), uma passada por relato.
"""
from __future__ import annotations

import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .pipeline import DATA, OUT, montar_analisador

ARQUIVO = DATA / "relatos_wineflow.tsv"
CLASSES = ("negativo", "neutro", "positivo")
PARTES = ("dev", "teste")


def carregar(caminho=ARQUIVO) -> list[dict]:
    relatos = []
    for n, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1):
        if not linha.strip() or linha.startswith("#"):
            continue
        campos = linha.split("\t")
        if len(campos) != 3:
            raise ValueError(f"linha {n}: esperado 'rotulo<TAB>parte<TAB>relato' (3 colunas separadas por TAB)")
        rotulo, parte, texto = (c.strip() for c in campos)
        if rotulo not in CLASSES:
            raise ValueError(f"linha {n}: rótulo '{rotulo}' inválido (use {', '.join(CLASSES)})")
        if parte not in PARTES:
            raise ValueError(f"linha {n}: parte '{parte}' inválida (use dev ou teste)")
        relatos.append({"rotulo_ref": rotulo, "parte": parte, "texto": texto})
    return relatos


def analisar(relatos: list[dict], usar_dominio: bool = True) -> list[dict]:
    an = montar_analisador(usar_dominio)
    saida = []
    for r in relatos:
        s = an.analisar(r["texto"])
        saida.append({**r, "rotulo_pred": s.rotulo, "compound": s.compound, "termos": s.termos})
    return saida


def metricas(rs: list[dict]) -> dict:
    n = len(rs)
    acc3 = sum(r["rotulo_pred"] == r["rotulo_ref"] for r in rs) / n
    # binário: só referência positiva/negativa; predição decidida pelo sinal do compound
    b = [r for r in rs if r["rotulo_ref"] != "neutro"]
    acc_bin = sum(("positivo" if r["compound"] >= 0 else "negativo") == r["rotulo_ref"] for r in b) / len(b)
    por_classe = {}
    for c in CLASSES:
        tp = sum(r["rotulo_pred"] == c and r["rotulo_ref"] == c for r in rs)
        fp = sum(r["rotulo_pred"] == c and r["rotulo_ref"] != c for r in rs)
        fn = sum(r["rotulo_pred"] != c and r["rotulo_ref"] == c for r in rs)
        p = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
        por_classe[c] = {"precisao": round(p, 3), "recall": round(rc, 3), "f1": round(f1, 3),
                         "suporte": sum(r["rotulo_ref"] == c for r in rs)}
    macro = round(sum(v["f1"] for v in por_classe.values()) / 3, 3)
    return {"n": n, "acuracia_3_classes": round(acc3, 3), "acuracia_binaria": round(acc_bin, 3),
            "f1_macro": macro, "por_classe": por_classe}


def rodar():
    relatos = carregar()
    res, final = {}, []
    for nome, dom in (("lexico_base_LeIA", False), ("base_+_dominio_wineflow", True)):
        r = analisar(relatos, dom)
        for parte in PARTES:
            sub = [x for x in r if x["parte"] == parte]
            if sub:
                res[f"{nome}/{parte}"] = metricas(sub)
        if dom:
            final = r
    OUT.mkdir(exist_ok=True)
    (OUT / "metricas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(OUT / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["parte", "rotulo_ref", "rotulo_pred", "compound", "texto", "termos"])
        for x in final:
            w.writerow([x["parte"], x["rotulo_ref"], x["rotulo_pred"], x["compound"], x["texto"],
                        " ".join(f"{k}:{v}" for k, v in x["termos"])])

    teste = [x for x in final if x["parte"] == "teste"]
    if teste:
        cm = [[sum(x["rotulo_ref"] == a and x["rotulo_pred"] == b for x in teste) for b in CLASSES] for a in CLASSES]
        fig, ax = plt.subplots(figsize=(4.6, 4))
        ax.imshow(cm, cmap="Reds")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, cm[i][j], ha="center", va="center")
        ax.set_xticks(range(3), CLASSES); ax.set_yticks(range(3), CLASSES)
        ax.set_xlabel("previsto"); ax.set_ylabel("rótulo humano")
        ax.set_title("Relatos WineFlow – partição de teste")
        fig.tight_layout(); fig.savefig(OUT / "matriz_confusao.png", dpi=140); plt.close(fig)

    # só os erros da parte dev são devolvidos: os de teste ficam escondidos de propósito
    erros_dev = [x for x in final if x["parte"] == "dev" and x["rotulo_pred"] != x["rotulo_ref"]]
    return res, erros_dev
