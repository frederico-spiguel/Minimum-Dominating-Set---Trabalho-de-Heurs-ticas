"""Figura do exemplo ilustrativo da Seção 3 (grafo com 9 vértices)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

EDGES = [(1, 6), (1, 8), (2, 3), (2, 8), (3, 5), (4, 7), (4, 8), (5, 8), (6, 9)]
POS = {8: (0, 0), 1: (-1.0, 0.85), 6: (-2.0, 1.25), 9: (-3.0, 0.85),
       4: (-1.0, -0.85), 7: (-2.0, -1.25), 2: (1.0, 0.85), 5: (1.0, -0.85), 3: (2.0, 0)}
BLUE = "#2a78d6"
INK = "#0b0b0b"
MUTED = "#52514e"

PANELS = [
    ("(a) Grafo G (n = 9, m = 9)", set()),
    ("(b) HC1+ER e HC2: D = {2, 4, 6, 8}  |D| = 4", {2, 4, 6, 8}),
    ("(c) HC3: D = {3, 4, 6}  |D| = 3 (ótima)", {3, 4, 6}),
]

G = nx.Graph(); G.add_nodes_from(POS); G.add_edges_from(EDGES)
fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.6), dpi=200)
for ax, (title, D) in zip(axes, PANELS):
    nx.draw_networkx_edges(G, POS, ax=ax, width=1.6, edge_color="#8a8984")
    others = [v for v in G if v not in D]
    nx.draw_networkx_nodes(G, POS, nodelist=others, ax=ax, node_color="white",
                           edgecolors=INK, linewidths=1.4, node_size=620)
    nx.draw_networkx_nodes(G, POS, nodelist=sorted(D), ax=ax, node_color=BLUE,
                           edgecolors=INK, linewidths=1.4, node_size=620)
    nx.draw_networkx_labels(G, POS, ax=ax, font_size=12, font_weight="bold",
                            labels={v: str(v) for v in G},
                            font_color=INK)
    for v in D:
        x, y = POS[v]
        ax.text(x, y, str(v), ha="center", va="center", fontsize=12,
                fontweight="bold", color="white", zorder=5)
    ax.set_title(title, fontsize=11, color=INK)
    ax.set_xlim(-3.5, 2.5); ax.set_ylim(-1.7, 1.7)
    ax.axis("off")
fig.tight_layout()
fig.savefig("figs/exemplo_grafo.png", bbox_inches="tight", facecolor="white")
print("ok")
