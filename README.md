# Analisador Léxico de Sentimento – WineFlow

Entregável de **Análise de Algoritmos** (Sprint 3): analisador léxico para comentários e relatos sobre o
tema do projeto **WineFlow** (monitoramento de saúde e manutenção preditiva de esteiras transportadoras em
vinícolas), com extração de sentimento e análise de complexidade.

## 0. Contexto do projeto

Em vinícolas, a continuidade da linha de transporte é crítica, principalmente na safra: uma parada
inesperada de esteira gera gargalo e prejuízo. O WineFlow mede **vibração, temperatura e velocidade** das
esteiras (e o desgaste de componentes como mancais) via MQTT, grava os dados e mostra tudo no Grafana.

O que os sensores **não** capturam: o que operadores, equipe de manutenção e gestão *escrevem* sobre as
esteiras (relatos de turno, ordens de serviço, mensagens). Frases como "a esteira parou durante a
colheita" ou "mancal quente e fazendo barulho" aparecem em texto livre que ninguém lê em volume. Este
analisador transforma esses relatos em um número (sentimento) que entra no mesmo Grafana.

Personas do dashboard:

| Persona | Foco | Uso do sentimento |
|---|---|---|
| Gerente de Produção | visão operacional, andamento, risco de parada da linha | % de relatos negativos agora, como indicador de risco |
| Equipe de Manutenção | histórico, tendência, diagnóstico de componentes | série histórica do sentimento ao lado de vibração/temperatura |

## 1. Passo a passo para rodar

Requisitos: Python 3.10+.

```bash
# 1) entre na pasta e crie um ambiente virtual
cd analisador_lexico
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2) instale as dependências
pip install -r requirements.txt

# 3) rode tudo de uma vez (preparo -> avaliação -> benchmark -> demo)
python main.py tudo
```

Ou comando a comando:

| Comando | O que faz | Saída |
|---|---|---|
| `python main.py preparar` | Filtra comentários de logística no Olist e adapta o vocabulário p/ esteiras de vinícola | `data/comentarios_wineflow.csv`, `outputs/preparo.json` |
| `python main.py avaliar` | Roda o analisador e mede acurácia (treino × teste, léxico base × base+domínio) | `outputs/metricas.json`, `resultados_sentimento.csv`, `matriz_confusao.png`, `resumo_sentimento.json`, `amostra_para_rotular_a_mao.csv` |
| `python main.py benchmark` | 3 experimentos de complexidade | `outputs/benchmark_complexidade.png`, `benchmark.json` |
| `python main.py demo` | 11 frases sintéticas de esteira/manutenção | terminal |
| `python main.py demo "A esteira parou durante a colheita"` | Analisa uma frase sua | terminal |
| `python -m pytest -q tests` | Testes automatizados | terminal |
| `python main.py publicar --dry-run` | (opcional) mostra o JSON que iria para o MQTT | terminal |

Tempo total: cerca de 1 minuto num notebook comum.

## 2. Estrutura

```
main.py                         CLI
src/lexer.py                    scanner léxico escrito à mão (O(n))
src/lexicon.py                  4 estruturas p/ o léxico: lista, ordenada+busca binária, hash, trie
src/sentiment.py                pontuação: negação, intensificadores, "mas", CAIXA ALTA, expressões
src/adapt.py                    filtro de logística + mapeamento de termos p/ esteiras de vinícola
src/evaluate.py / benchmark.py  métricas e experimentos de complexidade
src/mqtt_publish.py             (opcional) publica o resumo no broker MQTT
lexicons/                       léxico base (LeIA, MIT) + léxico de domínio WineFlow + expressões + mapeamento
data/olist_reviews_comentarios.csv   base Olist (40.977 comentários reais, e-commerce)
data/exemplos_wineflow.tsv           frases SINTÉTICAS de esteira/manutenção
```

## 3. Dados e adaptação

- **Base**: *Brazilian E-Commerce Public Dataset by Olist* (Kaggle), reviews reais de clientes
  sobre pedidos 2016–2018. Dos 40.977 comentários com texto, ficam **21.282** após limpeza,
  remoção de duplicados e filtro por termos de entrega/transporte.
- **Por que essa base serve como proxy**: não existe (ainda) um corpus público de relatos de operação de
  esteiras de vinícola. Os comentários do Olist que falam de atraso, avaria e falta de acompanhamento têm a
  mesma estrutura de linguagem de um relato de falha ("chegou travado", "atrasou a linha de produção",
  "sem monitoramento"), então servem para exercitar e medir o algoritmo.
