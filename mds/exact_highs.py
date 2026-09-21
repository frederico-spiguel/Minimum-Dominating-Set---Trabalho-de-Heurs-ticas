"""Modelo PLI do MDS resolvido com o HiGHS (solver MIP open-source)."""
from __future__ import annotations
import numpy as np
import highspy
from .graph import Graph


def solve_highs(g: Graph, time_limit: float = 300.0, threads: int = 2, verbose=False) -> dict:
    n = g.n
    h = highspy.Highs()
    h.setOptionValue("output_flag", verbose)
    h.setOptionValue("time_limit", float(time_limit))
    h.setOptionValue("threads", threads)
    h.setOptionValue("mip_rel_gap", 0.0)
    inf = highspy.kHighsInf
    lp = highspy.HighsLp()
    lp.num_col_ = n
    lp.num_row_ = n
    lp.col_cost_ = np.ones(n)
    lp.col_lower_ = np.zeros(n)
    lp.col_upper_ = np.ones(n)
    lp.row_lower_ = np.ones(n)
    lp.row_upper_ = np.full(n, inf)
    # matriz em formato por colunas: coluna v tem 1 nas linhas N[v] (simétrica)
    starts = [0]
    index = []
    for v in range(n):
        col = sorted([v, *g.adj[v]])
        index.extend(col)
        starts.append(len(index))
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_ = np.array(starts, dtype=np.int32)
    lp.a_matrix_.index_ = np.array(index, dtype=np.int32)
    lp.a_matrix_.value_ = np.ones(len(index))
    lp.integrality_ = [highspy.HighsVarType.kInteger] * n
    h.passModel(lp)
    h.run()
    info = h.getInfo()
    status = h.modelStatusToString(h.getModelStatus())
    val = info.objective_function_value if info.primal_solution_status == 2 else None
    return {
        "status": status,
        "value": int(round(val)) if val is not None else None,
        "bound": info.mip_dual_bound,
        "time": h.getRunTime(),
    }
