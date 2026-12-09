# MDS — Heurísticas, busca local e Iterated Greedy para o Minimum Dominating Set

Código do trabalho de Heurísticas Inteligentes: heurísticas construtivas, remoção de
redundância, busca local e a metaheurística *Iterated Greedy* (IG), com o estudo de
parâmetros e a comparação com a literatura (Seções 3 a 6 do relatório).

## Estrutura

```
mds/
  graph.py          leitura do formato .gr (PACE 2025) e listas de adjacência
  heuristics.py     HC1, HC2, HC3, remoção de redundância (ER) e verificador
  localsearch.py    busca local (1,0)/(2,1) com função guia lexicográfica (Seção 4)
  metaheuristic.py  Iterated Greedy (Seção 5)
  instances.py      grupos estruturais G1–G5 e conjunto de treino do ajuste
  runner.py         execução paralela e retomável do IG
  exact.py          modelo PLI no CP-SAT (usado só para limites superiores)
  exact_highs.py    mesmo modelo no HiGHS (testado, não usado no relatório)
run_experiments.py  roda HC1–HC3 + ER em todas as instâncias -> results/resultados.csv
run_localsearch.py  roda a busca local a partir das 3 construtivas -> results/resultados_bl.csv
run_tuning.py       estudo de parâmetros do IG (etapas A, B e C) -> results/tuning.csv
run_metaheuristic.py experimento final do IG (100 instâncias × 10 sementes, B = 25) -> results/resultados_ig.csv
run_literature.py   IG nas instâncias de Casado et al. (2023) -> results/resultados_ig_casado.csv
run_extras.py       experimentos complementares (Seções 6.3, 6.4.2, 6.4.3 e 6.5) -> results/extras_*.csv
verify_small_graphs.py testa HC/ER/BL/IG contra o ótimo por enumeração em grafos pequenos
collect_best.py     valida as soluções de referência -> results/best_known.csv
summarize.py        estatísticas, figuras (figs/) e results/doc_data.json
summarize_mh.py     parte do IG: testes de Friedman/Wilcoxon-Holm, convergência, literatura
download_instances.py            baixa as 100 instâncias do PACE 2025
download_literature_instances.py baixa e converte as 124 instâncias de Casado et al. (2023)
make_example_fig.py figura do exemplo da Seção 3
make_ls_fig.py      figura do exemplo de movimento da Seção 4
make_equations.py   equações do relatório em PNG
ref/                referência exata (Shadoks, PACE 2025), CP-SAT e resultados publicados
                    por Casado et al. (2023) (planilha dos autores + extract_casado_table.py)
instances/          (não incluído no repositório) instâncias do PACE e de Casado et al.
TUTORIAL.md         passo a passo completo para rodar na própria máquina
```

## Como reproduzir

> **Primeira vez rodando?** O arquivo [TUTORIAL.md](TUTORIAL.md) tem o passo a passo
> detalhado (instalação, download das instâncias, execução e solução de problemas),
> com os comandos para Windows, Linux e macOS. O resumo abaixo é para quem já
> tem Python e só quer os comandos.

```bash
# 0) dependências (os algoritmos usam só a biblioteca padrão)
pip install -r requirements.txt

# 1) instâncias
python download_instances.py                 # PACE 2025: 100 arquivos, ~214 MB
python download_literature_instances.py      # Casado et al.: 124 instâncias, ~0,7 GB convertidas

# 2) construtivas e busca local (alguns minutos)
python run_experiments.py
python run_localsearch.py

# 3) Iterated Greedy (horas; usa vários processos, e uma execução interrompida é retomada)
python verify_small_graphs.py                # teste de correção (~1 min)
python run_tuning.py A --workers 8           # estudo de parâmetros, etapa A
python run_tuning.py B --workers 8           #   etapa B (usa o vencedor de A)
python run_tuning.py C --workers 8           #   etapa C (usa o vencedor de B)
python run_metaheuristic.py --workers 8      # experimento final (vencedora da última etapa)
python run_literature.py --workers 8         # instâncias de Casado et al. (2023)
python run_extras.py casado|noh|fullbl|alpha1|miniter|bigb|rsa1|densediag|retime   # experimentos complementares

# 4) valores de referência (já incluídos em results/best_known.csv)
#    ref/run_exact.sh usa os executáveis de https://github.com/gfonsecabr/shadoks-PACE2025
#    ref/cpsat_ub.py  gera limites superiores com CP-SAT para as instâncias não resolvidas
#    ref/lp_lb.py     limite inferior pela relaxação linear (HiGHS) -> results/lp_bounds.csv
python collect_best.py

# 5) tabelas e figuras
python summarize.py
```

## Convenções

- Vértices são numerados de 0 a n−1 internamente (o arquivo .gr usa 1..n).
- As construtivas e a busca local são determinísticas (empates: maior grau, depois menor índice).
- O IG é aleatório, mas cada semente reproduz exatamente a mesma execução: o critério de
  parada é um orçamento de vértices destruídos (B·|D0|), e não um limite de tempo.
- gap = 100 × (|D| − Best) / Best.
- Tempos não incluem a leitura do arquivo. Construtivas: mediana de 3 execuções
  (1 execução se n ≥ 200 mil). As construtivas e a busca local rodaram em outra máquina
  que o IG (ver Seção 6.1 do relatório e results/ambiente_ig.json).
