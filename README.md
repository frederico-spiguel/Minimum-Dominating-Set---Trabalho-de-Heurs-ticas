# MDS — Heurísticas construtivas para o Minimum Dominating Set

Código da 1ª entrega do trabalho de Heurísticas Inteligentes (Seções 3 e 6.1–6.3 do relatório).

## Estrutura

```
mds/
  graph.py          leitura do formato .gr (PACE 2025) e listas de adjacência
  heuristics.py     HC1, HC2, HC3, remoção de redundância (ER) e verificador
  exact.py          modelo PLI no CP-SAT (usado só para limites superiores)
  exact_highs.py    mesmo modelo no HiGHS (testado, não usado no relatório)
run_experiments.py  roda HC1–HC3 + ER em todas as instâncias -> results/resultados.csv
collect_best.py     valida as soluções de referência -> results/best_known.csv
summarize.py        estatísticas, figuras (figs/) e results/doc_data.json
make_example_fig.py figura do exemplo da Seção 3
make_equations.py   equações do relatório em PNG
ref/                logs e soluções do resolvedor exato (Shadoks, PACE 2025) e do CP-SAT
instances/          (não incluído no zip) as 100 instâncias exact_*.gr
doc/                gerador do relatório .docx (Node.js + biblioteca docx)
```

## Como reproduzir

```bash
pip install networkx matplotlib numpy ortools      # ortools só para ref/cpsat_ub.py

# 1) instâncias (100 arquivos, ~214 MB)
mkdir -p instances/pace_exact
for i in $(seq -f "%03g" 1 100); do
  curl -sS -o instances/pace_exact/exact_$i.gr \
    https://raw.githubusercontent.com/MarioGrobler/PACE2025-instances/master/ds/exact/exact_$i.gr
done

# 2) experimento (alguns minutos em Python puro)
python run_experiments.py            # ou: python run_experiments.py exact_001 exact_017

# 3) valores de referência (já incluídos em results/best_known.csv)
#    ref/run_exact.sh usa os executáveis de https://github.com/gfonsecabr/shadoks-PACE2025
#    ref/cpsat_ub.py  gera limites superiores com CP-SAT para as instâncias não resolvidas
python collect_best.py

# 4) tabelas e figuras
python summarize.py

# 5) relatório
cd doc && npm install docx && node build.js
```

## Convenções

- Vértices são numerados de 0 a n−1 internamente (o arquivo .gr usa 1..n).
- Todas as heurísticas são determinísticas (empates: maior grau, depois menor índice).
- gap = 100 × (|D| − Best) / Best, calculado após a ER.
- Tempos não incluem a leitura do arquivo; mediana de 3 execuções (1 execução se n ≥ 200 mil).
