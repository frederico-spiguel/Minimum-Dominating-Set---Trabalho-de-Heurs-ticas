# MDS — Heurísticas e busca local para o Minimum Dominating Set

Código do trabalho de Heurísticas Inteligentes: heurísticas construtivas, remoção de
redundância e busca local (Seções 3, 4 e 6.1–6.4 do relatório).

## Estrutura

```
mds/
  graph.py          leitura do formato .gr (PACE 2025) e listas de adjacência
  heuristics.py     HC1, HC2, HC3, remoção de redundância (ER) e verificador
  localsearch.py    busca local (1,0)/(2,1) com função guia lexicográfica (Seção 4)
  exact.py          modelo PLI no CP-SAT (usado só para limites superiores)
  exact_highs.py    mesmo modelo no HiGHS (testado, não usado no relatório)
run_experiments.py  roda HC1–HC3 + ER em todas as instâncias -> results/resultados.csv
run_localsearch.py  roda a busca local a partir das 3 construtivas -> results/resultados_bl.csv
collect_best.py     valida as soluções de referência -> results/best_known.csv
summarize.py        estatísticas, figuras (figs/) e results/doc_data.json
download_instances.py baixa as 100 instâncias do PACE 2025
make_example_fig.py figura do exemplo da Seção 3
make_ls_fig.py      figura do exemplo de movimento da Seção 4
make_equations.py   equações do relatório em PNG
ref/                logs e soluções do resolvedor exato (Shadoks, PACE 2025) e do CP-SAT
instances/          (não incluído no repositório) as 100 instâncias exact_*.gr
TUTORIAL.md         passo a passo completo para rodar na própria máquina
```

## Como reproduzir

> **Primeira vez rodando?** O arquivo [TUTORIAL.md](TUTORIAL.md) tem o passo a passo
> detalhado (instalação, download das instâncias, execução e solução de problemas),
> com os comandos para Windows, Linux e macOS. O resumo abaixo é para quem já
> tem Python e só quer os comandos.

```bash
# 0) dependências (só para as figuras; os algoritmos usam só a biblioteca padrão)
pip install -r requirements.txt

# 1) instâncias (100 arquivos, ~214 MB) — funciona em qualquer sistema
python download_instances.py
python download_instances.py --check

# 2) experimentos (alguns minutos em Python puro)
python run_experiments.py            # construtivas + ER  (ou: python run_experiments.py exact_001)
python run_localsearch.py            # busca local a partir das 3 soluções construtivas

# 3) valores de referência (já incluídos em results/best_known.csv)
#    ref/run_exact.sh usa os executáveis de https://github.com/gfonsecabr/shadoks-PACE2025
#    ref/cpsat_ub.py  gera limites superiores com CP-SAT para as instâncias não resolvidas
python collect_best.py

# 4) tabelas e figuras
python summarize.py
```

## Convenções

- Vértices são numerados de 0 a n−1 internamente (o arquivo .gr usa 1..n).
- Todas as heurísticas são determinísticas (empates: maior grau, depois menor índice).
- gap = 100 × (|D| − Best) / Best, calculado após a ER (Seção 6.3) ou após a busca local (Seção 6.4).
- A busca local é determinística e para em um ótimo local; o limite de 300 s nunca foi atingido.
- Tempos não incluem a leitura do arquivo; mediana de 3 execuções (1 execução se n ≥ 200 mil).
