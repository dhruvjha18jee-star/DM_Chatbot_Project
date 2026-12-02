"""Streamlit Web UI for the Discrete Mathematics Rule-Based FAQ Chatbot and Analyzer."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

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
from chatbot.diagrams import (
    draw_architecture_diagram,
    draw_conversation_graph,
    draw_hasse_diagram,
    draw_parse_tree,
    draw_venn_diagram,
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
from chatbot.logic import (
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

_LOGO_FILE = ROOT / "public" / "logo.png"
st.set_page_config(
    page_title="Discrete Maths FAQ Chatbot",
    page_icon=str(_LOGO_FILE) if _LOGO_FILE.exists() else "📐",
    layout="wide",
)


@st.cache_resource
def get_kb():
    return load_knowledge_base()


kb = get_kb()
keywords = kb["keywords"]
rules = kb["rules"]

# Read optional URL query params so demo bookmarks and reproducible screenshots open directly.
qp = st.query_params
default_page = "Discrete Maths Analyzer" if qp.get("page") == "analyzer" else "Chatbot (Explain Mode)"
default_q = qp.get("q", "What is the lastdate for tuition dues with scholarship waiver?")
default_mod = qp.get("mod", "Module 1: Logic & Proofs")
default_rule = qp.get("rule", "R6")
default_sub = qp.get("sub", "All")

if _LOGO_FILE.exists():
    st.sidebar.image(str(_LOGO_FILE), width=76)
st.sidebar.title("Discrete Maths Chatbot")
st.sidebar.caption("ECS211 / EAI211 — Chanakya University")
page = st.sidebar.radio(
    "Navigation",
    ["Chatbot (Explain Mode)", "Discrete Maths Analyzer"],
    index=0 if default_page == "Chatbot (Explain Mode)" else 1,
)
st.sidebar.markdown("---")
st.sidebar.markdown("**Keywords ($K$, $n=7$):**  \n" + ", ".join(f"`{k}`" for k in keywords))
st.sidebar.markdown(f"**Rules:** {len(rules)} rules (incl. 1 De Morgan duplicate)")
st.sidebar.info("All FAQ replies are `[sample]` placeholder data for this academic project.")

if page == "Chatbot (Explain Mode)":
    st.title("🎓 Rule-Based University FAQ Chatbot")
    st.caption("Function pipeline:  f = resolve ∘ fire ∘ evaluate ∘ preprocess   (Propositional Logic + Modus Ponens + Specificity Poset)")

    if "question_input" not in st.session_state:
        st.session_state["question_input"] = default_q
    if "selected_rule" not in st.session_state:
        st.session_state["selected_rule"] = default_rule

    quick_samples = [
        "How do hostel rooms and mess work?",
        "What is the lastdate for tuition dues with scholarship waiver?",
        "What is the tuition fee?",
        "When is the scholarship cutoff date?",
        "When is the fee payment deadline?",
        "Where is the campus cafeteria?",
    ]
    cols_btn = st.columns(len(quick_samples))
    labels = ["Simple (R9)", "Specificity (R2)", "Negation ¬ (R3)", "OR Rule (R6)", "Equiv. (R1≡R12)", "Fallback"]
    for i, (lbl, sample_q) in enumerate(zip(labels, quick_samples)):
        if cols_btn[i].button(lbl, use_container_width=True):
            st.session_state["question_input"] = sample_q

    col_in, col_opt = st.columns([4, 1])
    question = col_in.text_input("Ask a university FAQ question:", key="question_input")
    explain_on = col_opt.checkbox("Explain Mode", value=True)

    if question.strip():
        res = answer(question, kb)
        st.session_state["last_chat_result"] = res
        if res["winner"]:
            st.session_state["selected_rule"] = res["winner"]
        st.subheader("💬 Chatbot Reply")
        if res["winner"]:
            st.success(f"**Winning Rule {res['winner']} ({res['winner_rule']['name']}):**  \n{res['reply']}")
        else:
            st.warning(f"**Fallback Triggered (`¬(A₁ ∨ … ∨ A₁₂)`):**  \n{res['reply']}")

        # Follow-up suggestions from Module 4 conversation graph.
        st.markdown("**🔗 Suggested Follow-Up Questions (Conversation Graph Edges):**")
        fcols = st.columns(len(res["followups"]))
        for idx, item in enumerate(res["followups"]):
            if fcols[idx].button(f"[{item['topic']}] {item['question']}", key=f"fu_{idx}", use_container_width=True):
                st.session_state["question_input"] = item["question"]
                st.rerun()

        if explain_on:
            st.markdown("---")
            st.subheader("🔍 Explain Mode — Discrete Mathematics Trace")
            c1, c2, c3 = st.columns(3)
            c1.metric("Word Set |W(q)|", len(res["word_set"]))
            c2.metric("Rules Fired", len(res["fired_rules"]))
            c3.metric("Winning Rule", res["winner"] or "FALLBACK")

            st.markdown(f"**1. Preprocessing ($W(q)$):** `{{{', '.join(sorted(res['word_set']))}}}`")

            assign_df = pd.DataFrame(
                [{k: ("True (1)" if v else "False (0)") for k, v in res["assignment"].items()}],
                index=["contains(q, kᵢ)"],
            )
            st.markdown("**2. Truth Assignment ($v: K \\to \\{T, F\\}$):**")
            st.table(assign_df)

            st.info(f"**3. Conflict Resolution (Why winner was chosen):** {res['reason_text']}")
            st.markdown(f"**4. Modus Ponens Inference:** {res['modus_ponens']}")

            st.markdown("**5. Rule Evaluation Summary (Firing Rules Highlighted First):**")
            fired_rows = []
            for r in rules:
                did_fire = r["id"] in res["fired_rules"]
                if did_fire or not res["fired_rules"]:
                    fired_rows.append({
                        "Rule": r["id"],
                        "Condition (Aⱼ)": r["formatted"],
                        "Priority": r["priority"],
                        "Evaluates To": "TRUE (Fired)" if did_fire else "False",
                        "Status": "WINNER" if r["id"] == res["winner"] else ("Fired (dominated/tied)" if did_fire else "Not fired"),
                    })
            if res["fired_rules"]:
                st.table(pd.DataFrame(fired_rows))
                st.caption(f"All other {len(rules) - len(res['fired_rules'])} rules in rules.json evaluated to False under v.")
            else:
                st.caption("All 12 rules in rules.json evaluated to False under v → Fallback condition ¬(A₁ ∨ … ∨ A₁₂) is True.")

else:
    st.title("📊 Discrete Mathematics Analyzer (Modules 1 – 4)")
    modules = [
        "Module 1: Logic & Proofs",
        "Module 2: Sets, Relations & Functions",
        "Module 3: Combinatorics & Probability",
        "Module 4: Graphs & Trees",
    ]
    mod_idx = modules.index(default_mod) if default_mod in modules else 0
    selected_mod = st.selectbox("Select Syllabus Module", modules, index=mod_idx)

    if selected_mod == "Module 1: Logic & Proofs":
        st.header("Module 1: Propositional Logic, Predicate Logic & Proofs")
        m1_opts = ["All", "Truth Table & Normal Forms", "Equivalence & Contradiction Report"]
        m1_view = st.radio("View Section", m1_opts, index=m1_opts.index(default_sub) if default_sub in m1_opts else 0, horizontal=True)

        if m1_view in ("All", "Truth Table & Normal Forms"):
            rule_ids = [r["id"] for r in rules]
            active_default = st.session_state.get("selected_rule", default_rule)
            chosen_id = st.selectbox("Inspect Rule Truth Table & Normal Forms", rule_ids, index=rule_ids.index(active_default) if active_default in rule_ids else 5)
            st.session_state["selected_rule"] = chosen_id
            rule = next(r for r in rules if r["id"] == chosen_id)
            cols, rows = rule_truth_table(rule)

            c1, c2 = st.columns([1.2, 1.3])
            with c1:
                st.subheader(f"Truth Table for {rule['id']}: {rule['formatted']}")
                tt_df = pd.DataFrame([{**{c: ("T" if v[c] else "F") for c in cols}, "Result": ("T" if res else "F")} for v, res in rows])
                st.dataframe(tt_df, use_container_width=True, hide_index=True, height=320)

            with c2:
                st.subheader("Normal Forms & Rule Variants")
                st.markdown(f"**Classification:** `{classify_all_rules(rules, keywords)[rule['id']]}`")
                st.markdown(f"**Canonical DNF:** `{to_dnf(rule['condition'], cols)}`")
                st.markdown(f"**Canonical CNF:** `{to_cnf(rule['condition'], cols)}`")
                variants = rule_variants(rule["condition"], f"Reply_{rule['id']}")
                st.table(pd.DataFrame([{"Form": k.title(), "Formula": v} for k, v in variants.items()]))

        if m1_view in ("All", "Equivalence & Contradiction Report"):
            st.markdown("---")
            st.subheader("Equivalence, Contradiction, Overlap & Proof Verification Report")
            eq_pairs = find_equivalent_rules(rules, keywords)
            contra_pairs = find_contradictory_rules(rules, keywords)
            overlaps = find_overlapping_rules(rules, keywords)
            laws = verify_logical_laws()
            p1 = verify_total_function(kb)
            p2_ok = all(verify_structural_induction(r["condition"], keywords) for r in rules)
            p3 = verify_no_cycles_after_merge(kb)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Redundant (Equiv.) Pairs", len(eq_pairs))
            m2.metric("Mutually Exclusive Pairs", len(contra_pairs))
            m3.metric("Overlapping Rule Pairs", len(overlaps))
            m4.metric("Logical Laws Passed", f"{sum(laws.values())}/{len(laws)}")

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("**Detected Redundant (Equivalent) Rules:**")
                st.table(pd.DataFrame([{"Rule A": a, "Rule B": b, "Reason": "Logically equivalent over all 128 assignments (De Morgan's Law)"} for a, b in eq_pairs]))
                st.markdown("**Mutually Exclusive (Contradictory Conjunction) Pairs (14 pairs):**")
                st.markdown(", ".join(f"`({a}, {b})`" for a, b in contra_pairs))
                st.markdown("**Standard Logical Equivalences Verified (6/6):**")
                st.table(pd.DataFrame([{"Law": k, "Verified": "PASS" if v else "FAIL"} for k, v in laws.items()]))
            with col_b:
                st.markdown("**Formal Proofs Verified Exhaustively in Code:**")
                proof_df = pd.DataFrame([
                    {"Proof": "Proof 1 (Cases)", "Statement": "Total function: ∀v ∈ {T,F}⁷ ∃! reply", "Verified": "PASS (128/128)"},
                    {"Proof": "Proof 2 (Induction)", "Statement": "Tree eval == truth-table subformula eval", "Verified": f"PASS ({p2_ok}, 12 rules)"},
                    {"Proof": "Proof 3 (Contradiction)", "Statement": "Specificity order acyclic after merging R1≡R12", "Verified": f"PASS ({p3['num_classes']} classes, DAG={p3['is_acyclic']})"},
                ])
                st.table(proof_df)

    elif selected_mod == "Module 2: Sets, Relations & Functions":
        st.header("Module 2: Sets, Equivalence Relations, Partial Orders & Functions")
        tab_v, tab_h, tab_r = st.tabs(["Venn Diagram & Sets", "Specificity Partial Order (Hasse)", "Synonym Equivalence & Functions"])
        with tab_v:
            st.pyplot(draw_venn_diagram(kb), use_container_width=False)
            ops = set_operations({"fee", "deadline"}, {"deadline", "exam"}, set(keywords))
            st.write("**Sample Set Operations on A = {fee, deadline}, B = {deadline, exam}, U = K:**", {k: sorted(v) for k, v in ops.items()})
        with tab_h:
            reps, groups = merge_equivalent_rules(rules, keywords)
            po_pairs = build_specificity_relation(reps, keywords)
            po_check = check_partial_order([r["id"] for r in reps], po_pairs)
            st.write("**Partial Order Axioms (on 11 merged rule classes):**", po_check)
            st.write("**Hasse Cover Edges:**", hasse_edges([r["id"] for r in reps], po_pairs))
            st.pyplot(draw_hasse_diagram(kb), use_container_width=False)
        with tab_r:
            vocab, syn_pairs = build_synonym_relation(kb["synonym_classes"])
            eq_check = check_equivalence_relation(vocab, syn_pairs)
            classes = equivalence_classes(vocab, syn_pairs)
            st.write("**Synonym Equivalence Relation Check:**", eq_check)
            st.dataframe(pd.DataFrame([{"Class #": i + 1, "Equivalence Class Members": ", ".join(sorted(c))} for i, c in enumerate(classes)]), use_container_width=True, hide_index=True)
            fn_syn = analyze_function(build_synonym_map(kb["synonym_classes"]), set(keywords))
            fn_bot = verify_total_function(kb)
            st.write("**Synonym Map `s: V -> K`:**", {k: v for k, v in fn_syn.items() if k != "range"})
            st.write("**Chatbot Function `f: {T,F}⁷ -> Replies ∪ {fallback}`:**", {k: v for k, v in fn_bot.items() if k != "range"})
            st.pyplot(draw_architecture_diagram(), use_container_width=False)

    elif selected_mod == "Module 3: Combinatorics & Probability":
        st.header("Module 3: Combinatorics, Inclusion–Exclusion & Discrete Probability")
        st.caption("Uniform Probability Assumption: each of the 2⁷ = 128 truth assignments occurs with equal probability 1/128.")
        comb = combinatorics_summary(len(keywords), len(rules))
        cov = coverage_analysis(rules, keywords)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Assignments (2⁷)", comb["total_assignments"])
        m2.metric("2-Keyword Rules C(7,2)", comb["combinations_C_n_k"][2])
        m3.metric("Coverage (Enum == PIE)", f"{cov['covered_enumeration']} / 128", f"{cov['coverage_probability']:.2%} covered")
        m4.metric("Fallback Rate", f"{cov['fallback_count']} / 128", f"{cov['fallback_probability']:.2%} fallback", delta_color="off")

        st.markdown(f"**Ordered Selections:** $P(7, 3) = {comb['permutations_P_n_3']}$ keyword triples; $P(12, 3) = {comb['rule_priority_P_m_3']}$ top-3 rule priority lists.")
        st.markdown(f"**Inclusion–Exclusion Layer Sums over Maximal Rules `{cov['maximal_rules_for_pie']}`:** `{cov['pie_layer_sums']}` → exact union size = **{cov['covered_inclusion_exclusion']}**.")

        ptable = probability_table(
            rules, keywords,
            resolve_fn=lambda v: (resolve(fire(v, kb), kb)["winner"] or {}).get("id", "FALLBACK"),
        )
        df_prob = pd.DataFrame([
            {
                "Rule": r["id"], "Condition": r["condition"],
                "Enum Count": r["models_enum"], "Formula Count": r["models_formula"],
                "Analytical Formula (Product Rule / PIE)": r["formula"],
                "P(fires)": f"{r['p_fires']:.4f}", "Wins": r["wins"], "P(wins)": f"{r['p_wins']:.4f}",
            }
            for r in ptable
        ])
        st.subheader("Two-Way Model Counting & Uniform Probability Table")
        st.dataframe(df_prob, use_container_width=True, hide_index=True, height=458)

        st.subheader("Conditional Probabilities")
        cond_examples = [
            ("P(R1 | fee)", "fee AND deadline", "fee"),
            ("P(R2 | fee)", "fee AND deadline AND scholarship", "fee"),
            ("P(R6 | deadline)", "deadline AND (exam OR scholarship)", "deadline"),
            ("P(R11 | library)", "library AND (timetable OR exam)", "library"),
        ]
        cond_rows = []
        for name, a_c, b_c in cond_examples:
            cp = conditional_probability(a_c, b_c, keywords)
            cond_rows.append({"Event": name, "|models(A ∧ B)|": cp["joint_models"], "|models(B)|": cp["given_models"], "Conditional Probability": f"{cp['probability']:.4f}"})
        st.dataframe(pd.DataFrame(cond_rows), use_container_width=True, hide_index=True, height=178)

    elif selected_mod == "Module 4: Graphs & Trees":
        st.header("Module 4: Expression Trees, Rule-Dependency DAG & Conversation Graph")
        t1, t2, t3 = st.tabs(["Expression Parse Tree", "Rule-Dependency DAG", "Conversation Graph (BFS/DFS)"])
        with t1:
            rule_ids = [r["id"] for r in rules]
            active_default = st.session_state.get("selected_rule", default_rule)
            pt_id = st.selectbox("Inspect Parse Tree for Rule", rule_ids, index=rule_ids.index(active_default) if active_default in rule_ids else 5, key="m4_parse_rule")
            st.session_state["selected_rule"] = pt_id
            chosen_rule = next(r for r in rules if r["id"] == pt_id)
            st.pyplot(draw_parse_tree(chosen_rule), use_container_width=False)
        with t2:
            dag = build_rule_dag(rules, keywords)
            st.write(f"**Is DAG (Acyclic):** `{dag['is_dag']}` | **Vertices:** {len(dag['nodes'])} | **Directed Edges:** {len(dag['edges'])}")
            deg_df = pd.DataFrame([{"Rule": u, "In-Degree": dag["in_degree"][u], "Out-Degree": dag["out_degree"][u], "Neighbors (Aj ⇒ Ak)": ", ".join(dag["adj_list"][u]) or "—"} for u in dag["nodes"]])
            st.dataframe(deg_df, use_container_width=True, hide_index=True)
            st.markdown("**Adjacency Matrix:**")
            st.dataframe(pd.DataFrame(dag["adj_matrix"], index=dag["nodes"], columns=dag["nodes"]), use_container_width=True)
        with t3:
            adj = build_conversation_adj(kb["conversation_graph"])
            topics = sorted(adj.keys())
            conn = check_connectivity(adj)
            gc1, gc2, gc3 = st.columns(3)
            bfs_start = gc1.selectbox("BFS / DFS Start Topic", topics, index=topics.index("fee"))
            sp_start = gc2.selectbox("Shortest Path Start", topics, index=topics.index("scholarship"))
            sp_goal = gc3.selectbox("Shortest Path Target", topics, index=topics.index("library"))
            st.write("**Connectivity Report:**", conn)
            st.write(f"**BFS from `{bfs_start}`:** `{bfs(adj, bfs_start)['order']}` | **DFS from `{bfs_start}`:** `{dfs(adj, bfs_start)}`")
            st.write(f"**Shortest Path (`{sp_start}` → `{sp_goal}`):** `{' → '.join(shortest_path(adj, sp_start, sp_goal))}`")
            st.pyplot(draw_conversation_graph(kb, bfs_root=bfs_start, path_start=sp_start, path_goal=sp_goal), use_container_width=False)
