"""Figura do exemplo de movimento da busca local (Seção 4)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

EDGES = [(1, 6), (1, 8), (2, 3), (2, 8), (3, 5), (4, 7), (4, 8), (5, 8), (6, 9)]
POS = {8: (0, 0), 1: (-1.0, 0.85), 6: (-2.0, 1.25), 9: (-3.0, 0.85),
       4: (-1.0, -0.85), 7: (-2.0, -1.25), 2: (1.0, 0.85), 5: (1.0, -0.85), 3: (2.0, 0)}
BLUE, AQUA, ORANGE = "#2a78d6", "#1baf7a", "#eb6834"
INK = "#0b0b0b"

PANELS = [
    ("(a) Solução inicial: D = {2, 4, 6, 8},  |D| = 4", {2: BLUE, 4: BLUE, 6: BLUE, 8: BLUE}, None),
    ("(b) Troca (1,1): sai 2, entra 3  →  8 fica redundante",
     {3: AQUA, 4: BLUE, 6: BLUE, 8: ORANGE}, None),
    ("(c) Após a ER: D = {3, 4, 6},  |D| = 3 (ótima)", {3: BLUE, 4: BLUE, 6: BLUE}, None),
]

G = nx.Graph()
G.add_nodes_from(POS)
G.add_edges_from(EDGES)
fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.7), dpi=200)
for ax, (title, colors, _) in zip(axes, PANELS):
    nx.draw_networkx_edges(G, POS, ax=ax, width=1.6, edge_color="#8a8984")
    others = [v for v in G if v not in colors]
    nx.draw_networkx_nodes(G, POS, nodelist=others, ax=ax, node_color="white",
                           edgecolors=INK, linewidths=1.4, node_size=620)
    for v, c in colors.items():
        nx.draw_networkx_nodes(G, POS, nodelist=[v], ax=ax, node_color=c,
                               edgecolors=INK, linewidths=1.4, node_size=620)
    for v in G:
        x, y = POS[v]
        ax.text(x, y, str(v), ha="center", va="center", fontsize=12, fontweight="bold",
                color="white" if v in colors else INK, zorder=5)
    ax.set_title(title, fontsize=10.5, color=INK)
    ax.set_xlim(-3.5, 2.5)
    ax.set_ylim(-1.75, 1.75)
    ax.axis("off")
fig.tight_layout()
fig.savefig("figs/exemplo_busca_local.png", bbox_inches="tight", facecolor="white")
print("ok")
