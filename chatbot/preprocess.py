"""Module 2 (Sets & Predicates): Word-set preprocessing, synonyms, and set operations."""

import re
from itertools import combinations


def build_synonym_map(synonym_classes: dict[str, list[str]]) -> dict[str, str]:
    """Build the synonym function s: V -> K mapping each word to its canonical keyword."""
    mapping = {}
    for canonical, words in synonym_classes.items():
        for word in words:
            w = word.lower()
            if w in mapping and mapping[w] != canonical:
                raise ValueError(f"Word {w!r} appears in two synonym classes!")
            mapping[w] = canonical
    return mapping


def preprocess(question: str, synonym_map: dict[str, str], stopwords: set[str] | list[str]) -> set[str]:
    """Clean question q into the mathematical set W(q) of canonical words."""
    stop = set(stopwords)
    words = re.findall(r"[a-z]+", question.lower())
    return {synonym_map.get(w, w) for w in words if w not in stop}


def contains(word_set: set[str], keyword: str) -> bool:
    """Evaluate the existential predicate contains(q, k) ≡ ∃w ∈ W(q): w = k."""
    return any(w == keyword for w in word_set)


def to_assignment(word_set: set[str], keywords: list[str]) -> dict[str, bool]:
    """Construct the truth assignment v: K -> {True, False} from word set W(q)."""
    return {k: contains(word_set, k) for k in keywords}


def set_operations(set_a: set, set_b: set, universe: set) -> dict[str, set]:
    """Compute union, intersection, difference, symmetric difference, and complements of sets."""
    return {
        "union": set_a | set_b, "intersection": set_a & set_b,
        "difference_a_minus_b": set_a - set_b, "difference_b_minus_a": set_b - set_a,
        "symmetric_difference": set_a ^ set_b,
        "complement_a": universe - set_a, "complement_b": universe - set_b,
    }


def power_set(elements) -> list[frozenset]:
    """Generate the power set P(S) containing all 2^|S| subsets of a finite set S."""
    items = list(elements)
    return [frozenset(c) for r in range(len(items) + 1) for c in combinations(items, r)]
