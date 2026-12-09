"""Iterated Greedy (IG) para o Minimum Dominating Set — Seção 5 do relatório.

Esquema (Ruiz e Stützle, 2007; Casado et al., 2023):

    D  <- BL(ER(HC3))                       solução inicial única
    repita até esgotar o orçamento:
        D' <- Destruição(D, k)              retira k vértices de D (solução inviável)
        D' <- Reconstrução(D')              gulosa, até dominar todos os vértices
        D' <- BL_restrita(ER(D'))           ER + busca local da Seção 4 na região alterada
        D  <- Aceitação(D, D')
    devolve a melhor solução encontrada

Componentes configuráveis (estudados na Seção 6.5):
    destroy  : "random"  — k vértices de D sorteados uniformemente (Casado et al., 2023)
               "local"   — os k vértices de D mais próximos (busca em largura) de um
                           vértice de D sorteado
    k        : número de vértices destruídos por iteração; inteiro (absoluto) ou
               float em (0, 1) (fração β de |D|, como em Casado et al., 2023).
               Em ambos os casos, 1 <= k <= |D|/2.
    rebuild  : "hc3" — regra da HC3: domina primeiro o vértice não dominado de menor
                       grau, escolhendo o candidato de maior ganho em N[u]
               "hc2" — regra de Casado et al. (2023) e da HC2: insere o vértice de
                       maior ganho entre todos os candidatos
    accept   : "better" — aceita D' só se |D'| < |D| (Casado et al., 2023)
               "equal"  — aceita D' se |D'| <= |D| (caminhada em platôs)
               "rs"     — além disso, aceita piora Δ com probabilidade exp(-Δ/T)
                          (critério de temperatura constante de Ruiz e Stützle, 2007)
    budget   : critério de parada = total de vértices destruídos (soma de k ao longo
               das iterações). Não depende do relógio, de modo que a mesma semente
               reproduz exatamente a mesma execução em qualquer máquina.

A solução é mantida com as estruturas incrementais da busca local (cover, crit, h),
acrescidas de uma lista de D para sorteio em O(1) e de um diário de operações que
permite desfazer uma iteração rejeitada em tempo proporcional às alterações feitas.
"""
from __future__ import annotations

import heapq
import math
import random
import time

from .graph import Graph
from .heuristics import hc3_most_constrained, is_dominating, remove_redundancy
from .localsearch import Solution, local_search