- **Adaptação ao domínio** (reproduzível, em `lexicons/`):
  1. `mapeamento_dominio.tsv`: produto→equipamento, pedido→ordem de serviço, encomenda→peça de reposição,
     quebrado→travado, danificado→desgastado, amassado→desalinhado, estragado→inoperante,
     rastreio→monitoramento por sensores, atraso→atraso na linha de produção etc.
     (17.396 substituições em 13.786 comentários).
  2. `lexico_dominio_wineflow.tsv` + `expressoes_dominio.tsv`: termos de esteira e manutenção
     (travou, superaqueceu, desgastado, desalinhado, "vibração alta", "mancal quente",
     "parada não programada", "risco de parada", "dentro do limite", "manutenção preventiva"…).
- **Rótulo de referência**: vem da **nota da avaliação** (1–2 = negativo, 3 = neutro, 4–5 = positivo).
  É uma aproximação, não anotação humana do texto.
- **Honestidade metodológica**: a base **não é** de esteiras; é uma base de e-commerce adaptada. As
  11 frases de `exemplos_wineflow.tsv` são sintéticas e servem só para demonstrar o léxico de domínio,
  não para medir acurácia. Os termos específicos de esteira/manutenção foram escritos a partir do
  conhecimento do domínio e **ainda não foram validados em relatos reais** de operadores.
- **Léxico base**: LeIA (adaptação do VADER para português, licença MIT, em `lexicons/LICENSE_LeIA.txt`).

## 4. Como o algoritmo funciona

1. **Scanner** (`lexer.py`): lê o texto uma vez, caractere a caractere, e emite tokens
   (`PALAVRA`, `NUMERO`, `EXCLAMACAO`, `INTERROGACAO`, `PONTUACAO`, `SIMBOLO`). Normaliza
   (minúsculas, sem acento, `muuuito`→`muito`).
2. **Pontuação** (`sentiment.py`), uma passada sobre as palavras:
   - consulta expressões de 3 e 2 palavras (`vibração alta`) e depois a palavra isolada;
   - **intensificadores** nas 3 palavras anteriores (`muito bom` > `bom`);
   - **negação** nas 3 palavras anteriores (`não foi bom` inverte e atenua);
   - **"mas/porém"**: antes pesa 0,5×, depois 1,5×;
   - CAIXA ALTA e `!` reforçam;
   - `compound = s / √(s² + 15)` ∈ [−1, 1]; ≥ 0,05 positivo, ≤ −0,05 negativo.

## 5. Análise de complexidade

Notação: n = tamanho do texto, k = tokens, N = comentários, m = tamanho do léxico, L = tamanho da palavra.

| Etapa | Tempo | Espaço | Justificativa |
|---|---|---|---|
| Normalização Unicode + acentos | O(n) | O(n) | uma passada |
| Scanner | **O(n)** | O(k) | cada caractere é visitado um número constante de vezes |
| Consulta no léxico (hash) | O(L) ≈ O(1) | O(m·L) construção única | tabela hash |
| Janelas de negação/intensificador | O(1) por palavra | O(1) | janela fixa de 3 |
| Expressões | O(1) por palavra | O(1) | só 2 consultas extras (3-grama e 2-grama) |
| Pontuação de 1 comentário | **O(k)** | O(k) | uma passada |
| **N comentários** | **O(N · k̄)** = O(tokens totais) | O(k̄) por vez | linear no tamanho da entrada |

Comparação de estruturas para o léxico (custo de **uma consulta**):

| Estrutura | Consulta | Construção |
|---|---|---|
| Lista não ordenada | O(m) | O(m) |
| Lista ordenada + busca binária | O(log m · L) | O(m log m) |
| Hash | O(L) esperado | O(m·L) |
| Trie | O(L) | O(m·L) |

### Resultados medidos (`python main.py benchmark`)

Inclinação da reta em escala log-log (1,0 = linear; 0,0 = constante):

| Experimento | Inclinação medida | Esperado |
|---|---|---|
| Tokenização (scanner) vs. tamanho do texto | 1,05 | 1 (linear) |
| Tokenização (regex) vs. tamanho do texto | 1,02 | 1 (linear) |
| Consulta: lista | 0,99 | 1 (O(m)) |
| Consulta: busca binária | 0,16 | ≈ 0 (O(log m)) |
| Consulta: hash | 0,02 | 0 |
| Consulta: trie | 0,12 | ≈ 0 |
| Pipeline completo vs. N | 1,04 | 1 |

Com léxico de 100 mil palavras, uma consulta custa ≈ **1.040 µs** na lista contra ≈ **0,05 µs** no hash
(~20.000× mais rápido). O pipeline completo processa os 21.282 comentários (≈ 376 mil tokens) em
cerca de 1 s (~2,6 a 2,8 µs/token, praticamente constante).

Os tempos variam um pouco de máquina para máquina; as inclinações são o que importa.

