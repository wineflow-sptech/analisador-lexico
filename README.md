# Analisador Léxico de Sentimento – WineFlow

Entregável de **Análise de Algoritmos** (Sprint 3): analisador léxico que classifica o sentimento de relatos
sobre as esteiras transportadoras de uma vinícola (tema do projeto **WineFlow**), com análise de complexidade.

## 0. Contexto do projeto

Em vinícolas, a continuidade da linha de transporte é crítica, principalmente na safra: uma parada
inesperada de esteira gera gargalo e prejuízo. O WineFlow mede **vibração, temperatura e velocidade** das
esteiras (e o desgaste de componentes como mancais) via MQTT, grava os dados e mostra tudo no Grafana.

O que os sensores **não** capturam: o que operadores, equipe de manutenção e gestão *escrevem* sobre as
esteiras (relatos de turno, ordens de serviço, mensagens). Frases como "a esteira parou durante a
colheita" ou "mancal quente e fazendo barulho" aparecem em texto livre que ninguém lê em volume. Este
analisador transforma esses relatos em um número (sentimento) que pode ser cruzado com os dados dos sensores.

Personas do dashboard e uso previsto do sentimento:

| Persona | Foco | Uso do sentimento |
|---|---|---|
| Gerente de Produção | visão operacional, andamento, risco de parada da linha | % de relatos negativos agora, como indicador de risco |
| Equipe de Manutenção | histórico, tendência, diagnóstico de componentes | série histórica do sentimento ao lado de vibração/temperatura |

## 1. Passo a passo para rodar

Requisitos: Python 3.10+.

```bash
# 1) entre na pasta e crie um ambiente virtual
cd analisador-lexico
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2) instale as dependências
pip install -r requirements.txt

# 3) rode tudo de uma vez (relatos -> benchmark -> demo)
python main.py tudo
```

Ou comando a comando:

| Comando | O que faz | Saída |
|---|---|---|
| `python main.py relatos` | Mede a acurácia no corpus de relatos do WineFlow (partes dev e teste) e lista os erros da parte dev | `outputs/metricas.json`, `resultados.csv`, `matriz_confusao.png` |
| `python main.py benchmark` | 3 experimentos de complexidade | `outputs/benchmark_complexidade.png`, `benchmark.json` |
| `python main.py demo` | Sorteia 6 relatos da parte dev e mostra quais palavras pesaram | terminal |
| `python main.py demo "A esteira parou durante a colheita"` | Analisa uma frase sua | terminal |
| `python -m pytest -q tests` | Testes automatizados | terminal |

Tempo total: cerca de 10 segundos num notebook comum.

## 2. Estrutura

```
main.py                         CLI
src/lexer.py                    scanner léxico escrito à mão (O(n))
src/lexicon.py                  4 estruturas p/ o léxico: lista, ordenada+busca binária, hash, trie
src/sentiment.py                pontuação: negação, intensificadores, "mas", CAIXA ALTA, expressões
src/pipeline.py                 caminhos do projeto e montagem do analisador
src/relatos.py                  carrega o corpus, mede acurácia, gera a matriz de confusão
src/benchmark.py                experimentos de complexidade
lexicons/                       léxico base (LeIA, MIT) + léxico de domínio WineFlow + expressões
data/relatos_wineflow.tsv       corpus próprio: 131 relatos rotulados (positivo/negativo/neutro, dev/teste)
```

## 3. O corpus de relatos

`data/relatos_wineflow.tsv` reúne relatos curtos de operadores, manutenção e gestão sobre as esteiras. Cada
linha tem o **rótulo humano** e a **parte**: `rótulo<TAB>parte<TAB>relato` (o TAB é obrigatório).

| | positivo | negativo | neutro | total |
|---|---|---|---|---|
| dev | 24 | 26 | 21 | 71 |
| teste | 20 | 20 | 20 | 60 |
| **total** | 44 | 46 | 41 | **131** |

- `dev`: pode ser usada para melhorar o léxico (olhe os erros daqui).
- `teste`: **não** se olha para ajustar nada. Serve só para a medição final.
- As 11 últimas linhas (todas `dev`) são as antigas frases de demonstração. Elas ajudaram a escrever o léxico,
  por isso não entram no teste.

**Critério de rótulo:** julga o **estado da esteira ou da operação** descrito, e não o tom de quem escreveu.
*positivo* = esteira bem, problema resolvido, elogio à operação ou à manutenção. *negativo* = falha, parada,
risco, atraso, reclamação, sensor ou monitoramento fora do ar. *neutro* = registro factual sem juízo
(inspeção feita, agenda, leitura de rotina, troca programada).

**Honestidade metodológica.** Esta é a **primeira leva do corpus, escrita como rascunho com apoio de IA**, e
o léxico de domínio também foi escrito sem relatos reais de operadores. Antes de citar os números, o grupo
precisa revisar os rótulos, reescrever o que não soar como relato real e, de preferência, acrescentar relatos
de verdade da vinícola. Com 60 relatos no teste, a margem de erro é grande (cada relato vale cerca de
1,7 ponto percentual).

**Léxico.** Base: LeIA (adaptação do VADER para português, licença MIT, em `lexicons/LICENSE_LeIA.txt`), mais
`lexico_dominio_wineflow.tsv` e `expressoes_dominio.tsv` com termos de esteira e manutenção (travou,
superaqueceu, desgastado, desalinhado, "vibração alta", "mancal quente", "parada não programada",
"risco de parada", "dentro do limite", "manutenção preventiva"…). Para acrescentar uma palavra, adicione uma
linha `palavra<TAB>nota` (de −4 a +4, **sem acento e em minúsculas**) em `lexico_dominio_wineflow.tsv`.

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

