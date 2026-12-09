"""Iterated Greedy nas 124 instâncias de Casado et al. (2023) (Seção 6.5.2).

Usa a mesma configuração e o mesmo orçamento do experimento final nas instâncias do
PACE (run_metaheuristic.py), sem nenhum ajuste para este conjunto, e as mesmas 10
sementes. Os valores publicados pelos autores para IG, RLS, ILP e as variantes de ACO
estão em results/literatura_casado.csv (ver ref/extract_casado_table.py).

Requer as instâncias convertidas: python download_literature_instances.py

Uso:   python run_literature.py [--workers 8] [--budget 25] [--only nome1,nome2]
Saída: results/resultados_ig_casado.csv
"""
from __future__ import annotations

import argparse
import csv
import os

from mds.instances import BASE, RESULTS
from mds.runner import run_tasks
from run_metaheuristic import SEEDS, final_config

INST = os.path.join(BASE, "instances", "casado")
LIT = os.path.join(RESULTS, "literatura_casado.csv")
OUT = os.path.join(RESULTS, "resultados_ig_casado.csv")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--budget", type=float, default=25.0)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    cfg = final_config(a.budget)
    with open(LIT, newline="") as fh:
        names = [r["inst"] for r in csv.DictReader(fh)]
    if a.only:
        names = [x for x in names if x in a.only.split(",")]
    missing = [x for x in names if not os.path.exists(os.path.join(INST, x + ".gr"))]
    if missing:
        raise SystemExit(f"{len(missing)} instâncias faltando (ex.: {missing[0]}); "
                         "rode python download_literature_instances.py")
    tasks = [(os.path.join(INST, x + ".gr"), x, "IG", cfg, SEEDS) for x in names]
    print(f"IG {cfg}: {len(tasks)} instâncias de Casado et al. (2023) × {len(SEEDS)} sementes")
    run_tasks(tasks, OUT, a.workers)


if __name__ == "__main__":
    main()
