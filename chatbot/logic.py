"""Module 1: Propositional logic, expression trees, truth tables, and CNF/DNF."""

import re
from itertools import product

OP_MAP = {
    "NOT": "NOT", "~": "NOT", "¬": "NOT", "!": "NOT",
    "AND": "AND", "&": "AND", "∧": "AND",
    "OR": "OR", "|": "OR", "∨": "OR",
    "IMPLIES": "IMPLIES", "->": "IMPLIES", "→": "IMPLIES",
    "IFF": "IFF", "<->": "IFF", "↔": "IFF",
}
SYMBOLS = {"NOT": "¬", "AND": "∧", "OR": "∨", "IMPLIES": "→", "IFF": "↔"}
_TOKEN_RE = re.compile(r"<->|->|[()¬∧∨→↔~!&|]|[A-Za-z0-9_]+|\S")


def tokenize(formula: str) -> list[str]:
    """Split a propositional formula string into connective, parenthesis, and atom tokens."""
    tokens = []
    for raw in _TOKEN_RE.findall(formula):
        if raw in ("(", ")"):
            tokens.append(raw)
        elif raw.upper() in OP_MAP:
            tokens.append(OP_MAP[raw.upper()])
        else:
            tokens.append(OP_MAP.get(raw, raw.lower()))
    return tokens


