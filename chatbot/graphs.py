"""Module 4: Expression-tree traversals, rule-dependency DAG, and conversation-graph BFS/DFS."""

from collections import deque

from chatbot.logic import SYMBOLS, parse
from chatbot.relations import build_specificity_relation, merge_equivalent_rules


def _label(node: dict) -> str:
    """Return the display symbol or atom name for an expression-tree node."""
    return node["name"] if node["op"] == "ATOM" else SYMBOLS[node["op"]]


def preorder(expr) -> list[str]:
    """Perform pre-order (Root, Left, Right) traversal of an expression tree."""
    n = parse(expr) if isinstance(expr, str) else expr
    if n["op"] == "ATOM":
        return [_label(n)]
    if n["op"] == "NOT":
        return [_label(n)] + preorder(n["child"])
    return [_label(n)] + preorder(n["left"]) + preorder(n["right"])


def inorder(expr) -> list[str]:
    """Perform in-order (Left, Root, Right) traversal of an expression tree."""
    n = parse(expr) if isinstance(expr, str) else expr
    if n["op"] == "ATOM":
        return [_label(n)]
    if n["op"] == "NOT":
        return [_label(n)] + inorder(n["child"])
    return inorder(n["left"]) + [_label(n)] + inorder(n["right"])


def postorder(expr) -> list[str]:
    """Perform post-order (Left, Right, Root) traversal used for bottom-up evaluation."""
    n = parse(expr) if isinstance(expr, str) else expr
    if n["op"] == "ATOM":
        return [_label(n)]
    if n["op"] == "NOT":
        return postorder(n["child"]) + [_label(n)]
    return postorder(n["left"]) + postorder(n["right"]) + [_label(n)]


def eval_postorder(expr, assignment: dict[str, bool]) -> bool:
    """Evaluate a propositional formula via a stack over its post-order tree traversal."""
    stack = []
    for tok in postorder(expr):
        if tok == "¬":
            stack.append(not stack.pop())
        elif tok in ("∧", "∨", "→", "↔"):
            r, l = stack.pop(), stack.pop()
            ops = {"∧": l and r, "∨": l or r, "→": (not l) or r, "↔": l == r}
            stack.append(ops[tok])
        else:
            stack.append(bool(assignment[tok]))
    return stack[0]


def tree_nodes_and_edges(expr) -> tuple[list[tuple[int, str]], list[tuple[int, int]]]:
    """Extract indexed nodes and parent-child edges from an expression tree for visualization."""
    root = parse(expr) if isinstance(expr, str) else expr
    nodes, edges = [], []

    def visit(node) -> int:
        idx = len(nodes)
        nodes.append((idx, _label(node)))
        if node["op"] == "NOT":
            edges.append((idx, visit(node["child"])))
        elif node["op"] != "ATOM":
            edges.append((idx, visit(node["left"])))
            edges.append((idx, visit(node["right"])))
        return idx

    visit(root)
    return nodes, edges


def build_rule_dag(rules: list[dict], keywords: list[str]) -> dict:
    """Build the rule-dependency DAG (edge Rj -> Rk when Aj ⇒ Ak) with adjacency list, matrix, and degrees."""
    reps, groups = merge_equivalent_rules(rules, keywords)
    nodes = [r["id"] for r in reps]
    edges = sorted((u, v) for (u, v) in build_specificity_relation(reps, keywords) if u != v)
    adj_list, in_deg, out_deg = {u: [] for u in nodes}, {u: 0 for u in nodes}, {u: 0 for u in nodes}
    idx = {u: i for i, u in enumerate(nodes)}
    matrix = [[0] * len(nodes) for _ in nodes]
    for u, v in edges:
        adj_list[u].append(v)
        out_deg[u] += 1
        in_deg[v] += 1
        matrix[idx[u]][idx[v]] = 1

    # Kahn's topological sort verifies acyclicity (DAG).
    rem = dict(in_deg)
    q, topo = deque([u for u in nodes if rem[u] == 0]), []
    while q:
        curr = q.popleft()
        topo.append(curr)
        for nxt in adj_list[curr]:
            rem[nxt] -= 1
            if rem[nxt] == 0:
                q.append(nxt)
    return {
        "nodes": nodes, "merged_groups": groups, "edges": edges, "adj_list": adj_list,
        "adj_matrix": matrix, "in_degree": in_deg, "out_degree": out_deg,
        "is_dag": len(topo) == len(nodes), "topological_order": topo,
    }


def build_conversation_adj(conv_graph: dict) -> dict[str, list[str]]:
    """Build the undirected adjacency list for the topic conversation graph."""
    adj = {node: set() for node in conv_graph["nodes"]}
    for u, v in conv_graph["edges"]:
        adj[u].add(v)
        adj[v].add(u)
    return {node: sorted(nbrs) for node, nbrs in adj.items()}


def bfs(adj: dict[str, list[str]], start: str) -> dict:
    """Run Breadth-First Search (BFS) from start, returning visit order, parents, and spanning-tree edges."""
    visited, order, parent, tree_edges, q = {start}, [], {start: None}, [], deque([start])
    while q:
        curr = q.popleft()
        order.append(curr)
        for nbr in adj[curr]:
            if nbr not in visited:
                visited.add(nbr)
                parent[nbr] = curr
                tree_edges.append((curr, nbr))
                q.append(nbr)
    return {"order": order, "parent": parent, "tree_edges": tree_edges}


def dfs(adj: dict[str, list[str]], start: str) -> list[str]:
    """Run Depth-First Search (DFS) from start and return the traversal order."""
    visited, order = set(), []

    def explore(node: str) -> None:
        visited.add(node)
        order.append(node)
        for nbr in adj[node]:
            if nbr not in visited:
                explore(nbr)

    explore(start)
    return order


def check_connectivity(adj: dict[str, list[str]]) -> dict:
    """Determine graph connectivity, connected components, and isolated vertices via BFS."""
    seen, components = set(), []
    for node in sorted(adj):
        if node not in seen:
            comp = bfs(adj, node)["order"]
            components.append(comp)
            seen.update(comp)
    isolated = [node for node, nbrs in adj.items() if not nbrs]
    return {"is_connected": len(components) == 1, "num_components": len(components), "components": components, "isolated_nodes": isolated}


def shortest_path(adj: dict[str, list[str]], start: str, goal: str) -> list[str]:
    """Find a shortest unweighted path between two topics using BFS parent pointers."""
    parent = bfs(adj, start)["parent"]
    if goal not in parent:
        return []
    path, curr = [], goal
    while curr is not None:
        path.append(curr)
        curr = parent[curr]
    return list(reversed(path))
