"""Modules 1 and 3: Equivalence, contradictions, overlaps, combinatorics, inclusion-exclusion, and probability."""

import math
from itertools import combinations

from chatbot.logic import all_assignments, are_equivalent, atoms_in_tree, classify_formula, eval_tree, parse, truth_table


def rule_truth_table(rule: dict, keywords: list[str] | None = None) -> tuple[list[str], list[tuple[dict[str, bool], bool]]]:
    """Compute the truth table of a rule condition over its own atoms or full keyword set K."""
    tree = parse(rule["condition"])
    cols = keywords if keywords is not None else atoms_in_tree(tree)
    return cols, truth_table(tree, cols)


def classify_all_rules(rules: list[dict], keywords: list[str]) -> dict[str, str]:
    """Classify every rule condition as a tautology, contradiction, or contingency."""
    return {r["id"]: classify_formula(r["condition"], keywords) for r in rules}


def find_equivalent_rules(rules: list[dict], keywords: list[str]) -> list[tuple[str, str]]:
    """Find all redundant rule pairs whose conditions are logically equivalent."""
    return [
        (rules[i]["id"], rules[j]["id"])
        for i in range(len(rules)) for j in range(i + 1, len(rules))
        if are_equivalent(rules[i]["condition"], rules[j]["condition"], keywords)
    ]


def find_contradictory_rules(rules: list[dict], keywords: list[str]) -> list[tuple[str, str]]:
    """Find mutually exclusive rule pairs whose conjunction is a contradiction."""
    return [
        (rules[i]["id"], rules[j]["id"])
        for i in range(len(rules)) for j in range(i + 1, len(rules))
        if classify_formula(f"({rules[i]['condition']}) AND ({rules[j]['condition']})", keywords) == "contradiction"
    ]


def find_overlapping_rules(rules: list[dict], keywords: list[str]) -> list[tuple[str, str, int]]:
    """Find all rule pairs that can fire simultaneously and count their shared models."""
    assignments = all_assignments(keywords)
    trees = [(r["id"], parse(r["condition"])) for r in rules]
    overlaps = []
    for i, (id_i, t_i) in enumerate(trees):
        for id_j, t_j in trees[i + 1:]:
            shared = sum(1 for v in assignments if eval_tree(t_i, v) and eval_tree(t_j, v))
            if shared > 0:
                overlaps.append((id_i, id_j, shared))
    return overlaps


def combinatorics_summary(n_keywords: int, n_rules: int) -> dict:
    """Compute core counting totals: 2^n assignments, C(n, k) combinations, and P(n, k) permutations."""
    return {
        "n_keywords": n_keywords, "n_rules": n_rules, "total_assignments": 2 ** n_keywords,
        "combinations_C_n_k": {k: math.comb(n_keywords, k) for k in range(1, n_keywords + 1)},
        "permutations_P_n_3": math.perm(n_keywords, min(3, n_keywords)),
        "rule_priority_P_m_3": math.perm(n_rules, min(3, n_rules)),
        "total_rule_orderings": math.factorial(n_rules),
    }


def _to_dnf_clauses(node: dict) -> list[dict[str, bool]]:
    """Expand a propositional expression tree into literal conjunctions via De Morgan and distribution."""
    op = node["op"]
    if op == "ATOM":
        return [{node["name"]: True}]
    if op == "NOT":
        c = node["child"]
        if c["op"] == "ATOM":
            return [{c["name"]: False}]
        if c["op"] == "NOT":
            return _to_dnf_clauses(c["child"])
        if c["op"] == "AND":
            return _to_dnf_clauses({"op": "OR", "left": {"op": "NOT", "child": c["left"]}, "right": {"op": "NOT", "child": c["right"]}})
        if c["op"] == "OR":
            return _to_dnf_clauses({"op": "AND", "left": {"op": "NOT", "child": c["left"]}, "right": {"op": "NOT", "child": c["right"]}})
        if c["op"] == "IMPLIES":
            return _to_dnf_clauses({"op": "AND", "left": c["left"], "right": {"op": "NOT", "child": c["right"]}})
        if c["op"] == "IFF":
            return _to_dnf_clauses({
                "op": "OR",
                "left": {"op": "AND", "left": c["left"], "right": {"op": "NOT", "child": c["right"]}},
                "right": {"op": "AND", "left": {"op": "NOT", "child": c["left"]}, "right": c["right"]},
            })
    if op == "OR":
        return _to_dnf_clauses(node["left"]) + _to_dnf_clauses(node["right"])
    if op == "AND":
        return [{**c1, **c2} for c1 in _to_dnf_clauses(node["left"]) for c2 in _to_dnf_clauses(node["right"]) if all(c1[k] == c2[k] for k in c1 if k in c2)]
    if op == "IMPLIES":
        return _to_dnf_clauses({"op": "OR", "left": {"op": "NOT", "child": node["left"]}, "right": node["right"]})
    if op == "IFF":
        return _to_dnf_clauses({
            "op": "OR",
            "left": {"op": "AND", "left": node["left"], "right": node["right"]},
            "right": {"op": "AND", "left": {"op": "NOT", "child": node["left"]}, "right": {"op": "NOT", "child": node["right"]}},
        })
    raise ValueError(f"Unsupported op for clause expansion: {op}")