class IGSolution(Solution):
    """Solution + lista de D (sorteio em O(1)) + diário para desfazer iterações."""

    __slots__ = ("dlist", "dpos", "journal", "nbits", "ubits", "dbits")

    def __init__(self, g: Graph, D) -> None:
        super().__init__(g, D)
        self.dlist = [v for v in range(g.n) if self.in_d[v]]
        self.dpos = {v: i for i, v in enumerate(self.dlist)}
        self.journal = None
        self.nbits = None        # N[v] como vetor de bits (só em grafos densos)
        self.ubits = 0           # vértices não dominados como vetor de bits
        self.dbits = 0           # D como vetor de bits (só em grafos densos)

    def enable_bits(self) -> None:
        """Modo para grafos densos: N[v] e D também como vetores de bits (inteiros)."""
        self.nbits = closed_neighborhood_bits(self.g)
        self.dbits = sum(1 << v for v in self.dlist)

    # Em grafos densos, achar o único dominador de x percorrendo N(x) custa O(grau);
    # com os vetores de bits, (N[x] ∩ D) \ {v} sai de uma operação AND. As duas versões
    # abaixo repetem Solution.add/remove trocando apenas essa busca (mesma semântica).
    def _add_dense(self, v: int) -> None:
        adj, cover, crit, nbits = self.adj, self.cover, self.crit, self.nbits
        self.in_d[v] = 1
        self.size += 1
        crit[v] = 0
        dmask = self.dbits                     # D antes de incluir v
        self.dbits = dmask | (1 << v)
        for x in (v, *adj[v]):
            c = cover[x]
            cover[x] = c + 1
            if c == 0:
                self.h += 1
                crit[v] += 1
                self.uncovered.discard(x)
            elif c == 1:
                self.h -= 1
                y = (nbits[x] & dmask).bit_length() - 1
                crit[y] -= 1
                if crit[y] == 0:
                    self.redundant.append(y)

    def _remove_dense(self, v: int) -> None:
        adj, cover, crit, nbits = self.adj, self.cover, self.crit, self.nbits
        self.in_d[v] = 0
        self.size -= 1
        self.dbits = dmask = self.dbits & ~(1 << v)
        for x in (v, *adj[v]):
            c = cover[x]
            cover[x] = c - 1
            if c == 1:
                self.h -= 1
                self.uncovered.add(x)
            elif c == 2:
                self.h += 1
                crit[(nbits[x] & dmask).bit_length() - 1] += 1

    def add(self, v: int) -> None:
        if self.nbits is not None:
            self._add_dense(v)
            self.ubits &= ~self.nbits[v]
        else:
            Solution.add(self, v)
        self.dpos[v] = len(self.dlist)
        self.dlist.append(v)
        if self.journal is not None:
            self.journal.append(v)

    def remove(self, v: int) -> None:
        if self.nbits is not None:
            self._remove_dense(v)
        else:
            Solution.remove(self, v)
        i = self.dpos.pop(v)
        last = self.dlist.pop()
        if last != v:
            self.dlist[i] = last
            self.dpos[last] = i
        if self.journal is not None:
            self.journal.append(~v)

    def undo(self, mark: int) -> None:
        """Desfaz as operações do diário a partir da posição `mark`."""
        j = self.journal
        self.journal = None
        while len(j) > mark:
            op = j.pop()
            if op >= 0:
                self.remove(op)
            else:
                self.add(~op)
        self.journal = j
        self.redundant.clear()
        self.uncovered.clear()


# --------------------------------------------------------------------------
# Destruição
# --------------------------------------------------------------------------
def destroy_random(sol: IGSolution, k: int, rng: random.Random) -> list[int]:
    return rng.sample(sol.dlist, k)


def destroy_local(sol: IGSolution, k: int, rng: random.Random) -> list[int]:
    """Os k vértices de D mais próximos (em número de arestas) de um vértice
    de D sorteado; empates na ordem da busca em largura."""
    adj, in_d = sol.adj, sol.in_d
    s = rng.choice(sol.dlist)
    out = [s]
    seen = {s}
    frontier = [s]
    while frontier and len(out) < k:
        nxt = []
        for x in frontier:
            for y in adj[x]:
                if y in seen:
                    continue
                seen.add(y)
                nxt.append(y)
                if in_d[y]:
                    out.append(y)
                    if len(out) == k:
                        return out
        rng.shuffle(nxt)
        frontier = nxt
    return out


# --------------------------------------------------------------------------
# Reconstrução
# --------------------------------------------------------------------------
def closed_neighborhood_bits(g: Graph) -> list[int]:
    """N[v] de cada vértice como inteiro usado como vetor de bits (bit x = 1 se x ∈ N[v])."""
    out = []
    nbytes = g.n // 8 + 1
    for v in range(g.n):
        ba = bytearray(nbytes)
        ba[v >> 3] |= 1 << (v & 7)
        for x in g.adj[v]:
            ba[x >> 3] |= 1 << (x & 7)
        out.append(int.from_bytes(ba, "little"))
    return out


def is_dense(g: Graph) -> bool:
    """Grafos em que vale a pena calcular ganhos com vetores de bits."""
    return g.n <= 20_000 and 2 * g.m >= 0.05 * g.n * (g.n - 1)


