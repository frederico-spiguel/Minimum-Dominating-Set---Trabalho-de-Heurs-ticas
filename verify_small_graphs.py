"""Teste de corretude em grafos pequenos aleatórios.

Para cada grafo (n <= 18), calcula o ótimo γ(G) por enumeração exaustiva e verifica:
  * HC1, HC2, HC3, ER, busca local (BL) e Iterated Greedy (IG) devolvem conjuntos
    dominantes; ER, BL e IG devolvem conjuntos minimais;
  * nenhum método encontra solução menor que o ótimo (sanidade do verificador);
  * as estruturas incrementais (cover, crit, h) da solução do IG coincidem com as
    recalculadas do zero, inclusive após desfazer iterações rejeitadas;
  * o IG com listas de adjacência e o IG com vetores de bits (modo para grafos densos)
    produzem exatamente a mesma execução (mesma trajetória e mesma solução).
Também informa em quantos grafos cada método atingiu o ótimo.

Uso:  python verify_small_graphs.py [número de grafos]   (padrão: 600)
"""
from __future__ import annotations

import itertools
import random
import sys

import mds.metaheuristic as MH
from mds.graph import from_edges
from mds.heuristics import HEURISTICS, is_dominating, remove_redundancy
from mds.localsearch import local_search
from mds.metaheuristic import IGSolution, iterated_greedy, rebuild_hc3

_is_dense = MH.is_dense


def run_ig(g, D0, dense: bool, **kw) -> dict:
    """IG forçando o modo com vetores de bits (dense=True) ou com listas."""
    MH.is_dense = lambda _g: dense
    try:
        return iterated_greedy(g, D0, **kw)
    finally:
        MH.is_dense = _is_dense


def gamma(g) -> int:
    for k in range(1, g.n + 1):
        for comb in itertools.combinations(range(g.n), k):
            if is_dominating(g, comb):
                return k
    return g.n


def is_minimal(g, D) -> bool:
    s = set(D)
    return all(not is_dominating(g, s - {v}) for v in s)


def check_structures(sol: IGSolution) -> None:
    ref = IGSolution(sol.g, sol.dlist)
    assert sorted(sol.dlist) == sorted(ref.dlist)
    assert sol.cover == ref.cover and sol.h == ref.h and sol.size == ref.size
    for v in sol.dlist:
        assert sol.crit[v] == ref.crit[v]
    if sol.nbits is not None:
        assert sol.dbits == sum(1 << v for v in sol.dlist)


def random_graph(rng: random.Random):
    n = rng.randint(6, 18)
    p = rng.choice([0.15, 0.25, 0.4, 0.6])
    edges = [(u, v) for u in range(n) for v in range(u + 1, n) if rng.random() < p]
    return from_edges(n, edges)


def main(count: int) -> None:
    rng = random.Random(2026)
    hits = {"HC1": 0, "HC2": 0, "HC3": 0, "BL": 0, "IG": 0}
    configs = [dict(destroy=d, k=k, rebuild=r, accept=a, alpha=alpha)
               for d in ("random", "local") for k in (1, 2, 0.2)
               for r in ("hc3", "hc2") for a in ("better", "equal", "rs")
               for alpha in (0.0, 0.5)]
    runs = same = 0
    for t in range(count):
        g = random_graph(rng)
        opt = gamma(g)
        best_ls = None
        for h, fn in HEURISTICS.items():
            d = fn(g)
            assert is_dominating(g, d)
            er = remove_redundancy(g, d)
            assert is_dominating(g, er) and is_minimal(g, er) and len(er) >= opt
            ls = local_search(g, er)["solution"]
            assert is_dominating(g, ls) and is_minimal(g, ls) and len(ls) >= opt
            hits[h] += len(er) == opt
            if h == "HC3":
                best_ls = ls
                hits["BL"] += len(ls) == opt
        cfg = configs[t % len(configs)]
        res = run_ig(g, best_ls, False, seed=t, budget_factor=30, **cfg)
        res_bits = run_ig(g, best_ls, True, seed=t, budget_factor=30, **cfg)
        D = res["solution"]
        assert is_dominating(g, D) and is_minimal(g, D) and opt <= len(D) <= len(best_ls)
        strip = lambda r: ([p[:2] + p[3:] for p in r["trace"]], sorted(r["solution"]),
                           r["iterations"], r["stats"])
        assert strip(res) == strip(res_bits), "listas e vetores de bits divergiram"
        same += 1
        hits["IG"] += len(D) == opt
        # estruturas incrementais após uma iteração aceita/rejeitada, nos dois modos
        for bits in (False, True):
            sol = IGSolution(g, best_ls)
            if bits:
                sol.enable_bits()
            sol.journal = []
            rem = list(sol.dlist)[: max(1, len(sol.dlist) // 2)]
            for v in rem:
                sol.remove(v)
            rebuild_hc3(sol, rng)
            sol.uncovered.clear()
            sol.pop_redundant()
            assert is_dominating(g, sol.dlist)
            check_structures(sol)
            sol.undo(0)
            check_structures(sol)
            assert sorted(sol.dlist) == sorted(best_ls)
        runs += 1
    print(f"{runs} grafos verificados; ótimo atingido:",
          ", ".join(f"{k} {v}/{runs}" for k, v in hits.items()),
          f"| IG com listas = IG com vetores de bits em {same}/{runs}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 600)