def count_models_enumeration(expr, keywords: list[str]) -> int:
    """Count satisfying truth assignments of a rule by exhaustive enumeration over all 2^n rows."""
    t = parse(expr) if isinstance(expr, str) else expr
    return sum(1 for v in all_assignments(keywords) if eval_tree(t, v))


def count_models_formula(expr, keywords: list[str]) -> tuple[int, str]:
    """Count satisfying assignments analytically using the Product Rule (2^(n-k)) and Inclusion-Exclusion."""
    n = len(keywords)
    clauses = _to_dnf_clauses(parse(expr) if isinstance(expr, str) else expr)
    total, terms = 0, []
    for r in range(1, len(clauses) + 1):
        sign = 1 if r % 2 == 1 else -1
        for combo in combinations(clauses, r):
            combined, ok = {}, True
            for cl in combo:
                for k, val in cl.items():
                    if k in combined and combined[k] != val:
                        ok = False
                        break
                    combined[k] = val
                if not ok:
                    break
            if ok:
                cnt = 2 ** (n - len(combined))
                total += sign * cnt
                terms.append(f"{'+' if sign > 0 else '-'} 2^({n}-{len(combined)})")
    expr_str = " ".join(terms).lstrip("+ ").strip() if terms else "0"
    return total, f"{expr_str} = {total}"


def coverage_analysis(rules: list[dict], keywords: list[str]) -> dict:
    """Compute rule-base coverage and fallback counts by both enumeration and Inclusion-Exclusion."""
    assignments = all_assignments(keywords)
    total = len(assignments)
    msets = {r["id"]: {i for i, v in enumerate(assignments) if eval_tree(parse(r["condition"]), v)} for r in rules}
    covered_enum = len(set().union(*msets.values()))

    # Keep only maximal model sets (drop subsets/duplicates) for clean Inclusion-Exclusion.
    maximal = [
        r["id"] for r in rules
        if not any(msets[r["id"]] < msets[o] or (msets[r["id"]] == msets[o] and o < r["id"]) for o in msets if o != r["id"])
    ]
    covered_pie, pie_layers = 0, {}
    for r_size in range(1, len(maximal) + 1):
        layer = sum(len(set.intersection(*(msets[c] for c in combo))) for combo in combinations(maximal, r_size))
        pie_layers[r_size] = layer
        covered_pie += (1 if r_size % 2 == 1 else -1) * layer

    assert covered_enum == covered_pie
    fallback = total - covered_enum
    return {
        "total_assignments": total, "covered_enumeration": covered_enum, "covered_inclusion_exclusion": covered_pie,
        "maximal_rules_for_pie": maximal, "pie_layer_sums": pie_layers, "fallback_count": fallback,
        "coverage_probability": covered_enum / total, "fallback_probability": fallback / total,
    }


def probability_table(rules: list[dict], keywords: list[str], resolve_fn=None) -> list[dict]:
    """Compute uniform firing/winning probabilities and assert two-way model count agreement for every rule."""
    total, assignments = 2 ** len(keywords), all_assignments(keywords)
    wins = {r["id"]: 0 for r in rules}
    if resolve_fn is not None:
        for v in assignments:
            w = resolve_fn(v)
            if w in wins:
                wins[w] += 1
    rows = []
    for r in rules:
        c_enum = count_models_enumeration(r["condition"], keywords)
        c_form, f_str = count_models_formula(r["condition"], keywords)
        assert c_enum == c_form
        rows.append({
            "id": r["id"], "condition": r["condition"], "models_enum": c_enum, "models_formula": c_form,
            "formula": f_str, "p_fires": c_enum / total,
            "wins": wins[r["id"]] if resolve_fn is not None else None,
            "p_wins": (wins[r["id"]] / total) if resolve_fn is not None else None,
        })
    return rows


def conditional_probability(rule_condition: str, given_condition: str, keywords: list[str]) -> dict:
    """Compute discrete conditional probability P(A | B) = |models(A ∧ B)| / |models(B)|."""
    assignments = all_assignments(keywords)
    ta, tb = parse(rule_condition), parse(given_condition)
    n_b = sum(1 for v in assignments if eval_tree(tb, v))
    n_ab = sum(1 for v in assignments if eval_tree(ta, v) and eval_tree(tb, v))
    return {"joint_models": n_ab, "given_models": n_b, "probability": n_ab / n_b if n_b else 0.0}


def venn3_counts(cond_a: str, cond_b: str, cond_c: str, keywords: list[str]) -> dict[str, int]:
    """Count truth assignments in each of the 8 disjoint regions of a 3-set Venn diagram."""
    ta, tb, tc = parse(cond_a), parse(cond_b), parse(cond_c)
    regions = {f"{a}{b}{c}": 0 for a in (0, 1) for b in (0, 1) for c in (0, 1)}
    for v in all_assignments(keywords):
        regions[f"{int(eval_tree(ta, v))}{int(eval_tree(tb, v))}{int(eval_tree(tc, v))}"] += 1
    return regions
