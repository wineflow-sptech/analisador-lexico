from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .pipeline import OUT, analisar_df, montar_analisador

CLASSES = ["negativo", "neutro", "positivo"]


def metricas(r: pd.DataFrame) -> dict:
    acc3 = float((r.rotulo_pred == r.rotulo_ref).mean())
    # binário: só referência positiva/negativa; predição decidida pelo sinal do compound
    b = r[r.rotulo_ref != "neutro"]
    pred_bin = b.compound.map(lambda c: "positivo" if c >= 0 else "negativo")
    acc_bin = float((pred_bin == b.rotulo_ref).mean())
    por_classe = {}
    for c in CLASSES:
        tp = int(((r.rotulo_pred == c) & (r.rotulo_ref == c)).sum())
        fp = int(((r.rotulo_pred == c) & (r.rotulo_ref != c)).sum())
        fn = int(((r.rotulo_pred != c) & (r.rotulo_ref == c)).sum())
        p = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
        por_classe[c] = {"precisao": round(p, 3), "recall": round(rc, 3), "f1": round(f1, 3), "suporte": int((r.rotulo_ref == c).sum())}
    macro = round(sum(v["f1"] for v in por_classe.values()) / 3, 3)
    return {"n": len(r), "acuracia_3_classes": round(acc3, 3), "acuracia_binaria": round(acc_bin, 3),
            "f1_macro": macro, "por_classe": por_classe}


def rodar(df: pd.DataFrame) -> dict:
    res = {}
    for nome, dom in (("lexico_base_LeIA", False), ("base_+_dominio_wineflow", True)):
        r = analisar_df(df, montar_analisador(dom))
        for part in ("treino", "teste"):
            res[f"{nome}/{part}"] = metricas(r[r.particao == part])
        if dom:
            final = r
    OUT.mkdir(exist_ok=True)
    final.to_csv(OUT / "resultados_sentimento.csv", index=False)
    (OUT / "metricas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # matriz de confusão (teste, léxico final)
    t = final[final.particao == "teste"]
    cm = pd.crosstab(t.rotulo_ref, t.rotulo_pred).reindex(index=CLASSES, columns=CLASSES, fill_value=0)
    fig, ax = plt.subplots(figsize=(4.6, 4))
    ax.imshow(cm.values, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, cm.values[i, j], ha="center", va="center")
    ax.set_xticks(range(3), CLASSES); ax.set_yticks(range(3), CLASSES)
    ax.set_xlabel("previsto"); ax.set_ylabel("referência (nota)")
    ax.set_title("Matriz de confusão – partição de teste")
    fig.tight_layout(); fig.savefig(OUT / "matriz_confusao.png", dpi=140); plt.close(fig)

    # resumo agregado (formato que seria publicado no MQTT)
    resumo = {
        "total_comentarios": int(len(final)),
        "media_compound": round(float(final.compound.mean()), 4),
        "pct_positivo": round(float((final.rotulo_pred == "positivo").mean()), 4),
        "pct_neutro": round(float((final.rotulo_pred == "neutro").mean()), 4),
        "pct_negativo": round(float((final.rotulo_pred == "negativo").mean()), 4),
    }
    (OUT / "resumo_sentimento.json").write_text(json.dumps(resumo, indent=2), encoding="utf-8")
    # amostra para rotulagem manual pelo grupo
    amostra = final.sample(100, random_state=7)[["review_id", "texto_original"]].copy()
    amostra["rotulo_manual"] = ""
    amostra.to_csv(OUT / "amostra_para_rotular_a_mao.csv", index=False)
    return res
