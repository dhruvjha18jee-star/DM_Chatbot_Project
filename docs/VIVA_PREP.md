# Viva Preparation: 27 Likely Questions & Short Model Answers

Organized from **Discrete Mathematics (Q1–Q16)** to **Code & Implementation (Q17–Q21)** to **Design Choices & Limitations (Q22–Q27)**. Keep answers direct, honest, and backed by our real numbers.

---

## Part 1: Discrete Mathematics Questions (Modules 1–4)

### Q1. How is a user's question converted into propositional logic in your system?
We clean the question into a set of canonical words $W(q)$ by lowercasing, stripping punctuation, removing stopwords, and replacing synonyms. Each keyword $k_i \in K$ ($|K| = 7$) becomes an atomic proposition $p_i = \text{``}k_i \in W(q)\text{''}$, giving a truth assignment $v: K \to \{T, F\}$.

### Q2. Write the predicate-logic form of `contains(q, k)` and explain what the quantifier means.
$\text{contains}(q, k) \equiv \exists w \in W(q): w = k$. The existential quantifier $\exists$ means there must be at least one canonical word $w$ inside the preprocessed word set $W(q)$ equal to keyword $k$.

### Q3. How does Modus Ponens work in your chatbot?
Every rule in `rules.json` is an implication $A_j \to B_j$. When a rule's condition $A_j$ evaluates to `True` under the question's truth assignment $v$, Modus Ponens ($A_j,\; A_j \to B_j \vdash B_j$) lets us validly infer the reply $B_j$.

### Q4. What is the difference between the converse and contrapositive of rule R6? Which one is logically equivalent to R6?
For $A \to B$, the **converse** is $B \to A$ (not equivalent) and the **contrapositive** is $\neg B \to \neg A$ (always logically equivalent to $A \to B$). Our `logic.verify_logical_laws()` confirms $(p \to q) \equiv (\neg q \to \neg p)$ via truth table.

### Q5. Are any of your 12 rules tautologies or contradictions? Why would that be bad?
No—all 12 rules are **contingencies**. A tautology rule would fire on every single question (including nonsense), while a contradiction rule could never fire at all (dead code).

### Q6. Explain how your analyzer detects the redundant rule pair `R1` and `R12`.
`R1` is `fee ∧ deadline` and `R12` is `¬(¬fee ∨ ¬deadline)`. By De Morgan's Law, they evaluate to the exact same truth value on all $2^7 = 128$ assignments, which `logic.are_equivalent` and `analyzer.find_equivalent_rules` detect exhaustively across every rule pair.

### Q7. Walk through Proof 1: how do you know the chatbot is a total function ($\forall v\; \exists! \text{ reply}$)?
By **proof by cases** on how many rules fire: (1) if 0 fire, fallback returns 1 reply; (2) if 1 fires, that rule wins uniquely; (3) if $\ge 2$ fire, the acyclic specificity order leaves at least one most-specific rule, and distinct numeric priorities pick exactly one winner. Verified exhaustively on all 128/128 assignments in `engine.verify_total_function()`.

### Q8. Walk through Proof 2: how does structural induction validate your expression tree?
Base case: an atom leaf $k$ returns $v(k)$, matching its semantic value. Inductive step: assuming left/right subtrees evaluate accurately, the parent operator applies the exact truth-table rule for $\neg, \land, \lor, \to, \leftrightarrow$. Verified across all 12 rules × 128 assignments in `logic.verify_structural_induction()`.

### Q9. Walk through Proof 3: prove by contradiction that specificity has no cycles after merging equivalents.
Suppose a cycle $[R_{a_1}] \prec [R_{a_2}] \prec \dots \prec [R_{a_1}]$ existed. By transitivity of implication ($\Rightarrow$), we get both $A_{a_1} \Rightarrow A_{a_2}$ and $A_{a_2} \Rightarrow A_{a_1}$, meaning $A_{a_1} \equiv A_{a_2}$. Thus they belong to the same equivalence class—contradicting strict specificity $\prec$ between distinct classes! Verified via Kahn's topological sort on all 11 merged classes.

