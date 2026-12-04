from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pandas as pd

from .adapt import Adaptador, filtrar_logistica, limpar
from .lexicon import (HashLexico, carregar_expressoes, carregar_intensificadores,
                      carregar_lexico, carregar_negadores)
from .sentiment import Analisador

RAIZ = Path(__file__).resolve().parent.parent
LEX = RAIZ / "lexicons"
DATA = RAIZ / "data"
OUT = RAIZ / "outputs"


def rotulo_de_nota(nota: int) -> str:
    return "negativo" if nota <= 2 else "neutro" if nota == 3 else "positivo"


def preparar() -> pd.DataFrame:
    """Olist (reviews com comentário) -> só logística -> adaptado p/ WineFlow."""
    df = pd.read_csv(DATA / "olist_reviews_comentarios.csv")
    df["texto_original"] = df["review_comment_message"].map(limpar)
    n0 = len(df)
    df = df[df["texto_original"].str.split().str.len() >= 3]
    df = df.drop_duplicates(subset="texto_original")
    n1 = len(df)
    df = df[df["texto_original"].map(filtrar_logistica)].copy()
    ad = Adaptador(LEX / "mapeamento_dominio.tsv")
    res = df["texto_original"].map(ad.adaptar)
    df["texto_adaptado"] = res.map(lambda r: r[0])
    df["n_substituicoes"] = res.map(lambda r: r[1])
    df["nota"] = df["review_score"].astype(int)
    df["rotulo_ref"] = df["nota"].map(rotulo_de_nota)
    # divisão determinística treino/teste (não depende de aleatoriedade)
    df["particao"] = df["review_id"].map(lambda h: "treino" if int(h[-1], 16) % 2 == 0 else "teste")
    df = df[["review_id", "nota", "rotulo_ref", "particao", "texto_original", "texto_adaptado", "n_substituicoes"]]
    OUT.mkdir(exist_ok=True)
    df.to_csv(DATA / "comentarios_wineflow.csv", index=False)
    resumo = {
        "comentarios_olist_com_texto": n0,
        "apos_limpeza_e_deduplicacao": n1,
        "apos_filtro_logistica": len(df),
        "total_substituicoes_dominio": int(df["n_substituicoes"].sum()),
        "comentarios_com_substituicao": int((df["n_substituicoes"] > 0).sum()),
    }
    (OUT / "preparo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    return df


def montar_analisador(usar_dominio: bool = True) -> Analisador:
    lex = HashLexico(carregar_lexico(LEX, usar_dominio))
    expr = carregar_expressoes(LEX) if usar_dominio else {}
    return Analisador(lex, carregar_negadores(LEX), carregar_intensificadores(LEX), expr)


def analisar_df(df: pd.DataFrame, an: Analisador, coluna: str = "texto_adaptado") -> pd.DataFrame:
    rs = [an.analisar(t) for t in df[coluna]]
    out = df.copy()
    out["compound"] = [r.compound for r in rs]
    out["rotulo_pred"] = [r.rotulo for r in rs]
    out["n_tokens"] = [r.n_tokens for r in rs]
    out["n_no_lexico"] = [r.n_no_lexico for r in rs]
    out["termos"] = [" ".join(f"{w}:{v}" for w, v in r.termos) for r in rs]
    return out
