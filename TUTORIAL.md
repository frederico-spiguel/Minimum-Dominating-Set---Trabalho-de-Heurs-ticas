# Tutorial — como rodar o projeto na sua máquina

Trabalho de Heurísticas Inteligentes — Minimum Dominating Set (MDS).
Este tutorial leva do zero até reproduzir todas as tabelas e figuras do relatório.

Os comandos estão escritos para **Windows (PowerShell)**. Quando o comando for diferente no Linux ou no macOS, isso está
indicado logo abaixo.

**Resumo do caminho completo:** instalar Python → instalar 3 pacotes → baixar as
instâncias (214 MB) → rodar dois scripts → gerar as figuras. Cerca de 15 minutos
de execução, quase tudo sem supervisão.

---

## Índice

1. [Pré-requisitos](#1-pré-requisitos)
2. [Obter o código](#2-obter-o-código)
3. [Instalar o Python](#3-instalar-o-python)
4. [Criar o ambiente virtual (recomendado)](#4-criar-o-ambiente-virtual-recomendado)
5. [Instalar as dependências](#5-instalar-as-dependências)
6. [Baixar as instâncias](#6-baixar-as-instâncias)
7. [Rodar as heurísticas construtivas](#7-rodar-as-heurísticas-construtivas)
8. [Rodar a busca local](#8-rodar-a-busca-local)
9. [Gerar as tabelas e figuras](#9-gerar-as-tabelas-e-figuras)
10. [Opcional: recalcular os valores de referência](#10-opcional-recalcular-os-valores-de-referência)
11. [Teste rápido de 2 minutos](#11-teste-rápido-de-2-minutos)
12. [O que cada arquivo faz](#12-o-que-cada-arquivo-faz)
13. [Como ler os resultados](#13-como-ler-os-resultados)
14. [Problemas comuns](#14-problemas-comuns)

---

## 1. Pré-requisitos

| Item | Necessário |
|---|---|
| Python | versão 3.9 ou superior (testado na 3.13) |
| Espaço em disco | cerca de 500 MB (as instâncias ocupam 214 MB) |
| Internet | só para baixar as instâncias e instalar os pacotes |

Não é preciso GPU, nem compilador, nem permissão de administrador (desde que o
Python esteja instalado).

---

## 2. Obter o código

```powershell
git clone https://github.com/frederico-spiguel/Minimum-Dominating-Set---Trabalho-de-Heurs-ticas.git
cd Minimum-Dominating-Set---Trabalho-de-Heurs-ticas
```

A partir daqui, **todos os comandos devem ser executados de dentro da pasta do
projeto** — aquela que contém o arquivo `run_experiments.py`.

Confirme que está no lugar certo:

```powershell
dir
```

Você deve ver `run_experiments.py`, `run_localsearch.py`, `summarize.py` e as
pastas `mds`, `results`, `figs`, `ref` e `doc`.

> No Linux/macOS: `ls` no lugar de `dir`.

---

## 3. Instalar o Python

Se você já tem Python, confira a versão:

```powershell
python --version
```

Se aparecer `Python 3.9` ou maior, pode pular para a seção 4.

Se o comando não for reconhecido, baixe em <https://www.python.org/downloads/> e,
durante a instalação, **marque a caixa “Add python.exe to PATH”** na primeira
tela. Sem isso o Windows não encontra o comando. Depois de instalar, feche e
abra o PowerShell de novo e repita o teste.

> No Linux/macOS o comando costuma ser `python3` em vez de `python`. Se for o seu
> caso, use `python3` em todos os comandos deste tutorial.

---

## 4. Criar o ambiente virtual (recomendado)

O ambiente virtual isola os pacotes deste projeto dos que você já tem instalados.
É opcional, mas evita conflitos.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

O prompt passa a mostrar `(.venv)` no início da linha. Para sair depois, digite
`deactivate`.

> No Linux/macOS: `python3 -m venv .venv` e depois `source .venv/bin/activate`.

Se o PowerShell recusar o script de ativação com uma mensagem sobre
“execution policy”, veja a seção [14. Problemas comuns](#14-problemas-comuns).

---

## 5. Instalar as dependências

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

São três pacotes: `matplotlib`, `numpy` e `networkx`. A instalação leva cerca de
um minuto.

Vale saber: **as heurísticas e a busca local não usam nenhum pacote externo** —
só a biblioteca padrão do Python. Esses três pacotes servem apenas para desenhar
as figuras e montar as tabelas do relatório. Se você só quer rodar os algoritmos
e olhar os CSVs, pode pular esta etapa.

---

## 6. Baixar as instâncias

As 100 instâncias do PACE 2025 não vão no repositório porque somam 214 MB. Baixe com:

```powershell
python download_instances.py
```

O script baixa os arquivos em paralelo para `instances/pace_exact/`, mostra o
progresso e pode ser interrompido com `Ctrl+C` — ao rodar de novo, ele continua
de onde parou, pulando o que já está íntegro. Costuma levar de 2 a 5 minutos,
dependendo da conexão.

Para conferir se está tudo lá:

```powershell
python download_instances.py --check
```

A resposta esperada é `As 100 instâncias estão baixadas e íntegras.`

Para baixar só um pedaço (útil para testar):

```powershell
python download_instances.py 1 10
```

---

## 7. Rodar as heurísticas construtivas

Este é o experimento da Seção 6.3 do relatório: HC1, HC2 e HC3, cada uma seguida
da eliminação de redundância (ER), nas 100 instâncias.

```powershell
python run_experiments.py
```

- **Tempo:** cerca de 7 minutos (na máquina onde o relatório foi gerado, de 2
  núcleos). Boa parte disso é só a leitura dos 214 MB de instâncias.
- **O que aparece na tela:** uma linha por instância, com os tamanhos das
  soluções antes e depois da ER.
- **O que é gravado:** `results/resultados.csv`.

Para rodar apenas algumas instâncias, passe os nomes:

```powershell
python run_experiments.py exact_017 exact_018
```

Cada solução é verificada por uma rotina independente antes de ser gravada; se
alguma estivesse errada, o script pararia com erro.

---

## 8. Rodar a busca local

Este é o experimento da Seção 6.4: a busca local partindo de cada uma das três
soluções construtivas, ou seja, 300 execuções.

```powershell
python run_localsearch.py
```

- **Tempo:** cerca de 4 minutos.
- **O que aparece na tela:** uma linha por instância, no formato
  `HC1: 510→459 (7.24%, 0.01s)` — tamanho antes, tamanho depois, gap e tempo.
- **O que é gravado:** `results/resultados_bl.csv`.

Também aceita nomes de instâncias como argumento, igual ao script anterior.

> Este script precisa que `run_experiments.py` tenha rodado antes? Não. Ele
> recalcula a solução construtiva internamente. Mas o `summarize.py` da próxima
> etapa precisa dos **dois** CSVs.

---

## 9. Gerar as tabelas e figuras

```powershell
python summarize.py
```

- **Tempo:** poucos segundos.
- **O que aparece na tela:** o resumo por heurística e por grupo de instâncias —
  os mesmos números das Tabelas 8 e 11 do relatório.
- **O que é gravado:** as figuras em `figs/` (`perfil_gap.png`,
  `tempo_vs_tamanho.png`, `perfil_bl.png`, `ganho_grupos.png`) e o arquivo
  `results/doc_data.json`, que alimenta as tabelas do relatório.

As duas figuras de exemplo (o grafo de 9 vértices das Seções 3 e 4) e as imagens
das equações são geradas por scripts separados, que só precisam ser rodados se
você alterar alguma delas:

```powershell
python make_example_fig.py
python make_ls_fig.py
python make_equations.py
```

---

## 10. Opcional: recalcular os valores de referência

Os valores da coluna **Best** já vêm prontos em `results/best_known.csv`, então
**esta etapa não é necessária** para reproduzir o relatório.

Para registro, foi assim que eles foram obtidos:

- **93 das 100 instâncias:** resolvidas na otimalidade pelo resolvedor exato da
  equipe Shadoks (PACE 2025), com limite de 300 s por instância. O script
  `ref/run_exact.sh` faz as chamadas, mas depende de executáveis Linux — não roda
  no Windows diretamente. Os executáveis estão em
  <https://github.com/gfonsecabr/shadoks-PACE2025>.
- **7 instâncias restantes:** limite superior obtido pelo CP-SAT (OR-Tools) em
  150 s, com `ref/cpsat_ub.py`, partindo da melhor solução heurística. Para rodar,
  é preciso `pip install ortools`. Essas instâncias aparecem com asterisco nas
  tabelas.

Depois de rodar qualquer um dos dois, `python collect_best.py` revalida todas as
soluções e regrava o `best_known.csv`.

---

## 11. Teste rápido de 2 minutos

Se você quer apenas confirmar que está tudo funcionando, sem baixar os 214 MB:

```powershell
python download_instances.py 17 19
python run_experiments.py exact_017 exact_018 exact_019
python run_localsearch.py exact_017 exact_018 exact_019
python summarize.py
```

Resultado esperado da primeira linha do segundo comando:

```
exact_017 1518 2172 428 HC1=712/510 HC2=486/479 HC3=483/476 ...
```

E do terceiro:

```
exact_017 1518 2172 428 HC1: 510→459 (7.24%, 0.01s) HC2: 479→457 (6.78%, 0.01s) HC3: 476→457 (6.78%, 0.01s)
```

Se esses números aparecerem iguais, a instalação está correta. Rodar o
`summarize.py` com um subconjunto funciona, mas os resumos vão refletir só as
instâncias presentes.

---

## 12. O que cada arquivo faz

```
mds/
  graph.py            lê o formato .gr do PACE 2025 e monta as listas de adjacência
  heuristics.py       HC1, HC2, HC3, eliminação de redundância e o verificador
  localsearch.py      busca local da Seção 4 (movimentos (1,0) e (2,1))
  exact.py            modelo de programação inteira no CP-SAT
  exact_highs.py      o mesmo modelo no HiGHS (testado, não usado no relatório)

download_instances.py baixa as 100 instâncias do repositório oficial do PACE
run_experiments.py    experimento das construtivas  -> results/resultados.csv
run_localsearch.py    experimento da busca local    -> results/resultados_bl.csv
collect_best.py       valida as soluções de referência -> results/best_known.csv
summarize.py          estatísticas, figuras e results/doc_data.json
make_example_fig.py   Figura 1 (grafo de exemplo da Seção 3)
make_ls_fig.py        Figura 2 (movimento (2,1) da Seção 4)
make_equations.py     as equações do relatório, como imagens

results/              CSVs com todos os resultados
figs/                 figuras usadas no relatório
ref/                  soluções e logs do resolvedor exato e do CP-SAT
instances/            as instâncias (criada pelo download_instances.py)
```

---

## 13. Como ler os resultados

**`results/resultados.csv`** — uma linha por instância:

| Coluna | Significado |
|---|---|
| `inst`, `n`, `m` | identificação da instância e seu tamanho |
| `best`, `best_status` | melhor valor conhecido; `opt` = ótimo provado, `ub` = limite superior |
| `HC1`, `HC2`, `HC3` | tamanho da solução de cada construtiva |
| `ER1`, `ER2`, `ER3` | tamanho depois da eliminação de redundância |
| `gap1`, `gap2`, `gap3` | 100 × (ER*i* − best) / best, em % |
| `t1`, `tER1`, … | tempos em segundos (mediana de 3 execuções) |

**`results/resultados_bl.csv`** — uma linha por instância:

| Coluna | Significado |
|---|---|
| `ini1`, `ini2`, `ini3` | solução inicial, ou seja, o valor de ER*i* |
| `BL1`, `BL2`, `BL3` | tamanho depois da busca local |
| `gapBL1`, … | gap em % da solução da busca local |
| `tcon*i*`, `tBL*i*` | tempo da construtiva e tempo da busca local |
| `passes*i*` | varreduras de *D* até o ótimo local |
| `swap*i*`, `plateau*i*` | movimentos (2,1) e movimentos de platô aceitos |
| `conv*i*` | 1 se parou em ótimo local, 0 se bateu o limite de tempo |

**Verificação útil:** todos os algoritmos são determinísticos. Se você rodar na
sua máquina, os **tamanhos das soluções e os gaps devem bater exatamente** com
os do relatório. Só os tempos mudam, porque dependem do hardware.

---

## 14. Problemas comuns

**“python não é reconhecido como um comando”**
O Python não está no PATH. Reinstale marcando “Add python.exe to PATH”, ou use o
lançador do Windows: `py -3` no lugar de `python`.

**“não é possível carregar o arquivo Activate.ps1 … execução de scripts foi desabilitada”**
É a política de execução do PowerShell. Libere só para a janela atual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

e repita a ativação do ambiente virtual. Isso não altera nada permanentemente.

**O download parou no meio ou deu erro de rede**
Rode `python download_instances.py` de novo: ele pula o que já está completo e
tenta apenas o que falta. Se alguma instância insistir em falhar, confira o
acesso a `raw.githubusercontent.com` (proxy ou firewall da rede costumam ser a
causa).

**`ModuleNotFoundError: No module named 'matplotlib'`**
As dependências não foram instaladas, ou o ambiente virtual não está ativo
(o prompt deve mostrar `(.venv)`). Repita a seção 5.

**`FileNotFoundError: instances/pace_exact/exact_001.gr`**
Falta baixar as instâncias (seção 6), ou você está rodando de outra pasta. Volte
para a pasta do projeto com `cd`.

**`KeyError` ao rodar `summarize.py`**
Esse script precisa dos dois CSVs de resultados. Rode `run_experiments.py` e
`run_localsearch.py` antes dele.

**O computador fica sem memória nas instâncias grandes**
As maiores têm 675 mil vértices e exigem cerca de 1,5 GB de RAM em Python. Se a
sua máquina for apertada, feche outros programas ou rode por partes, passando os
nomes das instâncias como argumento.

**Os tempos não batem com os do relatório**
É esperado. O relatório foi gerado em uma máquina virtual de 2 núcleos; qualquer
notebook atual costuma ser mais rápido. O que precisa bater são os tamanhos das
soluções.
