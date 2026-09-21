"""Modelo de Programação Inteira para o MDS resolvido com o CP-SAT (OR-Tools).

    min  Σ_v x_v
    s.a. Σ_{u ∈ N[v]} x_u >= 1     ∀ v ∈ V
         x_v ∈ {0, 1}

Usado apenas para obter o valor de referência (ótimo ou melhor conhecido)
de cada instância, usado no cálculo do gap.
"""
from __future__ import annotations

from ortools.sat.python import cp_model

from .graph import Graph


def solve_cpsat(g: Graph, time_limit: float = 300.0, workers: int = 2,
                hint=None) -> dict:
    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"x{v}") for v in range(g.n)]
    for v in range(g.n):
        model.AddBoolOr([x[v]] + [x[u] for u in g.adj[v]])
    model.Minimize(sum(x))
    if hint is not None:
        hs = set(hint)
        for v in range(g.n):
            model.AddHint(x[v], 1 if v in hs else 0)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    status = solver.Solve(model)
    res = {
        "status": solver.StatusName(status),
        "value": None,
        "bound": solver.BestObjectiveBound(),
        "time": solver.WallTime(),
        "solution": None,
    }
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        res["value"] = int(round(solver.ObjectiveValue()))
        res["solution"] = [v for v in range(g.n) if solver.Value(x[v])]
    return res
