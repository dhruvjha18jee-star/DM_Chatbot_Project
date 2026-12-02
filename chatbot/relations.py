"""Module 2 (Relations & Functions): Equivalence relations, partial orders, Hasse diagrams, and functions."""

from chatbot.logic import are_equivalent, implies


def build_synonym_relation(synonym_classes: dict[str, list[str]]) -> tuple[set[str], set[tuple[str, str]]]:
    """Build the binary synonym relation R ⊆ V × V from disjoint synonym classes."""
    vocab, pairs = set(), set()
    for words in synonym_classes.values():
        cleaned = [w.lower() for w in words]
        vocab.update(cleaned)
        pairs.update((u, v) for u in cleaned for v in cleaned)
    return vocab, pairs


def check_equivalence_relation(domain: set, pairs: set[tuple]) -> dict[str, bool]:
    """Verify reflexive, symmetric, and transitive axioms of an equivalence relation."""
    reflexive = all((x, x) in pairs for x in domain)
    symmetric = all((y, x) in pairs for (x, y) in pairs)
    adj = {x: set() for x in domain}
    for x, y in pairs:
        adj[x].add(y)
    transitive = all((x, z) in pairs for x, y in pairs for z in adj[y])
    return {"reflexive": reflexive, "symmetric": symmetric, "transitive": transitive, "is_equivalence": reflexive and symmetric and transitive}


def equivalence_classes(domain: set, pairs: set[tuple]) -> list[frozenset]:
    """Partition a domain into disjoint equivalence classes [x] = {y : (x, y) ∈ R}."""
    seen, classes = set(), []
    for x in sorted(domain):
        if x not in seen:
            eq_class = frozenset(y for (a, y) in pairs if a == x)
            classes.append(eq_class)
            seen.update(eq_class)
    return classes


def merge_equivalent_rules(rules: list[dict], keywords: list[str]) -> tuple[list[dict], dict[str, list[str]]]:
    """Collapse logically equivalent rules into equivalence classes so specificity is antisymmetric."""
    reps, groups = [], {}
    for rule in rules:
        matched = next((rep["id"] for rep in reps if are_equivalent(rule["condition"], rep["condition"], keywords)), None)
        if matched is not None:
            groups[matched].append(rule["id"])
        else:
            reps.append(rule)
            groups[rule["id"]] = [rule["id"]]
    return reps, groups


def build_specificity_relation(rules: list[dict], keywords: list[str]) -> set[tuple[str, str]]:
    """Build the specificity relation {(Rj, Rk) : Aj ⇒ Ak} over a rule set."""
    return {(rj["id"], rk["id"]) for rj in rules for rk in rules if implies(rj["condition"], rk["condition"], keywords)}


def check_partial_order(elements: list[str], pairs: set[tuple[str, str]]) -> dict[str, bool]:
    """Verify reflexive, antisymmetric, and transitive axioms of a partial order (poset)."""
    elem_set = set(elements)
    reflexive = all((x, x) in pairs for x in elem_set)
    antisymmetric = all(x == y for (x, y) in pairs if (y, x) in pairs)
    adj = {x: set() for x in elem_set}
    for x, y in pairs:
        adj[x].add(y)
    transitive = all((x, z) in pairs for x, y in pairs for z in adj[y])
    return {"reflexive": reflexive, "antisymmetric": antisymmetric, "transitive": transitive, "is_partial_order": reflexive and antisymmetric and transitive}


def hasse_edges(elements: list[str], pairs: set[tuple[str, str]]) -> list[tuple[str, str]]:
    """Compute Hasse diagram cover edges by removing reflexive loops and transitive shortcuts."""
    strict = {(a, b) for (a, b) in pairs if a != b}
    return sorted(
        (a, c) for (a, c) in strict
        if not any((a, b) in strict and (b, c) in strict for b in elements if b != a and b != c)
    )


def analyze_function(mapping: dict, codomain: set) -> dict:
    """Analyze a finite function's domain, codomain, range, injectivity, and surjectivity."""
    range_set, seen, collision = set(mapping.values()), {}, None
    for inp, out in mapping.items():
        if out in seen and collision is None:
            collision = (seen[out], inp, out)
        seen[out] = inp
    missing = codomain - range_set
    return {
        "domain_size": len(mapping), "codomain_size": len(codomain), "range_size": len(range_set),
        "range": range_set, "is_injective": collision is None, "non_injective_witness": collision,
        "is_surjective": len(missing) == 0, "unreached_codomain": missing,
    }
