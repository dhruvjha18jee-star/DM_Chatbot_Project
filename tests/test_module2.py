"""Unit and exhaustive tests for Module 2 (sets, equivalence relations, partial orders, functions)."""

import json
from pathlib import Path

from chatbot.preprocess import (
    build_synonym_map,
    contains,
    power_set,
    preprocess,
    set_operations,
    to_assignment,
)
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

DATA = json.loads((Path(__file__).resolve().parents[1] / "chatbot" / "rules.json").read_text(encoding="utf-8"))
KEYWORDS = DATA["keywords"]
RULES = DATA["rules"]


def test_preprocessing_and_predicate_contains():
    syn_map = build_synonym_map(DATA["synonym_classes"])
    w = preprocess("What is the tuition payment due date?!", syn_map, DATA["stopwords"])
    assert "fee" in w and "deadline" in w
    assert contains(w, "fee") is True
    assert contains(w, "hostel") is False

    v = to_assignment(w, KEYWORDS)
    assert v["fee"] is True and v["deadline"] is True and v["exam"] is False


def test_set_operations_and_powerset():
    k = set(KEYWORDS)
    ops = set_operations({"fee", "deadline"}, {"deadline", "exam"}, k)
    assert ops["union"] == {"fee", "deadline", "exam"}
    assert ops["intersection"] == {"deadline"}
    assert ops["difference_a_minus_b"] == {"fee"}
    assert ops["symmetric_difference"] == {"fee", "exam"}
    assert "fee" not in ops["complement_a"]
    assert len(power_set(KEYWORDS)) == 2 ** len(KEYWORDS) == 128


def test_synonym_equivalence_relation():
    vocab, pairs = build_synonym_relation(DATA["synonym_classes"])
    checks = check_equivalence_relation(vocab, pairs)
    assert checks["reflexive"] is True
    assert checks["symmetric"] is True
    assert checks["transitive"] is True
    assert checks["is_equivalence"] is True

    classes = equivalence_classes(vocab, pairs)
    assert len(classes) == len(KEYWORDS)
    # Equivalence classes must partition vocab (pairwise disjoint, union == vocab).
    assert sum(len(c) for c in classes) == len(vocab)
    assert set().union(*classes) == vocab


def test_specificity_partial_order_and_hasse():
    # Before merging R1 and R12, antisymmetry fails because R1 <=> R12.
    raw_pairs = build_specificity_relation(RULES, KEYWORDS)
    raw_checks = check_partial_order([r["id"] for r in RULES], raw_pairs)
    assert raw_checks["reflexive"] is True
    assert raw_checks["transitive"] is True
    assert raw_checks["antisymmetric"] is False

    # After merging logically equivalent rules, specificity is a valid partial order!
    reps, groups = merge_equivalent_rules(RULES, KEYWORDS)
    assert groups["R1"] == ["R1", "R12"]
    rep_ids = [r["id"] for r in reps]
    po_pairs = build_specificity_relation(reps, KEYWORDS)
    po_checks = check_partial_order(rep_ids, po_pairs)
    assert po_checks["is_partial_order"] is True

    # Hasse diagram omits transitive shortcut R2 -> R4 since R2 -> R1 -> R4!
    edges = hasse_edges(rep_ids, po_pairs)
    assert ("R2", "R1") in edges
    assert ("R1", "R4") in edges
    assert ("R2", "R4") not in edges
    assert ("R2", "R6") in edges
    assert ("R3", "R4") in edges
    assert ("R5", "R8") in edges
    assert ("R7", "R8") in edges


def test_synonym_function_properties():
    syn_map = build_synonym_map(DATA["synonym_classes"])
    report = analyze_function(syn_map, set(KEYWORDS))
    assert report["is_injective"] is False  # e.g., fee and tuition both map to 'fee'
    assert report["is_surjective"] is True   # every canonical keyword is hit
