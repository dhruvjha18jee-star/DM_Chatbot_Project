"""Terminal CLI for the Discrete Mathematics Rule-Based FAQ Chatbot (with explain & full analyzer modes)."""

import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from chatbot.analyzer import (
    classify_all_rules,
    combinatorics_summary,
    conditional_probability,
    coverage_analysis,
    find_contradictory_rules,
    find_equivalent_rules,
    find_overlapping_rules,
    probability_table,
    rule_truth_table,
)
from chatbot.engine import (
    answer,
    fire,
    load_knowledge_base,
    resolve,
    verify_no_cycles_after_merge,
    verify_total_function,
)
from chatbot.graphs import (
    bfs,
    build_conversation_adj,
    build_rule_dag,
    check_connectivity,
    dfs,
    inorder,
    postorder,
    preorder,
    shortest_path,
)
from chatbot.logic import to_cnf, to_dnf, verify_logical_laws
from chatbot.relations import (
    build_specificity_relation,
    build_synonym_relation,
    check_equivalence_relation,
    check_partial_order,
    equivalence_classes,
    hasse_edges,
    merge_equivalent_rules,
)


def format_response(result: dict, explain: bool = False) -> str:
    """Format a chatbot answer (and optional explain-mode breakdown) for terminal display."""
    lines = []
    if explain:
        lines.append("-" * 68)
        lines.append(f"Question      : {result['question']}")
        lines.append(f"Word set W(q) : {{{', '.join(sorted(result['word_set']))}}}")
        assign_str = ", ".join(f"{k}={'T' if v else 'F'}" for k, v in result["assignment"].items())
        lines.append(f"Assignment v  : {assign_str}")
        fired_str = ", ".join(result["fired_rules"]) if result["fired_rules"] else "(none)"
        lines.append(f"Rules fired   : {fired_str}")
        winner_str = result["winner"] or "FALLBACK"
        lines.append(f"Winner        : {winner_str} ({result['reason_text']})")
        lines.append(f"Modus Ponens  : {result['modus_ponens']}")
        lines.append("-" * 68)
    lines.append(f"Bot: {result['reply']}")
    if result["followups"]:
        lines.append("Suggested follow-up questions:")
        for item in result["followups"]:
            lines.append(f"  - [{item['topic']}] {item['question']}")
    return "\n".join(lines)


