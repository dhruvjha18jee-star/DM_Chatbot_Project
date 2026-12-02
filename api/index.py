"""Single Vercel Python WSGI entrypoint serving the FAQ Chatbot UI and live Discrete Maths APIs."""

import json
import sys
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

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
    venn3_counts,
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
    tree_nodes_and_edges,
)
from chatbot.logic import (
    atoms_in_tree,
    eval_tree,
    rule_variants,
    to_cnf,
    to_dnf,
    verify_logical_laws,
    verify_structural_induction,
)
from chatbot.preprocess import build_synonym_map, set_operations
from chatbot.relations import (
    analyze_function,
    build_specificity_relation,
    build_synonym_relation,
    check_equivalence_relation,
    check_partial_order,
    equivalence_classes,
    hasse_edges,
    merge_equivalent_rules,
)

KB = load_knowledge_base()
_INDEX_PATH = ROOT / "public" / "index.html"
INDEX_HTML = _INDEX_PATH.read_bytes() if _INDEX_PATH.exists() else b"<h1>Discrete Mathematics FAQ Chatbot API</h1>"
_LOGO_PATH = ROOT / "public" / "logo.png"
LOGO_BYTES = _LOGO_PATH.read_bytes() if _LOGO_PATH.exists() else b""


def build_chat_payload(question: str) -> dict:
    """Run the composed chatbot function f = resolve ∘ fire ∘ evaluate ∘ preprocess and return JSON data."""
    res = answer(question, KB)
    winner = res["winner_rule"]
    rule_evals = [
        {
            "id": r["id"],
            "name": r["name"],
            "condition": r["condition"],
            "formatted": r["formatted"],
            "priority": r["priority"],
            "topic": r["topic"],
            "fired": r["id"] in res["fired_rules"],
            "is_winner": r["id"] == res["winner"],
        }
        for r in KB["rules"]
    ]
    return {
        "question": res["question"],
        "keywords": KB["keywords"],
        "word_set": sorted(res["word_set"]),
        "assignment": res["assignment"],
        "fired_rules": res["fired_rules"],
        "winner": res["winner"],
        "winner_rule": (
            {
                "id": winner["id"],
                "name": winner["name"],
                "condition": winner["condition"],
                "formatted": winner["formatted"],
                "priority": winner["priority"],
                "topic": winner["topic"],
            }
            if winner
            else None
        ),
        "reason": res["reason"],
        "reason_text": res["reason_text"],
        "modus_ponens": res["modus_ponens"],
        "reply": res["reply"],
        "followups": res["followups"],
        "rule_evaluations": rule_evals,
    }


DEFAULT_VENN_TRIOS = {
    "R1": ("R1", "R12", "R4"),
    "R2": ("R2", "R1", "R6"),
    "R3": ("R3", "R1", "R4"),
    "R4": ("R4", "R6", "R8"),
    "R5": ("R5", "R7", "R8"),
    "R6": ("R4", "R6", "R8"),
    "R7": ("R5", "R7", "R8"),
    "R8": ("R4", "R6", "R8"),
    "R9": ("R9", "R4", "R6"),
    "R10": ("R10", "R6", "R4"),
    "R11": ("R11", "R8", "R5"),
    "R12": ("R1", "R12", "R4"),
}


def _eval_tree_nodes(root: dict, assignment: dict[str, bool]) -> dict[str, bool]:
    """Evaluate every sub-expression node in pre-order index order matching tree_nodes_and_edges."""
    vals = {}
    counter = [0]

    def visit(node: dict) -> bool:
        idx = counter[0]
        counter[0] += 1
        op = node["op"]
        if op == "ATOM":
            res = bool(assignment[node["name"]])
        elif op == "NOT":
            res = not visit(node["child"])
        else:
            left = visit(node["left"])
            right = visit(node["right"])
            if op == "AND":
                res = left and right
            elif op == "OR":
                res = left or right
            elif op == "IMPLIES":
                res = (not left) or right
            elif op == "IFF":
                res = left == right
            else:
                raise ValueError(f"Unknown op: {op}")
        vals[str(idx)] = res
        return res

    visit(root)
    return vals