def _start_rebuild(sol: IGSolution) -> None:
    if sol.nbits is not None:
        ba = bytearray(sol.g.n // 8 + 1)
        for u in sol.uncovered:
            ba[u >> 3] |= 1 << (u & 7)
        sol.ubits = int.from_bytes(ba, "little")


def _gain(sol: IGSolution, w: int) -> int:
    """gain(w) = |N[w] ∩ U|. Em grafos densos, usa os vetores de bits (mesmo valor)."""
    if sol.nbits is not None:
        return (sol.nbits[w] & sol.ubits).bit_count()
    cover = sol.cover
    gn = 1 if cover[w] == 0 else 0
    for x in sol.adj[w]:
        if cover[x] == 0:
            gn += 1
    return gn


def rebuild_hc3(sol: IGSolution, rng: random.Random, alpha: float = 0.0) -> None:
    """Regra da HC3 restrita aos vértices não dominados: percorre-os em ordem
    não decrescente de grau (empates ao acaso) e, para cada u ainda não dominado,
    insere um candidato w ∈ N[u]. Com alpha = 0, o de maior ganho (empate: maior
    grau, ao acaso); com alpha > 0, um sorteado da lista restrita de candidatos
    {w : gain(w) >= gmax - alpha·(gmax - gmin)}, como no GRASP (Feo e Resende, 1995)."""
    adj, cover = sol.adj, sol.cover
    _start_rebuild(sol)
    U = list(sol.uncovered)
    rng.shuffle(U)
    U.sort(key=lambda u: len(adj[u]))
    for u in U:
        if cover[u]:
            continue
        if alpha > 0.0:
            cands = [(w, _gain(sol, w)) for w in (u, *adj[u])]
            gmax = max(c[1] for c in cands)
            gmin = min(c[1] for c in cands if c[1] > 0)
            thr = gmax - alpha * (gmax - gmin)
            sol.add(rng.choice([w for w, gw in cands if gw >= thr and gw > 0]))
            continue
        best, best_key = -1, None
        for w in (u, *adj[u]):
            key = (_gain(sol, w), len(adj[w]), rng.random())
            if best_key is None or key > best_key:
                best, best_key = w, key
        sol.add(best)


def rebuild_hc2(sol: IGSolution, rng: random.Random, alpha: float = 0.0) -> None:
    """Regra de Casado et al. (2023) / HC2: insere o vértice de maior ganho entre
    os candidatos N[U]. Como os ganhos só diminuem, usa avaliação preguiçosa
    (lazy greedy): o topo do heap é reavaliado e reinserido se estiver desatualizado."""
    adj, in_d = sol.adj, sol.in_d
    _start_rebuild(sol)
    cand = set()
    for u in sol.uncovered:
        cand.add(u)
        cand.update(adj[u])
    heap = [(-_gain(sol, w), -len(adj[w]), rng.random(), w) for w in cand if not in_d[w]]
    heapq.heapify(heap)
    while sol.uncovered and heap:
        ng, nd, r, w = heapq.heappop(heap)
        if in_d[w]:
            continue
        gnow = _gain(sol, w)
        if gnow == 0:
            continue
        if gnow != -ng:
            heapq.heappush(heap, (-gnow, nd, r, w))
            continue
        sol.add(w)


# --------------------------------------------------------------------------
# Busca local restrita (Seção 4) à região alterada
# --------------------------------------------------------------------------
def _ball2_in_d(sol: IGSolution, vs, mark: list, stamp: int, out: list, s2: list) -> None:
    """Acrescenta a `out` os vértices de D a distância <= 2 de algum v em `vs`.
    s2[v] = Σ_{x ∈ N[v]} (deg(x) + 1) é o custo de percorrer essa bola; quando ele
    supera 50·|D| (grafos densos, em que a bola cobre quase todo o grafo), é mais
    barato acrescentar D inteiro."""
    adj, in_d = sol.adj, sol.in_d
    if sum(s2[v] for v in vs) > 50 * len(sol.dlist):
        for y in sol.dlist:
            if mark[y] != stamp:
                mark[y] = stamp
                out.append(y)
        return
    for v in vs:
        for x in (v, *adj[v]):
            if in_d[x] and mark[x] != stamp:
                mark[x] = stamp
                out.append(x)
            for y in adj[x]:
                if in_d[y] and mark[y] != stamp:
                    mark[y] = stamp
                    out.append(y)


def _swap_candidates(sol: IGSolution, u: int, U: list, xs: int):
    """Vértices w ∉ D, w ≠ u, que dominam todos os vértices de U (ou seja,
    w ∈ ∩_{x∈U} N[x]), na ordem da Seção 4: xs e depois N(xs) em ordem crescente.
    Em grafos densos, a interseção é feita com vetores de bits (mesma sequência)."""
    if sol.nbits is None:
        in_d, adjacent = sol.in_d, sol._adjacent
        return (w for w in (xs, *sol.adj[xs])
                if not in_d[w] and w != u and all(adjacent(w, x) for x in U))
    nb = sol.nbits
    c = nb[xs]
    for x in U:
        c &= nb[x]
    c &= ~(sol.dbits | (1 << u))
    out = []
    if c >> xs & 1:
        out.append(xs)
        c ^= 1 << xs
    while c:
        low = c & -c
        out.append(low.bit_length() - 1)
        c ^= low
    return out


def restricted_local_search(sol: IGSolution, seeds, mark: list, stamp_box: list,
                            stats: dict, s2: list) -> None:
    """Busca local de primeira melhora da Seção 4, examinando apenas os vértices
    de D próximos das alterações (fila de candidatos, à maneira dos 'don't look
    bits' de Bentley, 1992). Cada movimento aplicado reinsere na fila os vértices
    de D próximos dos vértices alterados. Usa a mesma função guia g = (|D|, h)."""
    adj, in_d, cover, crit, journal = sol.adj, sol.in_d, sol.cover, sol.crit, sol.journal
    stamp_box[0] += 1
    st = stamp_box[0]
    queue: list[int] = []
    _ball2_in_d(sol, seeds, mark, st, queue, s2)
    qi = 0
    while qi < len(queue):
        u = queue[qi]
        qi += 1
        mark[u] = 0
        if not in_d[u]:
            continue
        j0 = len(journal)
        if crit[u] == 0:                       # movimento (1,0)
            sol.remove(u)
            stats["rem"] += 1
        else:                                  # movimento (1,1) + ER = (2,1)
            U = [x for x in (u, *adj[u]) if cover[x] == 1]
            xs = U[0]
            for x in U:
                if len(adj[x]) < len(adj[xs]):
                    xs = x
            size0, h0 = sol.size, sol.h
            moved = False
            for w in _swap_candidates(sol, u, U, xs):
                sol.remove(u)
                sol.add(w)
                sol.pop_redundant()
                if sol.size < size0:
                    stats["swap"] += 1
                    moved = True
                    break
                if sol.h < h0:
                    stats["plateau"] += 1
                    moved = True
                    break
                sol.remove(w)
                sol.add(u)
            if not moved:
                del journal[j0:]               # tentativas desfeitas: nada a registrar
                continue
        changed = [op if op >= 0 else ~op for op in journal[j0:]]
        _ball2_in_d(sol, changed, mark, st, queue, s2)


# --------------------------------------------------------------------------
# Iterated Greedy
# --------------------------------------------------------------------------
DESTROY = {"random": destroy_random, "local": destroy_local}
REBUILD = {"hc3": rebuild_hc3, "hc2": rebuild_hc2}


def initial_solution(g: Graph) -> dict:
    """HC3 + ER + busca local completa (Seção 4). Devolve solução e tempos."""
    t0 = time.perf_counter()
    d0 = remove_redundancy(g, hc3_most_constrained(g))
    t1 = time.perf_counter()
    ls = local_search(g, d0, time_limit=float("inf"))
    t2 = time.perf_counter()
    return {"solution": ls["solution"], "size_er": len(d0), "size": ls["size"],
            "t_con": t1 - t0, "t_bl": t2 - t1}


def iterated_greedy(g: Graph, D0, *, destroy: str = "local", k=4, rebuild: str = "hc3",
                    accept: str = "equal", T: float = 0.5, alpha: float = 0.0,
                    budget_factor: float = 50.0, min_iters: int = 0,
                    seed: int = 0, time_limit: float = float("inf"),
                    trace: bool = True) -> dict:
    """Executa o IG a partir do conjunto dominante D0 (já um ótimo local da BL).

    O orçamento é budget_factor · |D0| vértices destruídos no total; com k vértices
    por iteração, são cerca de budget_factor · |D0| / k iterações. Com min_iters > 0,
    a execução continua depois do orçamento até completar min_iters iterações (usado
    só no experimento complementar dos grafos densos; com 0, nada muda).
    """
    t0 = time.perf_counter()
    rng = random.Random(seed)
    sol = IGSolution(g, D0)
    if is_dense(g):
        sol.enable_bits()
    sol.pop_redundant()
    sol.redundant.clear()
    destroy_fn, rebuild_fn = DESTROY[destroy], REBUILD[rebuild]
    mark = [0] * g.n
    stamp_box = [0]
    adj = g.adj
    d1 = [len(a) + 1 for a in adj]
    s2 = [d1[v] + sum(map(d1.__getitem__, adj[v])) for v in range(g.n)]
    stats = {"rem": 0, "swap": 0, "plateau": 0, "it": 0, "accepted": 0,
             "improved": 0, "worse_accepted": 0, "changed": 0}

    best = list(sol.dlist)
    best_size = cur_size = sol.size
    trace_pts = [(0, 0, 0.0, best_size)]     # (iteração, vértices destruídos, tempo, |D*|)
    budget = max(1, int(round(budget_factor * len(D0))))
    spent = 0
    sol.journal = []
    while spent < budget or stats["it"] < min_iters:
        if time.perf_counter() - t0 > time_limit:
            break
        size = sol.size
        kk = k if isinstance(k, int) else math.ceil(k * size)
        kk = max(1, min(kk, size // 2)) if size >= 2 else 1
        spent += kk
        stats["it"] += 1
        sol.journal.clear()
        removed = destroy_fn(sol, kk, rng)
        for v in removed:
            sol.remove(v)
        rebuild_fn(sol, rng, alpha)
        sol.uncovered.clear()
        sol.pop_redundant()
        touched = {op if op >= 0 else ~op for op in sol.journal}
        restricted_local_search(sol, touched, mark, stamp_box, stats, s2)
        new = sol.size
        delta = new - cur_size
        if delta < 0 or (delta == 0 and accept != "better") or \
                (delta > 0 and accept == "rs" and rng.random() < math.exp(-delta / T)):
            stats["accepted"] += 1
            if delta > 0:
                stats["worse_accepted"] += 1
            # houve mudança efetiva no conjunto?
            net = {}
            for op in sol.journal:
                v = op if op >= 0 else ~op
                net[v] = net.get(v, 0) + (1 if op >= 0 else -1)
            if any(c != 0 for c in net.values()):
                stats["changed"] += 1
            cur_size = new
            if new < best_size:
                best_size = new
                best = list(sol.dlist)
                stats["improved"] += 1
                if trace:
                    trace_pts.append((stats["it"], spent, round(time.perf_counter() - t0, 4), new))
        else:
            sol.undo(0)
    sol.journal = None
    t_total = time.perf_counter() - t0
    return {"solution": best, "size": best_size, "time": t_total, "iterations": stats["it"],
            "budget": budget, "stats": stats, "trace": trace_pts}


def run_ig(g: Graph, seed: int = 0, init: dict | None = None, check: bool = True, **params) -> dict:
    """Solução inicial (HC3 + ER + BL) seguida do IG; verifica a solução final."""
    init = init or initial_solution(g)
    res = iterated_greedy(g, init["solution"], seed=seed, **params)
    if check:
        sol = res["solution"]
        assert len(set(sol)) == len(sol) == res["size"], "tamanho inconsistente"
        assert is_dominating(g, sol), "solução do IG inviável"
        assert res["size"] <= init["size"], "IG piorou a solução inicial"
    res["init"] = {k: v for k, v in init.items() if k != "solution"}
    return res
