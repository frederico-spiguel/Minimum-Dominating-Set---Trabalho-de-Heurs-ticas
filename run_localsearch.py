"""Experimento da busca local (Seção 6.3).

Para cada instância e cada solução inicial (HC1+ER, HC2+ER, HC3+ER) executa a
busca local da Seção 4, verifica a viabilidade da solução e registra tamanho,
tempo e contagem de movimentos.

Uso:
    python run_localsearch.py                 # todas as instâncias
    python run_localsearch.py exact_001 ...   # apenas algumas
Saída: results/resultados_bl.csv
"""
from __future__ import annotations

import csv
import glob
import os
import sys
import time

from mds.graph import read_gr
from mds.heuristics import HEURISTICS, is_dominating, remove_redundancy
from mds.localsearch import local_search

BASE = os.path.dirname(os.path.abspath(__file__))
INST_DIR = os.path.join(BASE, "instances", "pace_exact")
BEST_CSV = os.path.join(BASE, "results", "best_known.csv")
OUT_CSV = os.path.join(BASE, "results", "resultados_bl.csv")
TIME_LIMIT = 300.0

FIELDS = ["inst", "n", "m", "best", "best_status"]
for k in "123":
    FIELDS += [f"ini{k}", f"BL{k}", f"gapBL{k}", f"tcon{k}", f"tBL{k}",
               f"passes{k}", f"swap{k}", f"plateau{k}", f"er{k}", f"conv{k}"]


def main(names: list[str]) -> None:
    best = {}
    with open(BEST_CSV) as fh:
        for row in csv.DictReader(fh):
            best[row["inst"]] = row
    if not names:
        names = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(INST_DIR, "*.gr")))
    rows = []
    for name in names:
        g = read_gr(os.path.join(INST_DIR, name + ".gr"), name)
        b = best[name]
        bv = int(b["best"])
        row = {"inst": name, "n": g.n, "m": g.m, "best": bv, "best_status": b["status"]}
        for h, fn in HEURISTICS.items():
            k = h[-1]
            t0 = time.perf_counter()
            start = remove_redundancy(g, fn(g))       # solução inicial: HCk + ER
            t_con = time.perf_counter() - t0
            res = local_search(g, start, time_limit=TIME_LIMIT)
            sol = res["solution"]
            assert is_dominating(g, sol), f"busca local inviável em {name} ({h})"
            assert len(set(sol)) == len(sol) == res["size"]
            assert res["size"] <= len(start), f"busca local piorou {name} ({h})"
            row.update({
                f"ini{k}": len(start), f"BL{k}": res["size"],
                f"gapBL{k}": round(100.0 * (res["size"] - bv) / bv, 2),
                f"tcon{k}": round(t_con, 6), f"tBL{k}": round(res["time"], 6),
                f"passes{k}": res["passes"], f"swap{k}": res["moves_swap"],
                f"plateau{k}": res["moves_plateau"], f"er{k}": res["er_removals"],
                f"conv{k}": int(res["converged"]),
            })
        rows.append(row)
        print(name, g.n, g.m, bv,
              *(f"HC{k}: {row['ini' + k]}→{row['BL' + k]} ({row['gapBL' + k]}%, {row['tBL' + k]:.2f}s)"
                for k in "123"), flush=True)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("salvo em", OUT_CSV)


if __name__ == "__main__":
    main(sys.argv[1:])
