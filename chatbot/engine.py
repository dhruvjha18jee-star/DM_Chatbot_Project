"""Core inference engine: modus ponens, specificity conflict resolution, and function composition."""

import json
from pathlib import Path

from chatbot.graphs import build_conversation_adj, build_rule_dag
from chatbot.logic import all_assignments, eval_tree, format_tree, parse
from chatbot.preprocess import build_synonym_map, preprocess, to_assignment
from chatbot.relations import analyze_function, build_specificity_relation

DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "rules.json"


def load_knowledge_base(path: Path | str | None = None) -> dict:
    """Load rules.json, parse rule expression trees, and precompute the specificity relation."""
    data = json.loads((Path(path) if path is not None else DEFAULT_RULES_PATH).read_text(encoding="utf-8"))
    rules = [{**r, "tree": parse(r["condition"]), "formatted": format_tree(parse(r["condition"]))} for r in data["rules"]]
    return {
        "meta": data.get("meta", {}), "keywords": data["keywords"],
        "synonym_classes": data["synonym_classes"], "synonym_map": build_synonym_map(data["synonym_classes"]),
        "stopwords": set(data["stopwords"]), "fallback_reply": data["fallback_reply"],
        "rules": rules, "specificity": build_specificity_relation(rules, data["keywords"]),
        "conversation_graph": data["conversation_graph"],
    }


def evaluate(word_set: set[str], kb: dict) -> dict[str, bool]:
    """Map word set W(q) to truth assignment v: K -> {True, False}."""
    return to_assignment(word_set, kb["keywords"])


def fire(assignment: dict[str, bool], kb: dict) -> list[dict]:
    """Apply Modus Ponens (Aj true and Aj -> Bj in KB) to collect all firing rules."""
    return [rule for rule in kb["rules"] if eval_tree(rule["tree"], assignment)]


def resolve(fired_rules: list[dict], kb: dict) -> dict:
    """Choose the unique winning reply using strict specificity (Aj ⇒ Ak) and numeric priority ties."""
    if not fired_rules:
        return {
            "winner": None, "reason": "fallback", "reply": kb["fallback_reply"],
            "reason_text": "No rule condition evaluated to True, so ¬(A1 ∨ ... ∨ Am) triggers the fallback.",
        }
    spec = kb["specificity"]
    most_specific = [
        rj for rj in fired_rules
        if not any((rk["id"], rj["id"]) in spec and (rj["id"], rk["id"]) not in spec for rk in fired_rules if rk["id"] != rj["id"])
    ]
    most_specific.sort(key=lambda r: (r["priority"], r["id"]))
    winner = most_specific[0]

    if len(fired_rules) == 1:
        reason, reason_text = "single_rule", f"Only {winner['id']} evaluated to True."
    elif len(most_specific) == 1:
        beaten = [r["id"] for r in fired_rules if r["id"] != winner["id"]]
        reason, reason_text = "specificity", f"{winner['id']} is strictly more specific (Aj ⇒ Ak) than {', '.join(beaten)}."
    else:
        tied = [r["id"] for r in most_specific[1:]]
        all_eq = all((winner["id"], r["id"]) in spec and (r["id"], winner["id"]) in spec for r in most_specific[1:])
        reason = "priority_equivalent" if all_eq else "priority_tiebreak"
        kind = "logically equivalent" if all_eq else "incomparable in specificity"
        reason_text = f"{winner['id']} tied with {', '.join(tied)} ({kind}) and won by priority ({winner['priority']})."
    return {"winner": winner, "reason": reason, "reason_text": reason_text, "reply": winner["reply"]}


def suggest_followups(topic: str | None, kb: dict, limit: int = 3) -> list[dict[str, str]]:
    """Suggest 2 to 3 related follow-up questions using edges of the conversation graph."""
    graph = kb["conversation_graph"]
    nodes = graph["nodes"]
    if topic is None or topic not in nodes:
        return [{"topic": t, "question": nodes[t]} for t in list(nodes.keys())[:limit]]
    adj = build_conversation_adj(graph)
    return [{"topic": t, "question": nodes[t]} for t in adj[topic][:limit]]


def answer(question: str, kb: dict) -> dict:
    """Execute the composed chatbot function f = resolve ∘ fire ∘ evaluate ∘ preprocess."""
    word_set = preprocess(question, kb["synonym_map"], kb["stopwords"])
    assignment = evaluate(word_set, kb)
    fired = fire(assignment, kb)
    res = resolve(fired, kb)
    winner = res["winner"]
    if winner is not None:
        mp_text = f"Since {winner['formatted']} is True under v and rule {winner['id']} states ({winner['formatted']} → reply), by Modus Ponens conclude {winner['id']}'s reply."
    else:
        mp_text = "No antecedent A_j is True; Modus Ponens does not fire, so the fallback reply is returned."
    return {
        "question": question, "word_set": word_set, "assignment": assignment,
        "fired_rules": [r["id"] for r in fired], "winner": winner["id"] if winner else None,
        "winner_rule": winner, "reason": res["reason"], "reason_text": res["reason_text"],
        "modus_ponens": mp_text, "reply": res["reply"],
        "followups": suggest_followups(winner["topic"] if winner else None, kb),
    }


def verify_total_function(kb: dict) -> dict:
    """Verify Proof 1 (∀v ∃! reply) and compute domain, codomain, range, injectivity, and surjectivity."""
    mapping = {
        tuple(v[k] for k in kb["keywords"]): (resolve(fire(v, kb), kb)["winner"] or {}).get("id", "FALLBACK")
        for v in all_assignments(kb["keywords"])
    }
    codomain = {r["id"] for r in kb["rules"]} | {"FALLBACK"}
    report = analyze_function(mapping, codomain)
    report["all_assignments_have_unique_reply"] = len(mapping) == 2 ** len(kb["keywords"])
    return report


def verify_no_cycles_after_merge(kb: dict) -> dict:
    """Verify Proof 3 (by contradiction): merging equivalent rules produces an acyclic specificity DAG."""
    dag = build_rule_dag(kb["rules"], kb["keywords"])
    return {
        "merged_groups": dag["merged_groups"], "num_classes": len(dag["nodes"]),
        "is_acyclic": dag["is_dag"], "topological_order": dag["topological_order"],
    }