def run_analyzer_report(kb: dict, rule_id: str = "R6") -> str:
    """Build the complete Discrete Mathematics Analyzer report covering Modules 1 through 4."""
    keywords, rules = kb["keywords"], kb["rules"]
    out = ["=" * 74, "DISCRETE MATHEMATICS FAQ CHATBOT — COMPLETE ANALYZER REPORT", "=" * 74]

    # Module 1
    target = next((r for r in rules if r["id"] == rule_id), rules[0])
    cols, rows = rule_truth_table(target)
    out.append(f"\n[MODULE 1] Truth Table for {target['id']}: {target['formatted']}")
    header = " | ".join(f"{c[:9]:<9}" for c in cols) + " | Result"
    out.extend([header, "-" * len(header)])
    for v, res in rows:
        vals = " | ".join(f"{('T' if v[c] else 'F'):<9}" for c in cols)
        out.append(f"{vals} | {'T' if res else 'F'}")
    out.append(f"DNF ({target['id']}): {to_dnf(target['condition'], cols)}")
    out.append(f"CNF ({target['id']}): {to_cnf(target['condition'], cols)}")
    out.append(f"Logical laws verified : {verify_logical_laws()}")
    out.append(f"Rule classifications  : {classify_all_rules(rules, keywords)}")
    out.append(f"Equivalent (redundant): {find_equivalent_rules(rules, keywords)}")
    out.append(f"Mutually exclusive    : {find_contradictory_rules(rules, keywords)}")
    out.append(f"Overlapping rule pairs: {len(find_overlapping_rules(rules, keywords))} pairs")

    # Module 2
    vocab, syn_pairs = build_synonym_relation(kb["synonym_classes"])
    eq_check = check_equivalence_relation(vocab, syn_pairs)
    classes = equivalence_classes(vocab, syn_pairs)
    reps, groups = merge_equivalent_rules(rules, keywords)
    rep_ids = [r["id"] for r in reps]
    po_pairs = build_specificity_relation(reps, keywords)
    po_check = check_partial_order(rep_ids, po_pairs)
    h_edges = hasse_edges(rep_ids, po_pairs)
    fn_info = verify_total_function(kb)
    p3_info = verify_no_cycles_after_merge(kb)
    out.append("\n[MODULE 2] Sets, Relations & Functions")
    out.append(f"Synonym equivalence check : {eq_check['is_equivalence']} ({len(classes)} classes over {len(vocab)} words)")
    out.append(f"Merged equivalent rules   : {groups}")
    out.append(f"Specificity partial order : {po_check}")
    out.append(f"Hasse diagram cover edges : {h_edges}")
    out.append(
        f"Total function Proof 1    : unique={fn_info['all_assignments_have_unique_reply']}, "
        f"injective={fn_info['is_injective']}, surjective={fn_info['is_surjective']}, "
        f"unreached={sorted(fn_info['unreached_codomain'])}"
    )
    out.append(f"Acyclic DAG Proof 3       : acyclic={p3_info['is_acyclic']}")

    # Module 3
    comb = combinatorics_summary(len(keywords), len(rules))
    cov = coverage_analysis(rules, keywords)
    ptable = probability_table(
        rules, keywords, resolve_fn=lambda v: (resolve(fire(v, kb), kb)["winner"] or {}).get("id", "FALLBACK")
    )
    cp_r1 = conditional_probability("fee AND deadline", "fee", keywords)
    out.append("\n[MODULE 3] Combinatorics & Discrete Probability (Uniform Assumption)")
    out.append(
        f"2^n = {comb['total_assignments']} | C(7,2) = {comb['combinations_C_n_k'][2]} | "
        f"P(7,3) = {comb['permutations_P_n_3']} | P(12,3) = {comb['rule_priority_P_m_3']}"
    )
    out.append(
        f"Coverage (Enum == PIE): {cov['covered_enumeration']}/{cov['total_assignments']} "
        f"({cov['coverage_probability']:.2%}), Fallback: {cov['fallback_count']}/{cov['total_assignments']} "
        f"({cov['fallback_probability']:.2%})"
    )
    out.append(f"Conditional P(R1 | fee) = {cp_r1['joint_models']}/{cp_r1['given_models']} = {cp_r1['probability']:.4f}")
    out.append("Rule | Models(Enum=Form) | P(fires) | Wins | P(wins) | Analytical Formula")
    for row in ptable:
        out.append(
            f"{row['id']:<4} | {row['models_enum']:>3} == {row['models_formula']:<10} | "
            f"{row['p_fires']:>8.4f} | {row['wins']:>4} | {row['p_wins']:>7.4f} | {row['formula']}"
        )

    # Module 4
    dag = build_rule_dag(rules, keywords)
    adj = build_conversation_adj(kb["conversation_graph"])
    conn = check_connectivity(adj)
    bfs_res = bfs(adj, "fee")
    dfs_res = dfs(adj, "fee")
    spath = shortest_path(adj, "scholarship", "library")
    out.append("\n[MODULE 4] Graph Theory, Trees & Connectivity")
    out.append(f"Parse tree ({target['id']}) Pre-order  : {' '.join(preorder(target['tree']))}")
    out.append(f"Parse tree ({target['id']}) In-order   : {' '.join(inorder(target['tree']))}")
    out.append(f"Parse tree ({target['id']}) Post-order : {' '.join(postorder(target['tree']))}")
    out.append(f"Rule DAG is_dag={dag['is_dag']}, |V|={len(dag['nodes'])}, |E|={len(dag['edges'])}")
    out.append(f"Rule DAG adjacency list: { {k: v for k, v in dag['adj_list'].items() if v} }")
    out.append(f"Conversation graph connected={conn['is_connected']}, isolated={conn['isolated_nodes']}")
    out.append(f"BFS(fee)={bfs_res['order']} | DFS(fee)={dfs_res}")
    out.append(f"BFS spanning tree edges: {bfs_res['tree_edges']}")
    out.append(f"Shortest path (scholarship -> library): {' -> '.join(spath)} (edges={len(spath)-1})")
    return "\n".join(out)


def main() -> None:
    """Entry point for the terminal chatbot CLI."""
    parser = argparse.ArgumentParser(description="Discrete Mathematics Rule-Based University FAQ Chatbot")
    parser.add_argument("--explain", action="store_true", help="Show step-by-step logic explanation")
    parser.add_argument("--question", type=str, help="Answer a single question and exit")
    parser.add_argument("--analyze", action="store_true", help="Run the full Discrete Maths analyzer report")
    parser.add_argument("--rule", type=str, default="R6", help="Rule ID for truth-table and parse-tree inspection")
    args = parser.parse_args()

    kb = load_knowledge_base()
    if args.analyze:
        print(run_analyzer_report(kb, rule_id=args.rule))
        return
    if args.question:
        print(format_response(answer(args.question, kb), explain=args.explain))
        return

    print("Discrete Mathematics FAQ Chatbot (type 'quit' to exit, 'explain' to toggle explain mode)")
    explain = args.explain
    while True:
        try:
            q = input("\nYou: ").strip()
        except EOFError:
            break
        if not q or q.lower() in ("quit", "exit"):
            break
        if q.lower() == "explain":
            explain = not explain
            print(f"Explain mode is now {'ON' if explain else 'OFF'}.")
            continue
        print(format_response(answer(q, kb), explain=explain))


if __name__ == "__main__":
    main()
