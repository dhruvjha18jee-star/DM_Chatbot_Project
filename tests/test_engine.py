"""End-to-end tests for chatbot engine, proofs 1 & 3, and 20 diverse FAQ questions."""

from chatbot.engine import (
    answer,
    load_knowledge_base,
    verify_no_cycles_after_merge,
    verify_total_function,
)

KB = load_knowledge_base()


# 20 diverse end-to-end sample questions testing synonyms, AND, OR, NOT, specificity, priority, and fallback.
SAMPLE_QUESTIONS = [
    ("What is the tuition fee?", "R3", "specificity"),
    ("When is the fee payment deadline?", "R1", "priority_equivalent"),
    ("What is the lastdate for tuition dues with scholarship waiver?", "R2", "specificity"),
    ("Show me the midsem examination schedule.", "R5", "specificity"),
    ("What are the exam rules?", "R7", "specificity"),
    ("When is the scholarship cutoff date?", "R6", "single_rule"),
    ("Tell me about exam deadline.", "R6", "priority_tiebreak"),
    ("How do hostel rooms and mess facilities work?", "R9", "single_rule"),
    ("What merit scholarships and financial aid exist?", "R10", "single_rule"),
    ("What are the library timings?", "R11", "single_rule"),
    ("Are library books available during endsem?", "R7", "priority_tiebreak"),
    ("What is the hostel fee payment?", "R3", "specificity"),
    ("Tell me about tuition fee and exam rules.", "R3", "priority_tiebreak"),
    ("What is the scholarship stipend and fee waiver?", "R3", "priority_tiebreak"),
    ("When is the dorm room mess schedule?", "R9", "single_rule"),
    ("Can I get library journal access with exam timetable?", "R5", "priority_tiebreak"),
    ("Where is the campus cafeteria?", None, "fallback"),
    ("What is the deadline?", None, "fallback"),
    ("Can I see the class slots?", None, "fallback"),
    ("Hello, can you help me please?", None, "fallback"),
]


def test_20_sample_questions_end_to_end():
    assert len(SAMPLE_QUESTIONS) == 20
    for question, expected_winner, expected_reason in SAMPLE_QUESTIONS:
        res = answer(question, KB)
        assert res["winner"] == expected_winner, f"Failed on {question!r}: got {res['winner']}"
        assert res["reason"] == expected_reason, f"Failed reason on {question!r}: got {res['reason']}"
        assert isinstance(res["reply"], str) and "[sample]" in res["reply"]
        assert 2 <= len(res["followups"]) <= 3


def test_proof1_total_function_and_function_properties():
    report = verify_total_function(KB)
    assert report["all_assignments_have_unique_reply"] is True
    assert report["domain_size"] == 128
    assert report["is_injective"] is False
    # R4 (shadowed by R1 & R3), R8 (shadowed by R5 & R7), and R12 (duplicate of R1) are unreached!
    assert report["is_surjective"] is False
    assert report["unreached_codomain"] == {"R4", "R8", "R12"}


def test_proof3_no_cycles_after_merging_equivalents():
    report = verify_no_cycles_after_merge(KB)
    assert report["is_acyclic"] is True
    assert report["num_classes"] == 11
    assert report["merged_groups"]["R1"] == ["R1", "R12"]
