"""Matplotlib and NetworkX diagram generators used by the Streamlit UI, report, and study deck."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import networkx as nx

from chatbot.analyzer import venn3_counts
from chatbot.graphs import (
    bfs,
    build_conversation_adj,
    inorder,
    postorder,
    preorder,
    shortest_path,
    tree_nodes_and_edges,
)
from chatbot.relations import build_specificity_relation, hasse_edges, merge_equivalent_rules


def draw_venn_diagram(kb: dict):
    """Draw a 3-set Venn diagram of satisfying assignments for R4 (fee), R6, and R8 (exam)."""
    cond_a, label_a = "fee", "R4: fee\n(64 models)"
    cond_b, label_b = "deadline AND (exam OR scholarship)", "R6: deadline ∧ (exam ∨ scholarship)\n(48 models)"
    cond_c, label_c = "exam", "R8: exam\n(64 models)"
    counts = venn3_counts(cond_a, cond_b, cond_c, kb["keywords"])

    fig, ax = plt.subplots(figsize=(8.4, 6.2), dpi=180)
    ax.set_xlim(-2.6, 2.6)
    ax.set_ylim(-2.15, 2.25)
    ax.set_aspect("equal")
    ax.axis("off")

    # Universe box representing all 2^7 = 128 truth assignments.
    rect = patches.FancyBboxPatch((-2.45, -1.98), 4.9, 3.95, boxstyle="round,pad=0.06",
                                  facecolor="#F8FAFC", edgecolor="#334155", linewidth=1.8)
    ax.add_patch(rect)
    ax.text(-2.32, 1.78, "Universe U = {T, F}⁷  (|U| = 2⁷ = 128 assignments)",
            fontsize=10.5, fontweight="bold", color="#1E293B")

    circles = [
        ((-0.65, 0.25), 1.05, "#3B82F6", 0.26, "#1D4ED8"),
        ((0.65, 0.25), 1.05, "#10B981", 0.26, "#047857"),
        ((0.0, -0.68), 1.05, "#F59E0B", 0.26, "#B45309"),
    ]
    for center, radius, fc, alpha, ec in circles:
        ax.add_patch(patches.Circle(center, radius, facecolor=fc, alpha=alpha, edgecolor=ec, linewidth=2.2))

    # Set titles outside circles.
    ax.text(-1.45, 1.44, label_a, ha="center", va="center", fontsize=9.8, fontweight="bold", color="#1E3A8A")
    ax.text(1.30, 1.44, label_b, ha="center", va="center", fontsize=9.4, fontweight="bold", color="#065F46")
    ax.text(0.0, -1.86, label_c, ha="center", va="center", fontsize=9.8, fontweight="bold", color="#92400E")

    # Exact region counts computed from all 128 assignments.
    positions = {
        "100": (-1.05, 0.45),
        "010": (1.05, 0.45),
        "001": (0.0, -1.18),
        "110": (0.0, 0.56),
        "101": (-0.58, -0.42),
        "011": (0.58, -0.42),
        "111": (0.0, -0.08),
    }
    for key, (x, y) in positions.items():
        ax.text(x, y, str(counts[key]), ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0F172A")

    ax.text(1.62, -1.62, f"Outside all three:\n{counts['000']}", ha="center", va="center",
            fontsize=10, fontweight="bold", color="#334155",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#E2E8F0", edgecolor="#64748B"))

    union_sz = 128 - counts["000"]
    ax.set_title(
        f"Venn Diagram of Satisfying Truth Assignments  (|R4 ∪ R6 ∪ R8| = {union_sz}, Outside = {counts['000']})",
        fontsize=12, fontweight="bold", color="#0F172A", pad=10,
    )
    fig.tight_layout()
    return fig


def draw_hasse_diagram(kb: dict):
    """Draw the Hasse diagram of the specificity partial order (Aj ⇒ Ak) after merging equivalent rules."""
    reps, groups = merge_equivalent_rules(kb["rules"], kb["keywords"])
    rep_ids = [r["id"] for r in reps]
    pairs = build_specificity_relation(reps, kb["keywords"])
    covers = hasse_edges(rep_ids, pairs)

    # Compute bottom-up levels: most specific rules at bottom, general rules at top.
    G = nx.DiGraph()
    G.add_nodes_from(rep_ids)
    G.add_edges_from(covers)

    # Assign clean pedagogical coordinates so nothing overlaps.
    cond_map = {r["id"]: r["formatted"] for r in reps}
    level_nodes = {
        2: ["R4", "R6", "R8"],
        1: ["R1", "R3", "R5", "R7"],
        0: ["R2", "R9", "R10", "R11"],
    }
    # Custom readable x-positions so zero edge crosses any node box.
    pos = {
        "R2": (0.35, 0.0),
        "R1": (1.05, 1.25),
        "R3": (2.55, 1.25),
        "R6": (-0.15, 2.5),
        "R4": (1.75, 2.5),
        "R5": (3.95, 1.25),
        "R7": (5.25, 1.25),
        "R8": (4.6, 2.5),
        "R9": (2.25, 0.0),
        "R10": (3.7, 0.0),
        "R11": (5.15, 0.0),
    }

    fig, ax = plt.subplots(figsize=(10.8, 5.8), dpi=180)
    ax.axis("off")

    # Draw Hasse cover edges (upward from more specific to more general).
    for u, v in covers:
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        ax.annotate(
            "", xy=(x2, y2 - 0.25), xytext=(x1, y1 + 0.25),
            arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55", color="#1E40AF", lw=2.3),
            zorder=2,
        )

    # Show the omitted transitive shortcut R2 -> R4 as a clean curved dashed guide.
    x1, y1 = pos["R2"]
    x2, y2 = pos["R4"]
    ax.annotate(
        "", xy=(x2 - 0.12, y2 - 0.25), xytext=(x1 + 0.30, y1 + 0.24),
        arrowprops=dict(arrowstyle="->", color="#64748B", lw=1.6, linestyle="--", connectionstyle="arc3,rad=-0.22"),
        zorder=2,
    )
    ax.text(1.78, 1.72, "transitive (omitted\nin Hasse): R2 ⇒ R4", fontsize=7.9, color="#475569", ha="center", style="italic",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85), zorder=5)

    # Draw node cards with rule IDs and compact logical formulas.
    short_formula = {
        "R1": "fee ∧ deadline\n[merged: R1 ≡ R12]",
        "R2": "fee ∧ deadline ∧ schol.",
        "R3": "fee ∧ ¬deadline",
        "R4": "fee",
        "R5": "exam ∧ timetable",
        "R6": "deadline ∧ (exam ∨ schol.)",
        "R7": "exam ∧ ¬timetable",
        "R8": "exam",
        "R9": "hostel ∧ ¬fee",
        "R10": "scholarship ∧ ¬deadline",
        "R11": "library ∧ (time. ∨ exam)",
    }
    for rid in rep_ids:
        x, y = pos[rid]
        is_merged = len(groups[rid]) > 1
        fc = "#FEF3C7" if is_merged else ("#DBEAFE" if G.degree(rid) > 0 else "#F1F5F9")
        ec = "#D97706" if is_merged else ("#1D4ED8" if G.degree(rid) > 0 else "#64748B")
        box = patches.FancyBboxPatch((x - 0.58, y - 0.23), 1.16, 0.46, boxstyle="round,pad=0.05",
                                     facecolor=fc, edgecolor=ec, linewidth=2.0, zorder=4)
        ax.add_patch(box)
        ax.text(x, y + 0.08, rid, ha="center", va="center", fontsize=10.5, fontweight="bold", color="#0F172A", zorder=5)
        ax.text(x, y - 0.09, short_formula[rid], ha="center", va="center", fontsize=7.5, color="#334155", zorder=5)

    ax.set_xlim(-0.92, 6.0)
    ax.set_ylim(-0.55, 3.05)
    ax.set_title(
        "Hasse Diagram of Rule Specificity Partial Order (More Specific at Bottom ⇒ More General at Top)",
        fontsize=12, fontweight="bold", color="#0F172A", pad=10,
    )
    fig.text(
        0.5, 0.02,
        "Blue nodes: connected by specificity implications | Amber node: equivalent pair [R1, R12] merged for antisymmetry | Grey nodes: incomparable standalone rules",
        ha="center", fontsize=8.8, color="#475569",
    )
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    return fig


def draw_parse_tree(rule: dict):
    """Draw the propositional expression (parse) tree for a rule along with its three traversals."""
    nodes, edges = tree_nodes_and_edges(rule["tree"])
    G = nx.DiGraph()
    for idx, lbl in nodes:
        G.add_node(idx, label=lbl)
    G.add_edges_from(edges)

    # Recursive binary-tree layout (clean top-down spacing).
    pos = {}
    children = {idx: [v for u, v in edges if u == idx] for idx, _ in nodes}

    def place(idx: int, x: float, y: float, dx: float):
        pos[idx] = (x, y)
        ch = children[idx]
        if len(ch) == 1:
            place(ch[0], x, y - 1.0, dx * 0.6)
        elif len(ch) == 2:
            place(ch[0], x - dx, y - 1.0, dx * 0.55)
            place(ch[1], x + dx, y - 1.0, dx * 0.55)

    place(0, 0.0, 0.0, 1.4)

    fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=180)
    ax.axis("off")

    for u, v in edges:
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        ax.plot([x1, x2], [y1, y2], color="#475569", lw=2.3, zorder=1)

    for idx, lbl in nodes:
        x, y = pos[idx]
        is_op = lbl in ("¬", "∧", "∨", "→", "↔")
        fc = "#1D4ED8" if is_op else "#ECFDF5"
        ec = "#1E3A8A" if is_op else "#059669"
        tc = "#FFFFFF" if is_op else "#064E3B"
        if is_op:
            ax.add_patch(patches.Circle((x, y), 0.24, facecolor=fc, edgecolor=ec, lw=2.2, zorder=3))
            ax.text(x, y, lbl, ha="center", va="center", fontsize=16, fontweight="bold", color=tc, zorder=4)
        else:
            box = patches.FancyBboxPatch((x - 0.52, y - 0.17), 1.04, 0.34, boxstyle="round,pad=0.05",
                                         facecolor=fc, edgecolor=ec, lw=2.0, zorder=3)
            ax.add_patch(box)
            ax.text(x, y, lbl, ha="center", va="center", fontsize=11, fontweight="bold", color=tc, zorder=4)

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - 0.9, max(xs) + 0.9)
    ax.set_ylim(min(ys) - 0.85, max(ys) + 0.55)

    pre = "  ".join(preorder(rule["tree"]))
    ino = "  ".join(inorder(rule["tree"]))
    post = "  ".join(postorder(rule["tree"]))
    ax.set_title(
        f"Expression (Parse) Tree for {rule['id']}: {rule['formatted']}   (|V| = {len(nodes)}, |E| = {len(edges)} = |V| - 1)",
        fontsize=11.8, fontweight="bold", color="#0F172A", pad=10,
    )
    traversal_box = (
        f"Pre-order  (Root, L, R):  {pre}\n"
        f"In-order   (L, Root, R):  {ino}\n"
        f"Post-order (L, R, Root):  {post}   ← used by stack evaluator"
    )
    fig.text(
        0.5, 0.04, traversal_box, ha="center", va="bottom", multialignment="left", fontsize=9.8, family="DejaVu Sans Mono",
        color="#0F172A", bbox=dict(boxstyle="round,pad=0.5", facecolor="#F8FAFC", edgecolor="#CBD5E1"),
    )
    fig.tight_layout(rect=[0, 0.17, 1, 1])
    return fig


def draw_conversation_graph(kb: dict, bfs_root: str = "fee", path_start: str = "scholarship", path_goal: str = "library"):
    """Draw the topic conversation graph highlighting the BFS spanning tree and a shortest path."""
    adj = build_conversation_adj(kb["conversation_graph"])
    bfs_res = bfs(adj, bfs_root)
    sp = shortest_path(adj, path_start, path_goal)

    G = nx.Graph()
    for node, nbrs in adj.items():
        G.add_node(node)
        for nbr in nbrs:
            G.add_edge(node, nbr)

    # Clean fixed geometric positions for zero label overlap.
    pos = {
        "scholarship": (-1.6, 0.75),
        "fee": (-0.6, 1.15),
        "deadline": (-0.35, 0.05),
        "hostel": (0.85, 1.15),
        "exam": (0.75, -0.35),
        "timetable": (1.75, 0.65),
        "library": (1.85, -0.55),
    }

    tree_set = {tuple(sorted(e)) for e in bfs_res["tree_edges"]}
    sp_edges = {tuple(sorted((sp[i], sp[i + 1]))) for i in range(len(sp) - 1)}

    fig, ax = plt.subplots(figsize=(9.8, 5.8), dpi=180)
    ax.axis("off")

    for u, v in G.edges():
        key = tuple(sorted((u, v)))
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        if key in sp_edges:
            ax.plot([x1, x2], [y1, y2], color="#DC2626", lw=4.2, zorder=3)
        elif key in tree_set:
            ax.plot([x1, x2], [y1, y2], color="#2563EB", lw=2.8, zorder=2)
        else:
            ax.plot([x1, x2], [y1, y2], color="#94A3B8", lw=1.8, ls="--", zorder=1)

    for node, (x, y) in pos.items():
        in_sp = node in sp
        is_root = node == bfs_root
        fc = "#FEE2E2" if in_sp else ("#DBEAFE" if is_root else "#F1F5F9")
        ec = "#DC2626" if in_sp else ("#1D4ED8" if is_root else "#475569")
        box = patches.FancyBboxPatch((x - 0.36, y - 0.16), 0.72, 0.32, boxstyle="round,pad=0.05",
                                     facecolor=fc, edgecolor=ec, lw=2.2, zorder=4)
        ax.add_patch(box)
        ax.text(x, y + 0.02, node, ha="center", va="center", fontsize=10.5, fontweight="bold", color="#0F172A", zorder=5)
        ax.text(x, y - 0.10, f"deg={len(adj[node])}", ha="center", va="center", fontsize=7.8, color="#475569", zorder=5)

    # Legend
    legend_handles = [
        plt.Line2D([0], [0], color="#DC2626", lw=4.0, label=f"Shortest path: {' → '.join(sp)} ({len(sp)-1} edges)"),
        plt.Line2D([0], [0], color="#2563EB", lw=2.8, label=f"BFS spanning tree from '{bfs_root}' ({len(tree_set)} edges = |V|-1)"),
        plt.Line2D([0], [0], color="#94A3B8", lw=1.8, ls="--", label="Non-tree cycle edges in conversation graph"),
    ]
    ax.legend(handles=legend_handles, loc="lower left", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9)
    ax.set_xlim(-2.2, 2.45)
    ax.set_ylim(-1.15, 1.55)
    ax.set_title(
        f"Topic Conversation Graph  (|V| = {len(adj)}, |E| = {G.number_of_edges()}, Connected = True, Isolated = 0)",
        fontsize=12, fontweight="bold", color="#0F172A", pad=10,
    )
    fig.tight_layout()
    return fig


def draw_architecture_diagram():
    """Draw the composed function pipeline f = resolve ∘ fire ∘ evaluate ∘ preprocess."""
    fig, ax = plt.subplots(figsize=(11.2, 3.6), dpi=180)
    ax.axis("off")

    stages = [
        ("1. preprocess(q)", "Module 2: Sets &\nSynonym Classes", "q → W(q) ⊆ V\n(canonical words)", "#DBEAFE", "#1D4ED8"),
        ("2. evaluate(W(q))", "Module 1 & 2:\nPredicates", "contains(q, k) ≡ ∃w∈W(q)\n→ v : K → {T, F}", "#DCFCE7", "#15803D"),
        ("3. fire(v)", "Module 1 & 4:\nParse Trees + MP", "Post-order tree eval\nAj true ⇒ fire Rj", "#FEF3C7", "#B45309"),
        ("4. resolve(fired)", "Module 2 & 4:\nPoset & Priority", "Specificity (Aj ⇒ Ak)\ntie-break → Reply", "#FCE7F3", "#BE185D"),
        ("5. followups(topic)", "Module 4:\nConversation Graph", "Adjacent topic edges\n→ 2–3 suggestions", "#EDE9FE", "#6D28D9"),
    ]
    xs = [0.2, 2.45, 4.7, 6.95, 9.2]
    for i, (title, mod, desc, fc, ec) in enumerate(stages):
        x = xs[i]
        box = patches.FancyBboxPatch((x, 0.55), 1.9, 2.1, boxstyle="round,pad=0.08", facecolor=fc, edgecolor=ec, lw=2.2)
        ax.add_patch(box)
        ax.text(x + 0.95, 2.32, title, ha="center", va="center", fontsize=10.2, fontweight="bold", color="#0F172A")
        ax.text(x + 0.95, 1.72, mod, ha="center", va="center", fontsize=8.6, fontweight="bold", color=ec)
        ax.text(x + 0.95, 1.02, desc, ha="center", va="center", fontsize=8.4, color="#334155")
        if i < len(stages) - 1:
            ax.annotate("", xy=(xs[i + 1] - 0.04, 1.6), xytext=(x + 1.94, 1.6),
                        arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.5", color="#334155", lw=2.2))

    ax.set_xlim(-0.1, 11.4)
    ax.set_ylim(0.15, 3.2)
    ax.set_title(
        "System Architecture as Function Composition:  f = resolve ∘ fire ∘ evaluate ∘ preprocess",
        fontsize=12.5, fontweight="bold", color="#0F172A", pad=8,
    )
    fig.tight_layout()
    return fig
