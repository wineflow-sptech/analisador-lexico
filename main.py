#!/usr/bin/env python3
"""Analisador léxico de sentimento – WineFlow (esteiras de vinícola).   Uso:  python main.py <comando>"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src import benchmark, evaluate, pipeline  # noqa: E402


def cmd_preparar(_):
    df = pipeline.preparar()
    print(open(pipeline.OUT / "preparo.json", encoding="utf-8").read())
    print("gerado: data/comentarios_wineflow.csv (%d linhas)" % len(df))


def cmd_avaliar(_):
    import pandas as pd
    df = pd.read_csv(pipeline.DATA / "comentarios_wineflow.csv")
    res = evaluate.rodar(df)
    print(f"{'configuração / partição':<42}{'acc 3cl':>8}{'acc bin':>9}{'F1 macro':>10}")
    for k, m in res.items():
        print(f"{k:<42}{m['acuracia_3_classes']:>8}{m['acuracia_binaria']:>9}{m['f1_macro']:>10}")
    print("\nsalvo em outputs/: metricas.json, resultados_sentimento.csv, matriz_confusao.png, "
          "resumo_sentimento.json, amostra_para_rotular_a_mao.csv")


def cmd_benchmark(_):
    r = benchmark.rodar()
    print("inclinação log-log (1.0 = linear, 0.0 = constante):")
    print("  tokenização scanner :", round(r["exp1"]["inclinacao_loglog_scanner"], 2))
    print("  tokenização regex   :", round(r["exp1"]["inclinacao_loglog_regex"], 2))
    for n, v in r["exp2"]["inclinacao_loglog"].items():
        print(f"  consulta léxico {n:<9}:", round(v, 2))
    print("  pipeline vs N       :", round(r["exp3"]["inclinacao_loglog_vs_N"], 2))
    print("\ngráfico: outputs/benchmark_complexidade.png  |  dados: outputs/benchmark.json")


def _imprime(an, texto):
    r = an.analisar(texto)
    print(f"  {r.rotulo:<9} compound={r.compound:+.3f}  termos={r.termos}")


def cmd_demo(a):
    an = pipeline.montar_analisador(True)
    if a.texto:
        _imprime(an, a.texto)
        return
    ok = tot = 0
    for linha in (pipeline.DATA / "exemplos_wineflow.tsv").read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.startswith("#"):
            continue
        esperado, frase = linha.split("\t")
        r = an.analisar(frase)
        tot += 1; ok += r.rotulo == esperado
        print(f"[{'OK ' if r.rotulo == esperado else 'ERR'}] esperado={esperado:<8} previsto={r.rotulo:<8} ({r.compound:+.2f})  {frase}")
    print(f"\n{ok}/{tot} corretos nas frases sintéticas")


def cmd_tudo(a):
    cmd_preparar(a); print("\n" + "=" * 60); cmd_avaliar(a)
    print("\n" + "=" * 60); cmd_benchmark(a); print("\n" + "=" * 60); cmd_demo(argparse.Namespace(texto=None))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("preparar").set_defaults(f=cmd_preparar)
    s.add_parser("avaliar").set_defaults(f=cmd_avaliar)
    s.add_parser("benchmark").set_defaults(f=cmd_benchmark)
    d = s.add_parser("demo"); d.add_argument("texto", nargs="?"); d.set_defaults(f=cmd_demo)
    s.add_parser("tudo").set_defaults(f=cmd_tudo)
    a = p.parse_args(); a.f(a)