Notação: n = tamanho do texto, k = tokens, N = relatos, m = tamanho do léxico, L = tamanho da palavra.

| Etapa | Tempo | Espaço | Justificativa |
|---|---|---|---|
| Normalização Unicode + acentos | O(n) | O(n) | uma passada |
| Scanner | **O(n)** | O(k) | cada caractere é visitado um número constante de vezes |
| Consulta no léxico (hash) | O(L) ≈ O(1) | O(m·L) construção única | tabela hash |
| Janelas de negação/intensificador | O(1) por palavra | O(1) | janela fixa de 3 |
| Expressões | O(1) por palavra | O(1) | só 2 consultas extras (3-grama e 2-grama) |
| Pontuação de 1 relato | **O(k)** | O(k) | uma passada |
| **N relatos** | **O(N · k̄)** = O(tokens totais) | O(k̄) por vez | linear no tamanho da entrada |

Comparação de estruturas para o léxico (custo de **uma consulta**):

| Estrutura | Consulta | Construção |
|---|---|---|
| Lista não ordenada | O(m) | O(m) |
| Lista ordenada + busca binária | O(log m · L) | O(m log m) |
| Hash | O(L) esperado | O(m·L) |
| Trie | O(L) | O(m·L) |

### Resultados medidos (`python main.py benchmark`)

O benchmark mede **tempo, não qualidade**. Como o corpus tem só 131 relatos, o volume de texto vem de
**repetir o corpus** até 20.000 relatos. O que importa é o tamanho da entrada, e o analisador não guarda
resultados anteriores, então a repetição não favorece o tempo medido.

Inclinação da reta em escala log-log (1,0 = linear; 0,0 = constante):

| Experimento | Inclinação medida | Esperado |
|---|---|---|
| Tokenização (scanner) vs. tamanho do texto | 1,05 | 1 (linear) |
| Tokenização (regex) vs. tamanho do texto | 1,00 | 1 (linear) |
| Consulta: lista | 0,98 | 1 (O(m)) |
| Consulta: busca binária | 0,16 | ≈ 0 (O(log m)) |
| Consulta: hash | 0,02 | 0 |
| Consulta: trie | 0,11 | ≈ 0 |
| Pipeline completo vs. N | 1,00 | 1 |

Com léxico de 100 mil palavras, uma consulta custa ≈ **1.050 µs** na lista contra ≈ **0,05 µs** no hash
(~22.000× mais rápido). O pipeline completo processa 20.000 relatos (≈ 289 mil tokens) em cerca de 0,7 s
(~2,5 µs/token, praticamente constante). Os tempos variam um pouco de máquina para máquina; as inclinações
é que importam.

Observações para discutir:
- O scanner manual e a regex são ambos O(n), mas a regex roda em C e é ~8× mais rápida em tempo
  absoluto. Mesma classe de complexidade ≠ mesmo tempo real (constantes escondidas).
- A trie não ganha do hash no Python porque o `dict` é implementado em C; em linguagem compilada a
  conversa seria outra. A trie permitiria busca por prefixo, que o hash não permite.
- A janela de negação é O(1) por ser constante (3). Se fosse proporcional ao texto, o pior caso seria O(k²).
- No contexto do WineFlow, a linearidade importa: relatos de turno chegam em volume na safra, e o custo
  cresce na mesma proporção do texto, sem surpresas.

## 6. Resultados de qualidade (`python main.py relatos`)

| Configuração | Parte | n | Acurácia 3 classes | Acurácia binária* | F1 macro |
|---|---|---|---|---|---|
| Léxico base (LeIA) | dev | 71 | 0,535 | 0,740 | 0,540 |
| Léxico base (LeIA) | teste | 60 | 0,567 | 0,700 | 0,569 |
| Base + domínio WineFlow | dev | 71 | 0,746 | 0,880 | 0,733 |
| **Base + domínio WineFlow** | **teste** | **60** | **0,733** | **0,900** | **0,720** |

\* binária = só relatos positivos/negativos, decidindo pelo sinal do `compound`.

O número que vale é o do **teste**. O dev é otimista, porque inclui as 11 frases que ajudaram a escrever o léxico.
No teste, com o léxico de domínio, o F1 por classe é 0,75 (negativo), 0,58 (neutro) e 0,83 (positivo).

Padrões de erro observados na parte dev, úteis para a discussão:
- **Gíria e vocabulário de chão de fábrica** ausentes do léxico (patinando, trepidação, "às cegas", "no limite").
- **Relatos neutros pontuados por palavras comuns.** Exemplo: "para" (preposição) vale −0,6 no léxico base,
  porque sem acento ele se confunde com o verbo *parar*. E "realizada" vale +1,8, o que empurra uma inspeção
  de rotina para positivo.
- **A negação atravessa a vírgula.** Em "sem nenhuma parada, ótimo ritmo", o "sem" ainda está na janela de
  3 palavras e inverte o "ótimo". É uma limitação do algoritmo (janela fixa, sem parar na pontuação).
- **A classe neutra é a mais fraca**, por natureza: ela é definida pela *ausência* de palavras de sentimento,
  e o léxico base pontua muita palavra comum.

Para melhorar: rode `python main.py relatos`, olhe os erros da parte dev, acrescente os termos que faltam em
`lexicons/` e rode de novo. Depois confira o efeito no teste, sem olhar os erros dele.

## 7. Próximos passos

- Revisar os rótulos do corpus e acrescentar relatos reais de operação e manutenção.
- Melhorar o léxico olhando só os erros da parte `dev` e medir o efeito na parte `teste`.
- Cruzar o sentimento com vibração e temperatura para ver se relatos negativos antecedem falhas.
- Levar o resultado para os painéis do Grafana (Gerente de Produção e Equipe de Manutenção). Essa
  integração não faz parte deste entregável.