def parse(formula: str) -> dict:
    """Parse a propositional formula into a recursive expression tree (AST)."""
    tokens, pos = tokenize(formula), [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def eat(expected=None):
        tok = peek()
        if expected is not None and tok != expected:
            raise ValueError(f"Expected {expected!r}, got {tok!r}")
        pos[0] += 1
        return tok

    def parse_iff():
        node = parse_implies()
        while peek() == "IFF":
            eat("IFF")
            node = {"op": "IFF", "left": node, "right": parse_implies()}
        return node

    def parse_implies():
        node = parse_or()
        if peek() == "IMPLIES":
            eat("IMPLIES")
            node = {"op": "IMPLIES", "left": node, "right": parse_implies()}
        return node

    def parse_or():
        node = parse_and()
        while peek() == "OR":
            eat("OR")
            node = {"op": "OR", "left": node, "right": parse_and()}
        return node

    def parse_and():
        node = parse_not()
        while peek() == "AND":
            eat("AND")
            node = {"op": "AND", "left": node, "right": parse_not()}
        return node

    def parse_not():
        if peek() == "NOT":
            eat("NOT")
            return {"op": "NOT", "child": parse_not()}
        if peek() == "(":
            eat("(")
            node = parse_iff()
            eat(")")
            return node
        tok = eat()
        if tok is None or tok in (")", "AND", "OR", "IMPLIES", "IFF"):
            raise ValueError(f"Unexpected token {tok!r} in {formula!r}")
        return {"op": "ATOM", "name": tok}

    tree = parse_iff()
    if pos[0] != len(tokens):
        raise ValueError(f"Unexpected trailing tokens: {tokens[pos[0]:]}")
    return tree


def _tree(expr) -> dict:
    """Return an expression tree whether given a formula string or an already-parsed node."""
    return parse(expr) if isinstance(expr, str) else expr


def format_tree(node: dict) -> str:
    """Format an expression tree using standard propositional logic symbols (¬, ∧, ∨, →, ↔)."""
    op = node["op"]
    if op == "ATOM":
        return node["name"]
    if op == "NOT":
        inner = format_tree(node["child"])
        return f"¬{inner}" if (node["child"]["op"] in ("ATOM", "NOT") or (inner.startswith("(") and inner.endswith(")"))) else f"¬({inner})"
    return f"({format_tree(node['left'])} {SYMBOLS[op]} {format_tree(node['right'])})"


def atoms_in_tree(expr) -> list[str]:
    """Collect the sorted list of atomic propositions occurring in a propositional formula."""
    node = _tree(expr)
    if node["op"] == "ATOM":
        return [node["name"]]
    if node["op"] == "NOT":
        return atoms_in_tree(node["child"])
    return sorted(set(atoms_in_tree(node["left"])) | set(atoms_in_tree(node["right"])))


def _apply_binary(op: str, left: bool, right: bool) -> bool:
    """Evaluate a single binary propositional connective from its truth-table definition."""
    if op == "AND":
        return left and right
    if op == "OR":
        return left or right
    if op == "IMPLIES":
        return (not left) or right
    if op == "IFF":
        return left == right
    raise ValueError(f"Unknown connective: {op}")


def eval_tree(expr, assignment: dict[str, bool]) -> bool:
    """Evaluate a propositional expression tree under truth assignment v: K -> {True, False}."""
    node = _tree(expr)
    if node["op"] == "ATOM":
        return bool(assignment[node["name"]])
    if node["op"] == "NOT":
        return not eval_tree(node["child"], assignment)
    return _apply_binary(node["op"], eval_tree(node["left"], assignment), eval_tree(node["right"], assignment))


def all_assignments(keywords: list[str]) -> list[dict[str, bool]]:
    """Enumerate all 2^n truth assignments over the keyword set K."""
    return [dict(zip(keywords, bits)) for bits in product((False, True), repeat=len(keywords))]


def truth_table(expr, keywords: list[str]) -> list[tuple[dict[str, bool], bool]]:
    """Generate the complete truth table of a propositional formula over keywords K."""
    t = _tree(expr)
    return [(v, eval_tree(t, v)) for v in all_assignments(keywords)]


def classify_formula(expr, keywords: list[str]) -> str:
    """Classify a propositional formula as a tautology, contradiction, or contingency."""
    vals = [res for _, res in truth_table(expr, keywords)]
    return "tautology" if all(vals) else ("contradiction" if not any(vals) else "contingency")


def are_equivalent(expr1, expr2, keywords: list[str]) -> bool:
    """Test logical equivalence (f1 ≡ f2) across all 2^n truth assignments."""
    t1, t2 = _tree(expr1), _tree(expr2)
    return all(eval_tree(t1, v) == eval_tree(t2, v) for v in all_assignments(keywords))


def implies(expr1, expr2, keywords: list[str]) -> bool:
    """Test logical implication (f1 ⇒ f2) by checking that f1 -> f2 is a tautology."""
    t1, t2 = _tree(expr1), _tree(expr2)
    return all((not eval_tree(t1, v)) or eval_tree(t2, v) for v in all_assignments(keywords))


def rule_variants(condition: str, conclusion: str) -> dict[str, str]:
    """Form the conditional, converse, inverse, and contrapositive of an implication A -> B."""
    a_sym = format_tree(parse(condition))
    return {
        "conditional": f"{a_sym} → {conclusion}",
        "converse": f"{conclusion} → {a_sym}",
        "inverse": f"¬({a_sym}) → ¬({conclusion})",
        "contrapositive": f"¬({conclusion}) → ¬({a_sym})",
    }


def to_dnf(expr, keywords: list[str] | None = None) -> str:
    """Convert a propositional formula into canonical Disjunctive Normal Form (DNF)."""
    t = _tree(expr)
    cols = keywords if keywords is not None else atoms_in_tree(t)
    terms = ["(" + " AND ".join(k if v[k] else f"NOT {k}" for k in cols) + ")" for v, res in truth_table(t, cols) if res]
    return " OR ".join(terms) if terms else "FALSE"


def to_cnf(expr, keywords: list[str] | None = None) -> str:
    """Convert a propositional formula into canonical Conjunctive Normal Form (CNF)."""
    t = _tree(expr)
    cols = keywords if keywords is not None else atoms_in_tree(t)
    clauses = ["(" + " OR ".join(f"NOT {k}" if v[k] else k for k in cols) + ")" for v, res in truth_table(t, cols) if not res]
    return " AND ".join(clauses) if clauses else "TRUE"


def verify_logical_laws() -> dict[str, bool]:
    """Verify De Morgan, distributive, absorption, implication, and contrapositive laws by truth table."""
    laws = {
        "De Morgan (AND)": ("NOT (p AND q)", "(NOT p) OR (NOT q)", ["p", "q"]),
        "De Morgan (OR)": ("NOT (p OR q)", "(NOT p) AND (NOT q)", ["p", "q"]),
        "Distributive": ("p AND (q OR r)", "(p AND q) OR (p AND r)", ["p", "q", "r"]),
        "Absorption": ("p OR (p AND q)", "p", ["p", "q"]),
        "Implication Law": ("p IMPLIES q", "(NOT p) OR q", ["p", "q"]),
        "Contrapositive Law": ("p IMPLIES q", "(NOT q) IMPLIES (NOT p)", ["p", "q"]),
    }
    return {name: are_equivalent(lhs, rhs, cols) for name, (lhs, rhs, cols) in laws.items()}


def verify_structural_induction(expr, keywords: list[str]) -> bool:
    """Verify Proof 2 (structural induction): tree evaluation equals bottom-up subformula evaluation."""
    root, post = _tree(expr), []

    def collect(node):
        if node["op"] == "NOT":
            collect(node["child"])
        elif node["op"] != "ATOM":
            collect(node["left"])
            collect(node["right"])
        post.append(node)

    collect(root)
    for v in all_assignments(keywords):
        sub = {}
        for n in post:
            if n["op"] == "ATOM":
                sub[id(n)] = bool(v[n["name"]])
            elif n["op"] == "NOT":
                sub[id(n)] = not sub[id(n["child"])]
            else:
                sub[id(n)] = _apply_binary(n["op"], sub[id(n["left"])], sub[id(n["right"])])
        if sub[id(root)] != eval_tree(root, v):
            return False
    return True
