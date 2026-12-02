"""Unit and exhaustive tests for Module 1 (propositional logic, proofs, and analyzer)."""

import json
from pathlib import Path

from chatbot.analyzer import (
    classify_all_rules,
    find_contradictory_rules,
    find_equivalent_rules,
    find_overlapping_rules,
    rule_truth_table,
)
from chatbot.logic import (
    all_assignments,
    are_equivalent,
    atoms_in_tree,
    classify_formula,
    eval_tree,
    format_tree,
    implies,
    parse,
    rule_variants,
    to_cnf,
    to_dnf,
    truth_table,
    verify_logical_laws,
    verify_structural_induction,
)

DATA = json.loads((Path(__file__).resolve().parents[1] / "chatbot" / "rules.json").read_text(encoding="utf-8"))
KEYWORDS = DATA["keywords"]
RULES = DATA["rules"]


def test_parse_and_eval_connectives():
    v = {"p": True, "q": False}
    assert eval_tree("p AND q", v) is False
    assert eval_tree("p OR q", v) is True
    assert eval_tree("NOT q", v) is True
    assert eval_tree("p IMPLIES q", v) is False
    assert eval_tree("q IMPLIES p", v) is True
    assert eval_tree("p IFF q", v) is False
    assert eval_tree("p IFF NOT q", v) is True
    assert format_tree(parse("fee AND NOT deadline")) == "(fee ∧ ¬deadline)"


def test_tautology_contradiction_contingency():
    assert classify_formula("p OR NOT p", ["p"]) == "tautology"
    assert classify_formula("p AND NOT p", ["p"]) == "contradiction"
    assert classify_formula("p AND q", ["p", "q"]) == "contingency"


def test_logical_laws_and_implication():
    results = verify_logical_laws()
    assert all(results.values())
    assert implies("fee AND deadline", "fee", KEYWORDS) is True
    assert implies("fee", "fee AND deadline", KEYWORDS) is False


def test_cnf_and_dnf_preserve_equivalence():
    # Test on R6: deadline AND (exam OR scholarship), plus every rule in rules.json.
    for rule in RULES:
        cond = rule["condition"]
        cols = atoms_in_tree(cond)
        dnf = to_dnf(cond, cols)
        cnf = to_cnf(cond, cols)
        assert are_equivalent(cond, dnf, cols)
        assert are_equivalent(cond, cnf, cols)


def test_rule_variants_contrapositive():
    variants = rule_variants("fee AND deadline", "Reply_R1")
    assert "→" in variants["conditional"]
    assert "¬(Reply_R1) → ¬(" in variants["contrapositive"]
    assert are_equivalent("a IMPLIES b", "(NOT b) IMPLIES (NOT a)", ["a", "b"])


def test_structural_induction_proof_all_rules():
    assert len(all_assignments(KEYWORDS)) == 2 ** len(KEYWORDS) == 128
    for rule in RULES:
        assert verify_structural_induction(rule["condition"], KEYWORDS) is True


def test_analyzer_module1_on_rules_json():
    classifications = classify_all_rules(RULES, KEYWORDS)
    assert all(kind == "contingency" for kind in classifications.values())

    eq_pairs = find_equivalent_rules(RULES, KEYWORDS)
    assert eq_pairs == [("R1", "R12")]

    contra_pairs = find_contradictory_rules(RULES, KEYWORDS)
    assert ("R1", "R3") in contra_pairs
    assert ("R5", "R7") in contra_pairs
    assert ("R4", "R9") in contra_pairs

    cols, rows = rule_truth_table(RULES[5])  # R6: deadline AND (exam OR scholarship)
    assert cols == ["deadline", "exam", "scholarship"]
    assert len(rows) == 8
    assert sum(1 for _, val in rows if val) == 3

    overlaps = find_overlapping_rules(RULES, KEYWORDS)
    assert any(a == "R1" and b == "R4" and count == 32 for a, b, count in overlaps)


def test_biconditional_tokenization_and_not_formatting():
    from chatbot.analyzer import count_models_enumeration, count_models_formula

    assert eval_tree("a <-> b", {"a": True, "b": True}) is True
    assert eval_tree("a <-> b", {"a": True, "b": False}) is False
    assert eval_tree("NOT (a <-> b)", {"a": True, "b": False}) is True
    c_enum = count_models_enumeration("a <-> b", ["a", "b"])
    c_form, _ = count_models_formula("a <-> b", ["a", "b"])
    assert c_enum == c_form == 2
    assert format_tree(parse("NOT (NOT fee OR NOT deadline)")) == "¬(¬fee ∨ ¬deadline)"
