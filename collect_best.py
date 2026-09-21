"""Monta results/best_known.csv a partir das soluções do solver exato.

Cada arquivo ref/<inst>.sol (formato de saída do PACE 2025: primeira linha
não-comentário = k, depois k vértices) é lido e VALIDADO com is_dominating
antes de ser aceito como valor de referência. O valor é marcado como ótimo
("opt") quando o log do solver exato contém "Found optimal solution".
Caso contrário usa-se a melhor solução disponível — inclusive
ref/heur/<inst>.sol (solver heurístico da mesma equipe) e ref/cpsat/<inst>.sol
(CP-SAT, ver ref/cpsat_ub.py) — marcada como melhor conhecida ("ub"), com o
limitante inferior do CP-SAT na coluna "lb".
"""
from __future__ import annotations

import csv
import json
import math
import os

from mds.graph import read_gr
from mds.heuristics import is_dominating

BASE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(BASE, "ref")


def read_sol(path: str) -> list[int] | None:
    if not os.path.exists(path):
        return None
    vals = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("c"):
                continue
            vals.append(int(line.split()[0]))
    if not vals:
        return None
    k, verts = vals[0], vals[1:]
    if k != len(verts):
        return None
    return [v - 1 for v in verts]


def main() -> None:
    runs = {}
    with open(os.path.join(REF, "exact_runs.csv")) as fh:
        for line in fh:
            name, rc, t = line.strip().split(",")
            runs[name] = (int(rc), float(t))
    rows = []
    for name in sorted(runs):
        rc, t = runs[name]
        sol = read_sol(os.path.join(REF, name + ".sol"))
        log = os.path.join(REF, name + ".log")
        proved = sol is not None and os.path.exists(log) and \
            "Found optimal solution" in open(log).read()
        lb = len(sol) if proved else ""
        if not proved:
            # melhor limite superior disponível: solver heurístico ou CP-SAT
            for sub in ("heur", "cpsat"):
                alt = read_sol(os.path.join(REF, sub, name + ".sol"))
                if alt is not None and (sol is None or len(alt) < len(sol)):
                    sol = alt
            info = os.path.join(REF, "cpsat", name + ".json")
            if os.path.exists(info):
                cp = json.load(open(info))
                lb = int(math.ceil(cp["bound"] - 1e-6))
                if cp["status"] == "OPTIMAL" and sol is not None and len(sol) == cp["value"]:
                    proved = True
        if sol is None:
            print(name, "sem solução (rc=%d)" % rc)
            continue
        g = read_gr(os.path.join(BASE, "instances", "pace_exact", name + ".gr"), name)
        ok = is_dominating(g, sol) and len(set(sol)) == len(sol)
        if not ok:
            print(name, "SOLUÇÃO INVÁLIDA — descartada")
            continue
        rows.append({"inst": name, "best": len(sol), "lb": lb,
                     "status": "opt" if proved else "ub", "time_exact": round(t, 2)})
        print(name, len(sol), rows[-1]["status"], t)
    os.makedirs(os.path.join(BASE, "results"), exist_ok=True)
    with open(os.path.join(BASE, "results", "best_known.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["inst", "best", "lb", "status", "time_exact"])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
