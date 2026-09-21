"""Experimento computacional da Seção 6.3.

Para cada instância executa HC1, HC2 e HC3, aplica a remoção de redundância
(ER) sobre cada solução, verifica a viabilidade e registra tamanho e tempo.

Uso:
    python run_experiments.py                 # todas as instâncias
    python run_experiments.py exact_001 ...   # apenas algumas
Saída: results/resultados.csv
"""
from __future__ import annotations

import csv
import glob
import os
import statistics
import sys
import time

from mds.graph import read_gr
from mds.heuristics import HEURISTICS, is_dominating, remove_redundancy

BASE = os.path.dirname(os.path.abspath(__file__))
INST_DIR = os.path.join(BASE, "instances", "pace_exact")
BEST_CSV = os.path.join(BASE, "results", "best_known.csv")
OUT_CSV = os.path.join(BASE, "results", "resultados.csv")


def load_best() -> dict[str, dict]:
    best = {}
    if os.path.exists(BEST_CSV):
        with open(BEST_CSV) as fh:
            for row in csv.DictReader(fh):
                best[row["inst"]] = row
    return best


def timed(fn, *args, repeats: int = 1):
    """Executa fn `repeats` vezes; devolve (resultado, mediana do tempo em s)."""
    times = []
    out = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        out = fn(*args)
        times.append(time.perf_counter() - t0)
    return out, statistics.median(times)


def main(names: list[str]) -> None:
    best = load_best()
    if not names:
        names = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(INST_DIR, "*.gr")))
    rows = []
    for name in names:
        g = read_gr(os.path.join(INST_DIR, name + ".gr"), name)
        reps = 3 if g.n < 200_000 else 1
        b = best.get(name, {})
        row = {"inst": name, "n": g.n, "m": g.m,
               "best": b.get("best", ""), "best_status": b.get("status", "")}
        for h, fn in HEURISTICS.items():
            k = h[-1]
            sol, t_h = timed(fn, g, repeats=reps)
            red, t_er = timed(remove_redundancy, g, sol, repeats=reps)
            assert is_dominating(g, sol), f"{h} inviável em {name}"
            assert is_dominating(g, red), f"ER{k} inviável em {name}"
            row[h] = len(sol)
            row[f"ER{k}"] = len(red)
            row[f"t{k}"] = round(t_h, 6)
            row[f"tER{k}"] = round(t_er, 6)
            if row["best"]:
                bv = int(row["best"])
                row[f"gap{k}"] = round(100.0 * (len(red) - bv) / bv, 2)
        rows.append(row)
        print(name, g.n, g.m, row["best"],
              *(f"{h}={row[h]}/{row['ER' + h[-1]]}" for h in HEURISTICS),
              *(f"t{h[-1]}={row['t' + h[-1]] + row['tER' + h[-1]]:.3f}s" for h in HEURISTICS),
              flush=True)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    fields = ["inst", "n", "m", "best", "best_status"]
    for h in HEURISTICS:
        k = h[-1]
        fields += [h, f"ER{k}", f"gap{k}", f"t{k}", f"tER{k}"]
    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("salvo em", OUT_CSV)


if __name__ == "__main__":
    main(sys.argv[1:])
