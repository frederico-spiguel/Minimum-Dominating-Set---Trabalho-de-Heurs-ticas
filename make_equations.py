"""Gera as equações de exibição do relatório como PNG (mathtext, estilo LaTeX)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["mathtext.fontset"] = "cm"

EQS = {
    "eq_obj": r"$\sum_{v \in V} x_v$",
    "eq_rest": r"$\sum_{u \in N[v]} x_u \;\geq\; 1, \qquad \forall\, v \in V$",
    "eq_bin": r"$x_v \in \{0, 1\}, \qquad \forall\, v \in V$",
    "eq_gap": r"$\mathrm{gap}_i \;=\; 100 \times \dfrac{|D_i| - \mathrm{Best}}{\mathrm{Best}}$",
    "eq_bounds": r"$\left\lceil \dfrac{n}{\Delta + 1} \right\rceil \;\leq\; \gamma(G) \;\leq\; \dfrac{n}{2}$",
    "eq_greedy": r"$|D_{\mathrm{HC2}}| \;\leq\; H(\Delta + 1)\cdot\gamma(G) \;\leq\; \left(1 + \ln(\Delta + 1)\right)\cdot\gamma(G)$",
    "eq_cover": r"$\mathrm{cover}(u) \;=\; |N[u] \cap D| \;=\; \sum_{w \in N[u]} x_w$",
    "eq_guia": r"$g(D) \;=\; \left(|D|,\; h(D)\right), \qquad h(D) \;=\; \left|\{x \in V : \mathrm{cover}(x) = 1\}\right|$",
}
for name, tex in EQS.items():
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, tex, fontsize=15, color="#0b0b0b")
    fig.savefig(f"figs/{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)
print("ok")