def build_analyzer_payload(
    rule_id: str = "R6",
    question: str | None = None,
    venn_rules: tuple[str, str, str] | None = None,
    bfs_root: str | None = None,
    sp_from: str | None = None,
    sp_to: str | None = None,
) -> dict:
    """Compute all live Modules 1-4 Discrete Mathematics analyses for the selected rule, query, and KB."""
    keywords = KB["keywords"]
    rules = KB["rules"]
    rule_by_id = {r["id"]: r for r in rules}
    active_query = build_chat_payload(question) if (question and question.strip()) else None
    active_assign = active_query["assignment"] if active_query else None
    target = rule_by_id.get(rule_id, rules[5])

    cols, rows = rule_truth_table(target)
    tt_rows = [{"assignment": v, "result": res} for v, res in rows]
    true_rows = sum(1 for _, res in rows if res)
    scale_factor = 2 ** (len(keywords) - len(cols))
    tt_summary = {
        "atom_count": len(cols),
        "row_count": len(tt_rows),
        "true_rows": true_rows,
        "false_rows": len(tt_rows) - true_rows,
        "scale_factor": scale_factor,
        "full_models": true_rows * scale_factor,
        "full_total": 2 ** len(keywords),
    }

    eq_pairs = find_equivalent_rules(rules, keywords)
    contra_pairs = find_contradictory_rules(rules, keywords)
    overlaps = find_overlapping_rules(rules, keywords)
    sel_id = target["id"]
    selected_rule_relations = {
        "equivalent_to": [b if a == sel_id else a for a, b in eq_pairs if sel_id in (a, b)],
        "contradictory_with": [b if a == sel_id else a for a, b in contra_pairs if sel_id in (a, b)],
        "overlapping_with": [
            {"id": (b if a == sel_id else a), "shared_models": cnt}
            for a, b, cnt in overlaps
            if sel_id in (a, b)
        ],
    }

    p1 = verify_total_function(KB)
    p2_ok = all(verify_structural_induction(r["condition"], keywords) for r in rules)
    p3 = verify_no_cycles_after_merge(KB)

    vocab, syn_pairs = build_synonym_relation(KB["synonym_classes"])
    syn_eq = check_equivalence_relation(vocab, syn_pairs)
    syn_classes = [sorted(c) for c in equivalence_classes(vocab, syn_pairs)]
    syn_fn = analyze_function(build_synonym_map(KB["synonym_classes"]), set(keywords))
    raw_po = check_partial_order([r["id"] for r in rules], build_specificity_relation(rules, keywords))
    reps, merged_groups = merge_equivalent_rules(rules, keywords)
    rep_ids = [r["id"] for r in reps]
    po_pairs = build_specificity_relation(reps, keywords)
    po_check = check_partial_order(rep_ids, po_pairs)
    h_edges = hasse_edges(rep_ids, po_pairs)
    s_ops = set_operations({"fee", "deadline"}, {"deadline", "exam"}, set(keywords))

    # Dynamic 3-set Venn diagram (defaults to pedagogical trio for selected rule; R6 -> R4, R6, R8).
    if venn_rules and len(venn_rules) == 3 and all(rid in rule_by_id for rid in venn_rules):
        v_ids = tuple(venn_rules)
    else:
        v_ids = DEFAULT_VENN_TRIOS.get(sel_id, ("R4", "R6", "R8"))
    va, vb, vc = rule_by_id[v_ids[0]], rule_by_id[v_ids[1]], rule_by_id[v_ids[2]]
    venn_counts = venn3_counts(va["condition"], vb["condition"], vc["condition"], keywords)
    venn_rule_meta = [
        {
            "id": r["id"],
            "name": r["name"],
            "formatted": r["formatted"],
            "models": sum(v for k, v in venn_counts.items() if k[idx] == "1"),
        }
        for idx, r in enumerate((va, vb, vc))
    ]
    venn_active_region = (
        f"{int(eval_tree(va['tree'], active_assign))}{int(eval_tree(vb['tree'], active_assign))}{int(eval_tree(vc['tree'], active_assign))}"
        if active_assign
        else None
    )

    # Dynamic Set Operations comparing active query keywords (or sample A) against selected rule's atoms.
    set_a = sorted(k for k in keywords if active_assign[k]) if active_assign else ["deadline", "fee"]
    set_b = atoms_in_tree(target["tree"])
    live_ops = set_operations(set(set_a), set(set_b), set(keywords))

    comb = combinatorics_summary(len(keywords), len(rules))
    cov = coverage_analysis(rules, keywords)
    ptable = probability_table(
        rules, keywords,
        resolve_fn=lambda v: (resolve(fire(v, KB), KB)["winner"] or {}).get("id", "FALLBACK"),
    )
    cond_probs = [
        {"event": name, **conditional_probability(a_c, b_c, keywords)}
        for name, a_c, b_c in [
            ("P(R1 | fee)", "fee AND deadline", "fee"),
            ("P(R2 | fee)", "fee AND deadline AND scholarship", "fee"),
            ("P(R6 | deadline)", "deadline AND (exam OR scholarship)", "deadline"),
            ("P(R11 | library)", "library AND (timetable OR exam)", "library"),
        ]
    ]
    selected_cond_probs = [
        {"event": f"P({sel_id} | {atom})", **conditional_probability(target["condition"], atom, keywords)}
        for atom in cols
    ]

    t_nodes, t_edges = tree_nodes_and_edges(target["tree"])
    node_values = _eval_tree_nodes(target["tree"], active_assign) if active_assign else None
    dag = build_rule_dag(rules, keywords)
    conv_adj = build_conversation_adj(KB["conversation_graph"])
    conn = check_connectivity(conv_adj)
    bfs_fee = bfs(conv_adj, "fee")
    dfs_fee = dfs(conv_adj, "fee")
    sp_sch_lib = shortest_path(conv_adj, "scholarship", "library")

    valid_topics = set(conv_adj.keys())
    active_topic = active_query["winner_rule"]["topic"] if (active_query and active_query["winner_rule"]) else None
    eff_bfs_root = bfs_root if (bfs_root in valid_topics) else target["topic"]
    bfs_dyn = bfs(conv_adj, eff_bfs_root)
    dfs_dyn = dfs(conv_adj, eff_bfs_root)
    eff_sp_from = sp_from if (sp_from in valid_topics) else eff_bfs_root
    if sp_to in valid_topics:
        eff_sp_to = sp_to
    else:
        sp_bfs_order = bfs(conv_adj, eff_sp_from)["order"]
        eff_sp_to = sp_bfs_order[-1]
    dyn_sp = shortest_path(conv_adj, eff_sp_from, eff_sp_to)

    return {
        "keywords": keywords,
        "rules": [
            {"id": r["id"], "name": r["name"], "condition": r["condition"], "formatted": r["formatted"], "priority": r["priority"], "topic": r["topic"]}
            for r in rules
        ],
        "selected_rule": {
            "id": target["id"], "name": target["name"], "condition": target["condition"], "formatted": target["formatted"], "topic": target["topic"],
        },
        "active_query": active_query,
        "module1": {
            "truth_table_cols": cols,
            "truth_table_rows": tt_rows,
            "truth_table_summary": tt_summary,
            "classification": classify_all_rules(rules, keywords)[target["id"]],
            "all_classifications": classify_all_rules(rules, keywords),
            "dnf": to_dnf(target["condition"], cols),
            "cnf": to_cnf(target["condition"], cols),
            "variants": rule_variants(target["condition"], f"Reply_{target['id']}"),
            "logical_laws": verify_logical_laws(),
            "equivalent_rules": eq_pairs,
            "contradictory_rules": contra_pairs,
            "overlapping_count": len(overlaps),
            "selected_rule_relations": selected_rule_relations,
            "proofs": {
                "proof1_total_function": p1["all_assignments_have_unique_reply"],
                "proof1_assignments": p1["domain_size"],
                "proof2_structural_induction": p2_ok,
                "proof3_acyclic_after_merge": p3["is_acyclic"],
                "proof3_num_classes": p3["num_classes"],
            },
        },
        "module2": {
            "venn3": venn_counts,
            "venn_meta": {
                "rules": venn_rule_meta,
                "active_region": venn_active_region,
            },
            "sample_set_ops": {k: sorted(v) for k, v in s_ops.items()},
            "live_set_ops": {
                "set_a_label": "Active query True keywords" if active_assign else "Sample A = {fee, deadline}",
                "set_a": set_a,
                "set_b_label": f"Atoms in {sel_id}",
                "set_b": set_b,
                "ops": {k: sorted(v) for k, v in live_ops.items()},
            },
            "vocab_size": len(vocab),
            "synonym_equivalence": syn_eq,
            "synonym_classes": KB["synonym_classes"],
            "synonym_partition_count": len(syn_classes),
            "raw_partial_order": raw_po,
            "merged_partial_order": po_check,
            "merged_groups": merged_groups,
            "hasse_edges": h_edges,
            "synonym_function": {
                "domain_size": syn_fn["domain_size"], "codomain_size": syn_fn["codomain_size"],
                "range_size": syn_fn["range_size"], "is_injective": syn_fn["is_injective"],
                "non_injective_witness": list(syn_fn["non_injective_witness"]) if syn_fn["non_injective_witness"] else None,
                "is_surjective": syn_fn["is_surjective"],
            },
            "chatbot_function": {
                "domain_size": p1["domain_size"], "codomain_size": p1["codomain_size"],
                "range_size": p1["range_size"], "is_injective": p1["is_injective"],
                "is_surjective": p1["is_surjective"], "unreached_codomain": sorted(p1["unreached_codomain"]),
            },
        },
        "module3": {
            "combinatorics": comb,
            "coverage": cov,
            "probability_table": ptable,
            "conditional_probabilities": cond_probs,
            "selected_conditional_probabilities": selected_cond_probs,
        },
        "module4": {
            "parse_tree": {
                "rule_id": target["id"], "formatted": target["formatted"],
                "nodes": t_nodes, "edges": t_edges,
                "node_values": node_values,
                "preorder": preorder(target["tree"]), "inorder": inorder(target["tree"]), "postorder": postorder(target["tree"]),
            },
            "rule_dag": dag,
            "conversation_graph": {
                "adj": conv_adj,
                "edges": KB["conversation_graph"]["edges"],
                "connectivity": conn,
                "bfs_fee_order": bfs_fee["order"],
                "bfs_fee_tree_edges": bfs_fee["tree_edges"],
                "dfs_fee_order": dfs_fee,
                "shortest_path": sp_sch_lib,
                "bfs_root": eff_bfs_root,
                "bfs_order": bfs_dyn["order"],
                "bfs_tree_edges": bfs_dyn["tree_edges"],
                "dfs_order": dfs_dyn,
                "sp_from": eff_sp_from,
                "sp_to": eff_sp_to,
                "dynamic_shortest_path": dyn_sp,
                "active_topic": active_topic,
                "active_followup_topics": [f["topic"] for f in active_query["followups"]] if active_query else [],
            },
        },
    }


