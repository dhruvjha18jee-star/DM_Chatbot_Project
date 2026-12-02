"""Unit and exhaustive tests for Module 3 (combinatorics, two-way counting, inclusion-exclusion, probability)."""

from chatbot.analyzer import (
    combinatorics_summary,
    conditional_probability,
    count_models_enumeration,
    count_models_formula,
    coverage_analysis,
    probability_table,
    venn3_counts,
)
from chatbot.engine import fire, load_knowledge_base, resolve

KB = load_knowledge_base()
KEYWORDS = KB["keywords"]
RULES = KB["rules"]


def test_combinatorics_counts():
    summary = combinatorics_summary(len(KEYWORDS), len(RULES))
    assert summary["total_assignments"] == 128
    assert summary["combinations_C_n_k"][2] == 21  # C(7, 2)
    assert summary["combinations_C_n_k"][3] == 35  # C(7, 3)
    assert summary["permutations_P_n_3"] == 210    # P(7, 3)
    assert summary["rule_priority_P_m_3"] == 1320  # P(12, 3)


def test_two_way_model_counts_agree_for_all_rules():
    for rule in RULES:
        c_enum = count_models_enumeration(rule["condition"], KEYWORDS)
        c_form, _ = count_models_formula(rule["condition"], KEYWORDS)
        assert c_enum == c_form
        assert 0 < c_enum < 128


def test_coverage_inclusion_exclusion_matches_enumeration():
    cov = coverage_analysis(RULES, KEYWORDS)
    assert cov["total_assignments"] == 128
    assert cov["covered_enumeration"] == 122
    assert cov["covered_inclusion_exclusion"] == 122
    assert cov["fallback_count"] == 6
    assert abs(cov["coverage_probability"] + cov["fallback_probability"] - 1.0) < 1e-12


def test_probabilities_and_conditional_probability():
    def get_winner(v):
        res = resolve(fire(v, KB), KB)
        return res["winner"]["id"] if res["winner"] else "FALLBACK"

    table = probability_table(RULES, KEYWORDS, resolve_fn=get_winner)
    assert len(table) == len(RULES)
    # Sum of winning probabilities + fallback probability must equal 1.0 (partition of sample space).
    total_win_prob = sum(row["p_wins"] for row in table)
    cov = coverage_analysis(RULES, KEYWORDS)
    assert abs(total_win_prob + cov["fallback_probability"] - 1.0) < 1e-12

    # P(R1 | fee) = P(fee AND deadline | fee) = 32 / 64 = 0.5
    cp_r1 = conditional_probability("fee AND deadline", "fee", KEYWORDS)
    assert cp_r1["joint_models"] == 32
    assert cp_r1["given_models"] == 64
    assert cp_r1["probability"] == 0.5

    # P(R6 | deadline) = P(deadline AND (exam OR scholarship) | deadline) = 48 / 64 = 0.75
    cp_r6 = conditional_probability("deadline AND (exam OR scholarship)", "deadline", KEYWORDS)
    assert cp_r6["probability"] == 0.75


def test_venn3_regions_sum_to_128():
    regions = venn3_counts("fee", "deadline AND (exam OR scholarship)", "exam", KEYWORDS)
    assert sum(regions.values()) == 128
    assert all(val > 0 for val in regions.values())
