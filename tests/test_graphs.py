"""Unit and exhaustive tests for Module 4 (expression trees, rule DAG, conversation graph BFS/DFS)."""

from chatbot.engine import answer, load_knowledge_base
from chatbot.graphs import (
    bfs,
    build_conversation_adj,
    build_rule_dag,
    check_connectivity,
    dfs,
    eval_postorder,
    inorder,
    postorder,
    preorder,
    shortest_path,
    tree_nodes_and_edges,
)
from chatbot.logic import all_assignments, eval_tree

KB = load_knowledge_base()
KEYWORDS = KB["keywords"]
RULES = KB["rules"]


def test_parse_tree_traversals_and_postorder_eval():
    # R6: deadline AND (exam OR scholarship)
    cond = "deadline AND (exam OR scholarship)"
    assert preorder(cond) == ["∧", "deadline", "∨", "exam", "scholarship"]
    assert inorder(cond) == ["deadline", "∧", "exam", "∨", "scholarship"]
    assert postorder(cond) == ["deadline", "exam", "scholarship", "∨", "∧"]

    nodes, edges = tree_nodes_and_edges(cond)
    assert len(nodes) == 5 and len(edges) == 4  # Tree property: |E| = |V| - 1

    # Verify post-order stack evaluation matches recursive eval_tree across all 128 assignments for EVERY rule.
    for rule in RULES:
        for v in all_assignments(KEYWORDS):
            assert eval_postorder(rule["tree"], v) == eval_tree(rule["tree"], v)


def test_rule_dependency_dag():
    dag = build_rule_dag(RULES, KEYWORDS)
    assert dag["is_dag"] is True
    assert len(dag["nodes"]) == 11  # R1 and R12 merged
    assert ("R2", "R1") in dag["edges"]
    assert ("R1", "R4") in dag["edges"]
    assert ("R2", "R4") in dag["edges"]  # Full DAG includes transitive implication R2 -> R4
    assert ("R2", "R6") in dag["edges"]
    assert dag["out_degree"]["R2"] == 3  # R2 implies R1, R4, R6
    assert dag["in_degree"]["R4"] == 3   # R1, R2, R3 imply R4
    # Sum of in-degrees equals sum of out-degrees equals |E| (Handshaking Lemma for digraphs).
    assert sum(dag["in_degree"].values()) == sum(dag["out_degree"].values()) == len(dag["edges"])


def test_conversation_graph_bfs_dfs_connectivity_and_shortest_path():
    adj = build_conversation_adj(KB["conversation_graph"])
    conn = check_connectivity(adj)
    assert conn["is_connected"] is True
    assert conn["num_components"] == 1
    assert conn["isolated_nodes"] == []

    bfs_res = bfs(adj, "fee")
    assert len(bfs_res["order"]) == len(adj) == 7
    assert len(bfs_res["tree_edges"]) == len(adj) - 1 == 6  # Spanning tree theorem: |E| = |V| - 1

    dfs_order = dfs(adj, "fee")
    assert len(dfs_order) == 7 and set(dfs_order) == set(adj.keys())

    # Shortest path from scholarship to library: scholarship -> deadline -> exam -> library (length 3 edges)
    path = shortest_path(adj, "scholarship", "library")
    assert path[0] == "scholarship" and path[-1] == "library"
    assert len(path) - 1 == 3

    # Verify chatbot answer integrates conversation graph follow-ups.
    res = answer("What are the exam rules?", KB)
    followup_topics = {f["topic"] for f in res["followups"]}
    assert followup_topics.issubset(set(adj["exam"]))
