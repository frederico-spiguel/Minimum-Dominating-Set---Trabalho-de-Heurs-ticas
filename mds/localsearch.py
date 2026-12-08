"""Busca local para o Minimum Dominating Set (MDS) — Seção 4 do relatório.

Componentes
-----------
Solução inicial : qualquer conjunto dominante (aqui, HC1/HC2/HC3 + ER).
Vizinhança      : N(D) = N_rem(D) ∪ N_troca(D), com
                  N_rem   — retirar de D um vértice redundante  (movimento (1,0));
                  N_troca — retirar u ∈ D e inserir w ∉ D mantendo a viabilidade
                            (movimento (1,1)); toda solução visitada é tornada
                            minimal pela ER, de modo que uma troca que cria um
                            vértice redundante equivale a um movimento (2,1).
Função guia     : g(D) = (|D|, h(D)) em ordem lexicográfica, com
                  h(D) = |{x ∈ V : cover(x) = 1}| (vértices dominados uma única
                  vez). Como todo movimento aceito reduz g lexicograficamente e g
                  é limitada inferiormente, a busca sempre termina.
Estratégia      : primeira melhora (first improvement), varrendo D ciclicamente
                  até que nenhum movimento melhore g (ótimo local).

Estruturas incrementais
-----------------------
cover[x] = |N[x] ∩ D|
crit[y]  = |{x ∈ N[y] : cover(x) = 1}| para y ∈ D
           (y é redundante ⇔ crit[y] = 0; a remoção de y mantém a viabilidade)
h        = |{x : cover(x) = 1}|
Toda inserção/remoção atualiza essas estruturas em O(Σ_{x ∈ N[v]} deg(x)).
"""
from __future__ import annotations

import time
from bisect import bisect_left

from .graph import Graph


class Solution:
    """Conjunto dominante com as estruturas incrementais da busca local."""

    __slots__ = ("g", "adj", "in_d", "cover", "crit", "size", "h",
                 "redundant", "uncovered")

    def __init__(self, g: Graph, D) -> None:
        self.g = g
        self.adj = adj = g.adj
        n = g.n
        self.in_d = in_d = bytearray(n)
        self.cover = cover = [0] * n
        self.crit = crit = [0] * n
        self.h = 0
        self.redundant = []      # pilha de candidatos a redundante (verificação preguiçosa)
        self.uncovered = set()   # usado apenas durante uma troca
        for v in D:
            in_d[v] = 1
        self.size = sum(in_d)
        for v in range(n):
            if in_d[v]:
                cover[v] += 1
                for w in adj[v]:
                    cover[w] += 1
        for x in range(n):
            if cover[x] == 1:
                self.h += 1
                if in_d[x]:
                    crit[x] += 1
                else:
                    for y in adj[x]:
                        if in_d[y]:
                            crit[y] += 1
                            break
        self.redundant = [v for v in range(n) if in_d[v] and crit[v] == 0]

    # -- consultas ---------------------------------------------------------
    def vertices(self) -> list[int]:
        return [v for v in range(self.g.n) if self.in_d[v]]

    def _adjacent(self, w: int, x: int) -> bool:
        """x ∈ N[w]? (listas de adjacência ordenadas -> busca binária)"""
        if x == w:
            return True
        a = self.adj[w]
        i = bisect_left(a, x)
        return i < len(a) and a[i] == x

    # -- atualizações ------------------------------------------------------
    def add(self, v: int) -> None:
        adj, cover, crit, in_d = self.adj, self.cover, self.crit, self.in_d
        in_d[v] = 1
        self.size += 1
        crit[v] = 0
        for x in (v, *adj[v]):
            c = cover[x]
            cover[x] = c + 1
            if c == 0:
                self.h += 1
                crit[v] += 1
                self.uncovered.discard(x)
            elif c == 1:
                self.h -= 1
                # o antigo dominador único de x perde um vértice crítico
                if in_d[x] and x != v:
                    y = x
                else:
                    y = next(t for t in adj[x] if in_d[t] and t != v)
                crit[y] -= 1
                if crit[y] == 0:
                    self.redundant.append(y)

    def remove(self, v: int) -> None:
        """Retira v de D. Se v não for redundante, a solução fica temporariamente
        inviável e os vértices descobertos ficam em `uncovered`."""
        adj, cover, crit, in_d = self.adj, self.cover, self.crit, self.in_d
        in_d[v] = 0
        self.size -= 1
        for x in (v, *adj[v]):
            c = cover[x]
            cover[x] = c - 1
            if c == 1:
                self.h -= 1
                self.uncovered.add(x)
            elif c == 2:
                self.h += 1
                y = x if in_d[x] else next(t for t in adj[x] if in_d[t])
                crit[y] += 1

    def pop_redundant(self) -> int:
        """Remove todos os vértices redundantes (ER incremental). Devolve quantos."""
        removed = 0
        stack, in_d, crit = self.redundant, self.in_d, self.crit
        while stack:
            y = stack.pop()
            if in_d[y] and crit[y] == 0:
                self.remove(y)
                removed += 1
        return removed


def local_search(g: Graph, D0, time_limit: float = 120.0) -> dict:
    """Busca local de primeira melhora. Devolve estatísticas e a solução final."""
    t0 = time.perf_counter()
    sol = Solution(g, D0)
    sol.pop_redundant()                 # garante solução minimal no início
    adj, in_d, cover, crit = sol.adj, sol.in_d, sol.cover, sol.crit
    stats = {"rem": 0, "swap": 0, "plateau": 0, "er": 0}
    passes = 0
    converged = True

    def try_swap(u: int) -> bool:
        """Procura w ∉ D que cubra os vértices críticos de u e aceite o movimento
        segundo a função guia. Devolve True se um movimento foi aplicado."""
        U = [x for x in (u, *adj[u]) if cover[x] == 1]
        xs = U[0]
        for x in U:
            if len(adj[x]) < len(adj[xs]):
                xs = x
        size0, h0 = sol.size, sol.h
        for w in (xs, *adj[xs]):
            if in_d[w] or w == u:
                continue
            if any(not sol._adjacent(w, x) for x in U):
                continue
            sol.remove(u)
            sol.add(w)
            nr = sol.pop_redundant()
            if sol.size < size0:               # (2,1): |D| diminuiu
                stats["swap"] += 1
                stats["er"] += nr
                return True
            if sol.h < h0:                     # platô guiado por h
                stats["plateau"] += 1
                return True
            sol.remove(w)                      # desfaz a troca
            sol.add(u)
        return False

    improved = True
    while improved:
        improved = False
        passes += 1
        for u in sol.vertices():
            if not in_d[u]:
                continue
            if time.perf_counter() - t0 > time_limit:
                converged = False
                improved = False
                break
            if crit[u] == 0:                   # movimento (1,0)
                sol.remove(u)
                stats["rem"] += 1
                improved = True
            elif try_swap(u):
                improved = True

    return {
        "solution": sol.vertices(),
        "size": sol.size,
        "time": time.perf_counter() - t0,
        "passes": passes,
        "moves_rem": stats["rem"],
        "moves_swap": stats["swap"],
        "moves_plateau": stats["plateau"],
        "er_removals": stats["er"],
        "converged": converged,
    }