Observações para discutir:
- O scanner manual e a regex são ambos O(n), mas a regex roda em C e é ~8× mais rápida em tempo
  absoluto. Mesma classe de complexidade ≠ mesmo tempo real (constantes escondidas).
- A trie não ganha do hash no Python porque o `dict` é implementado em C; em linguagem compilada a
  conversa seria outra. A trie permitiria busca por prefixo, que o hash não permite.
- A janela de negação é O(1) por ser constante (3). Se fosse proporcional ao texto, o pior caso seria O(k²).
- No contexto do WineFlow, a linearidade importa: relatos de turno chegam em volume na safra, e o custo
  cresce na mesma proporção do texto, sem surpresas.

## 6. Resultados de qualidade

| Configuração | Acurácia 3 classes | Acurácia binária* | F1 macro |
|---|---|---|---|
| Léxico base (LeIA) – teste | 0,683 | 0,795 | 0,541 |
| **Base + domínio WineFlow – teste** | **0,800** | **0,879** | **0,606** |

\* binária = só comentários com nota positiva/negativa, decidindo pelo sinal do `compound`.

- Os termos genéricos herdados foram escolhidos olhando **só a partição de treino**; a partição de teste
  (metade dos comentários, divisão determinística pelo `review_id`) não foi usada para ajuste. Os termos
  de esteira/manutenção vieram do conhecimento do domínio, sem consultar o teste.
- **Limitações**: a classe *neutra* é fraca (F1 de 0,15 no teste; nota 3 mistura elogio e reclamação);
  ironia e mistura "equipamento bom, entrega ruim" confundem o léxico; a nota da avaliação é rótulo ruidoso
  (há notas altas com texto reclamando). Como a base é de e-commerce, **esta acurácia não prova o
  desempenho em relatos reais de esteira**. `outputs/amostra_para_rotular_a_mao.csv` traz 100 comentários
  para a equipe rotular manualmente; o ideal é trocar por 100 relatos reais de operação e manutenção.

### Integração opcional (MQTT → Telegraf → InfluxDB → Grafana)

O analisador publica **só agregados** (contagens e percentuais); nenhum texto de operador sai dele.

1. Publicar o resumo (do seu computador, de um container Docker ou de um cron no servidor do pipeline):
   ```bash
   python main.py publicar --host <IP_DO_BROKER> --porta 1883 --topico wineflow/sentimento
   ```
   Se o broker exigir autenticação, use `--usuario` e `--senha`. (O script não implementa TLS.)
2. No Telegraf, **adicionar** um bloco novo, sem mexer nos blocos dos tópicos de sensores:
   ```toml
   [[inputs.mqtt_consumer]]
     servers = ["tcp://<IP_DO_BROKER>:1883"]
     topics  = ["wineflow/sentimento"]
     data_format = "json_v2"
     [[inputs.mqtt_consumer.json_v2]]
       measurement_name = "sentimento_relatos"
       [[inputs.mqtt_consumer.json_v2.field]]
         path = "media_compound"
         type = "float"
       [[inputs.mqtt_consumer.json_v2.field]]
         path = "pct_negativo"
         type = "float"
       [[inputs.mqtt_consumer.json_v2.field]]
         path = "pct_positivo"
         type = "float"
       [[inputs.mqtt_consumer.json_v2.field]]
         path = "total_comentarios"
         type = "int"
   ```
   Se o seu pipeline usa um consumidor Python em vez do Telegraf, assine o mesmo tópico e grave os mesmos
   quatro campos na measurement `sentimento_relatos`; o resto não muda.
3. No Grafana, crie painéis com a measurement `sentimento_relatos`. Exemplos em Flux (troque `wineflow`
   pelo nome do seu bucket):

   **Gerente de Produção**: painel *Stat* com o percentual atual de relatos negativos (risco de parada).
   Defina você mesmo os limites de cor (ex.: verde / amarelo / vermelho) a partir do histórico da vinícola.
   ```flux
   from(bucket: "wineflow")
     |> range(start: -24h)
     |> filter(fn: (r) => r._measurement == "sentimento_relatos" and r._field == "pct_negativo")
     |> last()
   ```

   **Equipe de Manutenção**: série histórica do sentimento médio, para colocar no mesmo painel das
   séries de vibração e temperatura e procurar correlação antes de uma falha.
   ```flux
   from(bucket: "wineflow")
     |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
     |> filter(fn: (r) => r._measurement == "sentimento_relatos" and r._field == "media_compound")
     |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
   ```

> O `mqtt_consumer` do Telegraf grava com o horário de recebimento. Teste o passo 2 no seu ambiente;
> o `publicar` foi validado apenas em `--dry-run`, sem um broker real.