def _json_response(start_response, payload: dict, status: str = "200 OK"):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(status, [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Access-Control-Allow-Origin", "*"),
        ("Cache-Control", "no-store"),
    ])
    return [body]


def app(environ, start_response):
    """PEP-3333 WSGI application routing '/', '/api/chat', '/api/analyze', and '/api/health'."""
    path = environ.get("PATH_INFO", "/")
    method = environ.get("REQUEST_METHOD", "GET").upper()
    qs = parse_qs(environ.get("QUERY_STRING", ""))
    route = qs.get("__route", [""])[0].strip("/")

    if method == "OPTIONS":
        start_response("204 No Content", [
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
            ("Access-Control-Allow-Headers", "Content-Type"),
        ])
        return [b""]

    if path == "/api/chat" or route == "chat":
        if method == "POST":
            try:
                length = int(environ.get("CONTENT_LENGTH") or "0")
            except ValueError:
                length = 0
            raw = environ["wsgi.input"].read(length).decode("utf-8") if length > 0 else "{}"
            try:
                body_data = json.loads(raw)
            except json.JSONDecodeError:
                return _json_response(start_response, {"error": "Invalid JSON body"}, "400 Bad Request")
            question = str(body_data.get("question", body_data.get("q", "")))
        else:
            question = qs.get("q", [""])[0]
        return _json_response(start_response, build_chat_payload(question))

    if path == "/api/analyze" or route == "analyze":
        rule_id = qs.get("rule", ["R6"])[0].upper()
        question = qs.get("q", [None])[0]
        venn_raw = qs.get("venn", [""])[0]
        venn_parts = tuple(p.strip().upper() for p in venn_raw.split(",") if p.strip())
        venn_rules = venn_parts if len(venn_parts) == 3 else None
        bfs_root = qs.get("bfs", [None])[0]
        if bfs_root:
            bfs_root = bfs_root.lower()
        sp_from = qs.get("sp_from", [None])[0]
        if sp_from:
            sp_from = sp_from.lower()
        sp_to = qs.get("sp_to", [None])[0]
        if sp_to:
            sp_to = sp_to.lower()
        return _json_response(
            start_response,
            build_analyzer_payload(
                rule_id=rule_id,
                question=question,
                venn_rules=venn_rules,
                bfs_root=bfs_root,
                sp_from=sp_from,
                sp_to=sp_to,
            ),
        )

    if path == "/api/health" or route == "health":
        return _json_response(start_response, {"status": "ok", "rules": len(KB["rules"]), "keywords": len(KB["keywords"])})

    if path == "/logo.png" and LOGO_BYTES:
        start_response("200 OK", [
            ("Content-Type", "image/png"),
            ("Content-Length", str(len(LOGO_BYTES))),
            ("Cache-Control", "public, max-age=86400"),
        ])
        return [LOGO_BYTES]

    # Serve the interactive single-page web UI at "/" (and any non-API route).
    start_response("200 OK", [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(INDEX_HTML))),
        ("Cache-Control", "no-cache"),
    ])
    return [INDEX_HTML]
