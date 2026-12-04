"""
Adaptação de domínio: comentários de e-commerce/transportadora -> vocabulário do
WineFlow (esteiras transportadoras de vinícola). Duas etapas, ambas documentadas e reproduzíveis:

  1. filtrar_logistica(): fica só com comentários que falam de entrega/transporte
     (atraso, avaria, falta de acompanhamento: o análogo de falha/parada/falta de monitoramento);
  2. adaptar(): substitui termos pelo equivalente de esteira/manutenção
     (tabela em lexicons/mapeamento_dominio.tsv).
"""
from __future__ import annotations

import re
from pathlib import Path

RE_LOGISTICA = re.compile(
    r"entreg|prazo|atras|chegou|chegada|transportadora|correio|rastre|embalag|avaria|"
    r"danific|quebrad|amassad|violad|extravi|frete|motoboy|entregador|despach|envio|"
    r"enviado|recebi|demor",
    re.I,
)


def limpar(txt: str) -> str:
    txt = str(txt).replace("\\r", " ").replace("\\n", " ").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", txt).strip()


def filtrar_logistica(txt: str) -> bool:
    return bool(RE_LOGISTICA.search(txt))


class Adaptador:
    def __init__(self, caminho_mapa: Path):
        pares = []
        for linha in caminho_mapa.read_text(encoding="utf-8").splitlines():
            if not linha.strip() or linha.startswith("#"):
                continue
            a, b = linha.split("\t")
            pares.append((a.strip().lower(), b.strip()))
        pares.sort(key=lambda p: -len(p[0]))  # expressões mais longas primeiro
        self.mapa = dict(pares)
        alt = "|".join(re.escape(a) for a, _ in pares)
        self.rx = re.compile(rf"(?<!\w)(?:{alt})(?!\w)", re.I)

    def adaptar(self, texto: str) -> tuple[str, int]:
        n = 0

        def troca(m):
            nonlocal n
            n += 1
            return self.mapa[m.group(0).lower()]

        return self.rx.sub(troca, texto), n
