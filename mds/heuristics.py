"""Heurísticas construtivas para o Minimum Dominating Set (MDS).

Representação da solução: vetor binário x (x[v] = 1 se v ∈ D). As funções
retornam a lista de vértices de D na ordem em que foram inseridos.

Estruturas auxiliares usadas em todas as heurísticas:
    dominated[u]  -> True se u já é dominado por D (u ∈ D ou vizinho de D)
    gain[v]       -> |N[v] ∩ U|, nº de vértices ainda não dominados que v
                     dominaria se fosse inserido (U = não dominados)

HC1 - Gulosa estática por grau
HC2 - Gulosa adaptativa (maior ganho) — clássica de Johnson/Chvátal
HC3 - Gulosa dirigida pelo vértice mais restrito
ER  - Remoção de redundância (torna a solução minimal)
"""
from __future__ import annotations

import heapq

from .graph import Graph


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def is_dominating(g: Graph, sol) -> bool:
    """Verifica se `sol` é um conjunto dominante de g."""
    in_d = bytearray(g.n)
    for v in sol:
        in_d[v] = 1
    for u in range(g.n):
        if in_d[u]:
            continue
        if not any(in_d[w] for w in g.adj[u]):
            return False
    return True


# --------------------------------------------------------------------------
# HC1 — Gulosa estática por grau
# --------------------------------------------------------------------------
def hc1_static_degree(g: Graph) -> list[int]:
    """Ordena os vértices por grau decrescente UMA única vez e percorre a
    lista, inserindo v em D sempre que v ainda dominar pelo menos um vértice
    não dominado (v não dominado ou com vizinho não dominado).

    Complexidade: O(n log n + m).
    """
    adj = g.adj
    order = sorted(range(g.n), key=lambda v: (-len(adj[v]), v))
    dominated = bytearray(g.n)
    remaining = g.n
    sol = []
    for v in order:
        if remaining == 0:
            break
        if dominated[v] and all(dominated[w] for w in adj[v]):
            continue  # v não dominaria nenhum vértice novo -> pula
        sol.append(v)
        if not dominated[v]:
            dominated[v] = 1
            remaining -= 1
        for w in adj[v]:
            if not dominated[w]:
                dominated[w] = 1
                remaining -= 1
    return sol


# --------------------------------------------------------------------------
# HC2 — Gulosa adaptativa (maior ganho)
# --------------------------------------------------------------------------
def hc2_greedy_adaptive(g: Graph) -> list[int]:
    """A cada passo insere o vértice v com maior gain(v) = |N[v] ∩ U|.
    Desempate: maior grau, depois menor índice. Os ganhos são atualizados
    incrementalmente e a seleção usa um heap com "lazy deletion".

    Garantia teórica: |D| <= H(Δ+1) · γ(G)  (H = número harmônico).
    Complexidade: O((n + m) log n).
    """
    adj = g.adj
    n = g.n
    gain = [len(a) + 1 for a in adj]
    dominated = bytearray(n)
    in_d = bytearray(n)
    heap = [(-gain[v], -len(adj[v]), v) for v in range(n)]
    heapq.heapify(heap)
    remaining = n
    sol = []
    while remaining > 0:
        neg_gain, _, v = heapq.heappop(heap)
        if in_d[v] or -neg_gain != gain[v]:
            continue  # entrada desatualizada
        in_d[v] = 1
        sol.append(v)
        # vértices de N[v] que passam a ser dominados
        for u in (v, *adj[v]):
            if dominated[u]:
                continue
            dominated[u] = 1
            remaining -= 1
            # u deixou de contar no ganho de todos os vértices de N[u]
            for w in (u, *adj[u]):
                gain[w] -= 1
                if not in_d[w] and gain[w] > 0:
                    heapq.heappush(heap, (-gain[w], -len(adj[w]), w))
    return sol


# --------------------------------------------------------------------------
# HC3 — Gulosa dirigida pelo vértice mais restrito
# --------------------------------------------------------------------------
def hc3_most_constrained(g: Graph) -> list[int]:
    """Enquanto houver vértice não dominado:
        1. escolhe o vértice não dominado u com MENOS opções de dominação,
           i.e., menor |N[u]| (menor grau; desempate pelo menor índice);
        2. entre os candidatos w ∈ N[u], insere em D o de maior gain(w)
           (desempate: maior grau, depois menor índice).

    É a adaptação para o MDS da regra clássica do Set Covering "cubra
    primeiro o elemento mais difícil de cobrir". Folhas são tratadas
    naturalmente: o vizinho da folha (vértice suporte) é escolhido.
    Complexidade: O(n log n + m).
    """
    adj = g.adj
    n = g.n
    gain = [len(a) + 1 for a in adj]
    dominated = bytearray(n)
    order = sorted(range(n), key=lambda v: (len(adj[v]), v))
    sol = []
    for u in order:
        if dominated[u]:
            continue
        # melhor candidato em N[u]
        best = u
        best_key = (gain[u], len(adj[u]), -u)
        for w in adj[u]:
            key = (gain[w], len(adj[w]), -w)
            if key > best_key:
                best, best_key = w, key
        v = best
        sol.append(v)
        for x in (v, *adj[v]):
            if dominated[x]:
                continue
            dominated[x] = 1
            for w in (x, *adj[x]):
                gain[w] -= 1
    return sol


# --------------------------------------------------------------------------
# ER — Remoção de redundância
# --------------------------------------------------------------------------
def remove_redundancy(g: Graph, sol) -> list[int]:
    """Um vértice v ∈ D é redundante se todo u ∈ N[v] continua dominado sem
    v, isto é, cover[u] >= 2, onde cover[u] = |N[u] ∩ D|.

    Percorre D em ordem crescente de grau (vértices que dominam pouco são
    testados primeiro; desempate: inseridos por último primeiro) e remove
    cada vértice redundante, atualizando cover. A solução resultante é um
    conjunto dominante MINIMAL. Complexidade: O(n + m).
    """
    adj = g.adj
    cover = [0] * g.n
    for v in sol:
        cover[v] += 1
        for w in adj[v]:
            cover[w] += 1
    pos = {v: i for i, v in enumerate(sol)}
    order = sorted(sol, key=lambda v: (len(adj[v]), -pos[v]))
    removed = set()
    for v in order:
        if cover[v] >= 2 and all(cover[w] >= 2 for w in adj[v]):
            removed.add(v)
            cover[v] -= 1
            for w in adj[v]:
                cover[w] -= 1
    return [v for v in sol if v not in removed]


HEURISTICS = {
    "HC1": hc1_static_degree,
    "HC2": hc2_greedy_adaptive,
    "HC3": hc3_most_constrained,
}
