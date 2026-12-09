"""Limite inferior pela relaxação linear do modelo (1)-(3) nas instâncias sem ótimo provado.

min sum x_v  s.a.  sum_{u in N[v]} x_u >= 1,  0 <= x_v <= 1.
Como o ótimo inteiro é >= valor da relaxação, ceil(LP) é um limite inferior de gamma(G).
Resolve com o HiGHS (scipy.optimize.linprog). Saída: results/lp_bounds.csv.

Uso:  python ref/lp_lb.py
"""
from __future__ import annotations

import csv
import math
import os
import sys
import time

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mds.graph import read_gr  # noqa: E402
from mds.instances import INST_DIR, RESULTS, load_meta  # noqa: E402


def lp_bound(g) -> tuple[float, float]:
    rows, cols = [], []
    for v in range(g.n):
        rows.append(v)
        cols.append(v)
        for u in g.adj[v]:
            rows.append(v)
            cols.append(u)
    A = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(g.n, g.n))
    t0 = time.perf_counter()
    res = linprog(np.ones(g.n), A_ub=-A, b_ub=-np.ones(g.n), bounds=(0, 1), method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    return float(res.fun), time.perf_counter() - t0


def main() -> None:
    meta = load_meta()
    names = sorted(i for i, r in meta.items() if r.get("status") != "opt")
    out = os.path.join(RESULTS, "lp_bounds.csv")
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["inst", "n", "lp", "lb", "t"])
        for i in names:
            g = read_gr(os.path.join(INST_DIR, i + ".gr"), i)
            val, t = lp_bound(g)
            lb = math.ceil(val - 1e-6)
            w.writerow([i, g.n, f"{val:.4f}", lb, f"{t:.2f}"])
            fh.flush()
            print(i, g.n, round(val, 2), lb, f"{t:.1f}s", flush=True)


if __name__ == "__main__":
    main()
