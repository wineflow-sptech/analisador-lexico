#!/usr/bin/env python3
"""Analisador léxico de sentimento – WineFlow (esteiras de vinícola).   Uso:  python main.py <comando>"""
import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src import benchmark, pipeline, relatos  # noqa: E402


def cmd_relatos(_):
    res, erros_dev = relatos.rodar()
    print(f"{'configuração / parte':<42}{'n':>4}{'acc 3cl':>9}{'acc bin':>9}{'F1 macro':>10}")
    for k, m in res.items():
        print(f"{k:<42}{m['n']:>4}{m['acuracia_3_classes']:>9}{m['acuracia_binaria']:>9}{m['f1_macro']:>10}")
    print(f"\nErros na parte DEV ({len(erros_dev)}): use estes para melhorar o léxico. Os erros de TESTE ficam ocultos.")
    for r in erros_dev:
        print(f"  ref={r['rotulo_ref']:<8} pred={r['rotulo_pred']:<8} {r['compound']:+.2f}  {r['texto']}")
        print(f"      termos={r['termos']}")
    print("\nsalvo em outputs/: metricas.json, resultados.csv, matriz_confusao.png")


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
    # sem frase: sorteia 6 relatos da parte dev (semente fixa) e mostra as palavras que pesaram
    dev = [r for r in relatos.carregar() if r["parte"] == "dev"]
    for r in random.Random(7).sample(dev, 6):
        s = an.analisar(r["texto"])
        print(f"[{'OK ' if s.rotulo == r['rotulo_ref'] else 'ERR'}] esperado={r['rotulo_ref']:<8} previsto={s.rotulo:<8} ({s.compound:+.2f})  {r['texto']}")
        print(f"      termos={s.termos}")


def cmd_tudo(a):
    cmd_relatos(a)
    print("\n" + "=" * 60); cmd_benchmark(a)
    print("\n" + "=" * 60); cmd_demo(argparse.Namespace(texto=None))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("relatos").set_defaults(f=cmd_relatos)
    s.add_parser("benchmark").set_defaults(f=cmd_benchmark)
    d = s.add_parser("demo"); d.add_argument("texto", nargs="?"); d.set_defaults(f=cmd_demo)
    s.add_parser("tudo").set_defaults(f=cmd_tudo)
    a = p.parse_args(); a.f(a)
