"""Limite superior (e inferior) via CP-SAT para as instâncias que o resolvedor
exato não resolveu no limite de tempo. A solução inicial (hint) é a melhor
solução das heurísticas HC1-HC3 + ER. Grava ref/cpsat/<inst>.sol (formato PACE)
e ref/cpsat/<inst>.json (status, valor, limitante inferior, tempo)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mds.graph import read_gr
from mds.heuristics import HEURISTICS, remove_redundancy, is_dominating
from mds.exact import solve_cpsat

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TL = float(sys.argv[1])
os.makedirs(os.path.join(BASE, "ref", "cpsat"), exist_ok=True)
for name in sys.argv[2:]:
    g = read_gr(os.path.join(BASE, "instances", "pace_exact", name + ".gr"), name)
    hint = min((remove_redundancy(g, h(g)) for h in HEURISTICS.values()), key=len)
    res = solve_cpsat(g, time_limit=TL, workers=2, hint=hint)
    sol = res.pop("solution")
    assert sol is not None and is_dominating(g, sol)
    with open(os.path.join(BASE, "ref", "cpsat", name + ".sol"), "w") as fh:
        fh.write(f"{len(sol)}\n" + "".join(f"{v + 1}\n" for v in sol))
    res["hint"] = len(hint)
    with open(os.path.join(BASE, "ref", "cpsat", name + ".json"), "w") as fh:
        json.dump(res, fh)
    print(name, res, flush=True)