### Q10. Why is the synonym relation an equivalence relation, whereas rule specificity is a partial order?
Synonyms are **reflexive, symmetric, and transitive** (if `tuition ~ fee` then `fee ~ tuition`), so they partition the 41 vocabulary words into 7 equivalence classes. Specificity ($A_j \Rightarrow A_k$) is **reflexive, antisymmetric, and transitive** (after merging equivalents), because `fee ∧ deadline ⇒ fee` does NOT mean `fee ⇒ fee ∧ deadline`.

### Q11. What happens to antisymmetry BEFORE you merge `R1` and `R12`?
Antisymmetry **fails**! Because `R1 ⇒ R12` and `R12 ⇒ R1`, yet `R1 ≠ R12`. Our test `test_specificity_partial_order_and_hasse` explicitly checks `antisymmetric == False` before merging and `antisymmetric == True` after merging into 11 classes.

### Q12. What edges are removed when turning the specificity relation into a Hasse diagram?
A Hasse diagram removes all reflexive self-loops $(R_i, R_i)$ and all transitive shortcut edges $(a, c)$ whenever an intermediate $b$ exists with $a \prec b \prec c$. In our project, `R2 ⇒ R1` and `R1 ⇒ R4`, so the transitive edge `R2 → R4` is present in the Rule DAG (7 edges) but omitted in the Hasse diagram (6 cover edges).

### Q13. Is the chatbot function $f$ injective (1-to-1)? Is it surjective (onto)?
- **Not injective:** The domain has $2^7 = 128$ truth assignments while the codomain has only 13 possible replies (12 rules + fallback), so by the Pigeonhole Principle multiple assignments map to the same reply.
- **Not surjective:** Rules `R4` (`fee`), `R8` (`exam`), and `R12` (duplicate of `R1`) never win because stricter/higher-priority rules always beat them. So the range has size 10, strictly smaller than the codomain of size 13.

### Q14. Explain how you counted every rule's models TWO ways and checked coverage with Inclusion–Exclusion.
Way 1 enumerates all 128 truth assignments. Way 2 expands a rule into literal conjunctions and applies the Product Rule ($2^{n-k}$) plus Inclusion–Exclusion (e.g., for `R6`: $2^5 + 2^5 - 2^4 = 48$). For coverage, running Inclusion–Exclusion over the 6 maximal rules sums $288 - 256 + 108 - 18 + 0 - 0 = 122$ covered assignments (95.31%) and $6$ fallback assignments (4.69%), matching enumeration identically.

### Q15. What does $P(R1 \mid \text{fee}) = 0.50$ mean, and what probability assumption did you make?
Under the **uniform assumption** (all 128 assignments equally likely, $1/128$ each), `fee` holds in 64 assignments and `fee ∧ deadline` (`R1`) holds in 32 of those 64, so $P(R1 \mid \text{fee}) = 32/64 = 0.50$. We explicitly state this is a theoretical uniform model, not empirical campus query traffic.

### Q16. Why do we use post-order traversal to evaluate a parse tree, and what theorem does your BFS spanning tree verify?
Post-order visits Left child, Right child, then Operator—so operands are always computed and pushed on the stack before their parent connective runs. For our connected 7-topic conversation graph, the BFS spanning tree from `fee` has $|V| = 7$ nodes and $|E| = 6 = |V| - 1$ edges, and finds the shortest path `scholarship → deadline → exam → library` (3 edges).

---

## Part 2: Code & Implementation Questions (Q17–Q21)

### Q17. Why did you keep all 6 core modules strictly standard-library only?
So every Discrete Mathematics algorithm—recursive-descent parsing, truth tables, poset checks, Inclusion–Exclusion, BFS/DFS, and Kahn's DAG check—is visible in plain, readable Python instead of hidden inside a third-party black box.

