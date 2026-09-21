"""Leitura de grafos no formato PACE 2025 (.gr) e estrutura de dados básica.

Formato .gr (PACE 2025 - Dominating Set):
    c <comentário>
    p ds <n> <m>
    u v          (uma aresta por linha, vértices numerados de 1 a n)

Internamente os vértices são renumerados para 0..n-1.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Graph:
    n: int
    adj: list[list[int]]          # listas de adjacência (vizinhança aberta N(v))
    name: str = ""
    m: int = field(init=False)

    def __post_init__(self) -> None:
        self.m = sum(len(a) for a in self.adj) // 2

    def degree(self, v: int) -> int:
        return len(self.adj[v])

    def closed_neighborhood(self, v: int) -> list[int]:
        """N[v] = {v} ∪ N(v)."""
        return [v, *self.adj[v]]


def read_gr(path: str, name: str | None = None) -> Graph:
    """Lê um arquivo .gr do PACE 2025. Ignora laços e arestas repetidas."""
    n = None
    edges = []
    with open(path, "r") as fh:
        for line in fh:
            if not line or line[0] == "c" or line[0] == "\n":
                continue
            if line[0] == "p":
                parts = line.split()
                n = int(parts[2])
                continue
            a, b = line.split()
            edges.append((int(a) - 1, int(b) - 1))
    if n is None:
        raise ValueError(f"linha 'p ds n m' não encontrada em {path}")
    return from_edges(n, edges, name or path.rsplit("/", 1)[-1].rsplit(".", 1)[0])


def from_edges(n: int, edges, name: str = "") -> Graph:
    neigh = [set() for _ in range(n)]
    for u, v in edges:
        if u == v:
            continue
        neigh[u].add(v)
        neigh[v].add(u)
    adj = [sorted(s) for s in neigh]
    return Graph(n=n, adj=adj, name=name)