### Q18. How are expression trees stored in `chatbot/logic.py`?
As simple Python dictionaries without unnecessary classes: atoms are `{"op": "ATOM", "name": "fee"}`, negations are `{"op": "NOT", "child": ...}`, and binary connectives are `{"op": "AND", "left": ..., "right": ...}`. Any first-year student can print and inspect them directly.

### Q19. How does `engine.resolve()` decide the winner when multiple rules fire?
First it filters out any firing rule $R_j$ that is strictly dominated by another firing rule $R_k$ (meaning $R_k \Rightarrow R_j$ and $R_j \not\Rightarrow R_k$). Then it sorts the surviving maximally specific rules by their numeric `priority` field (smaller number wins), guaranteeing a unique deterministic winner.

### Q20. What happens if someone adds a new rule to `chatbot/rules.json`?
Because rules, keywords, synonyms, and the conversation graph live entirely in `rules.json` (zero hard-coded logic rules), restarting the CLI, web UI, or `pytest` automatically parses the new rule, updates the specificity poset, recalculates coverage, and flags any new equivalence or contradiction!

### Q21. What do your 29 `pytest` tests actually verify?
They test every module thoroughly, including exhaustive checks over all $2^7 = 128$ truth assignments: CNF/DNF equivalence, Proofs 1–3, synonym equivalence axioms, partial-order axioms before/after merging, two-way counting agreement on all 12 rules, PIE vs enumeration coverage, post-order evaluation on all 12 × 128 cases, API integration, and 20 end-to-end FAQ queries.

---

## Part 3: Design Choices & Limitations (Q22–Q27)

### Q22. Why didn't you include `IMPLIES (→)` inside the FAQ rule conditions themselves?
Our parser fully supports `→` and `↔`, and we use `→` for entailment ($A_j \Rightarrow A_k$) and rule variants. However, an FAQ rule like `fee → deadline` is vacuously True whenever `fee` is False, meaning it would mistakenly fire on unrelated questions like `"Where is the cafeteria?"`!

### Q23. Why did you keep shadowed rules (`R4`, `R8`) and a duplicate rule (`R12`) in `rules.json`?
Intentionally, for pedagogical auditing! `R12` proves our truth-table analyzer catches real De Morgan duplicates and explains why equivalent rules must be merged before building a partial order. `R4` and `R8` demonstrate a 3-level Hasse chain (`R2 ⇒ R1 ⇒ R4`) and give a concrete example of why `f` is not surjective.

### Q24. Why does `"I do not want hostel"` still set `hostel = True` in your chatbot?
Honest limitation: our preprocessing builds a bag-of-words set $W(q)$ and drops stopwords, so `¬hostel` in our logic means *"the keyword `hostel` is absent from $W(q)$"*, not grammatical English negation. Handling grammatical negation would require syntactic dependency parsing in future work.

### Q25. What happens if the university expands from 7 keywords to 50 keywords?
Truth tables grow as $T(n) = 2^n$, so $2^{50} \approx 10^{15}$ rows would become infeasible. To scale, we would replace truth-table enumeration with a SAT solver (checking whether $A_j \land \neg A_k$ is unsatisfiable for entailment) or Binary Decision Diagrams (BDDs), while keeping the exact same propositional logic model.

### Q26. Why are all FAQ replies prefixed with `[sample]`?
To maintain strict academic integrity—we did not invent fake Chanakya University fee figures, exam dates, or phone numbers. Anyone deploying the system only needs to edit the reply strings in `chatbot/rules.json`.

### Q27. How did you use AI tools responsibly in this project?
We used Antigravity (Google Gemini) to help draft code, tests, screenshots, and report formatting, logged every prompt verbatim in `docs/PROMPT_LOG.md` and Section 13 of the report, verified every mathematical claim and number by running our own automated test suite, and studied every module via `CONCEPTS.md` and our internal study deck so every team member can explain the maths and code independently.
