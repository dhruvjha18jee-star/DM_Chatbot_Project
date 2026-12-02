# Discrete Mathematics Concepts Guide (Plain-English Reference)

Every concept from our syllabus (ECS211 / EAI211) explained in 3–5 simple sentences, with the exact file, function, and live example from our FAQ chatbot.

---

## Module 1: Logic and Proofs

### 1. Propositions & Logical Connectives (`¬, ∧, ∨, →, ↔`)
A proposition is a statement that is strictly either True or False. In our chatbot, each of the 7 keywords creates an atomic proposition like `fee = "fee is in the user's question"`. We combine these atoms using NOT (`¬`), AND (`∧`), OR (`∨`), IMPLIES (`→`), and IFF (`↔`) to express precise FAQ rules such as `R6: deadline ∧ (exam ∨ scholarship)`.
- **Code:** `chatbot/logic.py` → `tokenize()`, `parse()`, `eval_tree()`
- **Project example:** Rule `R3` is `fee ∧ ¬deadline`, which is True only when `fee` is present and `deadline` is absent.

### 2. Truth Tables & Formula Classification
A truth table lists every possible combination of True/False values for the input atoms and calculates whether the compound formula is True or False in each row. If a formula is always True it is a **tautology**; if always False it is a **contradiction**; if sometimes True and sometimes False it is a **contingency**. Every healthy FAQ rule must be a contingency—a tautology would fire on every query, and a contradiction would never fire.
- **Code:** `chatbot/logic.py` → `truth_table()`, `classify_formula()`; `chatbot/analyzer.py` → `rule_truth_table()`, `classify_all_rules()`
- **Project example:** Rule `R6` has 8 local truth-table rows and evaluates to True on 3 of them (48 of 128 global assignments), so it is a contingency.

### 3. Logical Equivalence & Standard Laws
Two formulas are logically equivalent ($A \equiv B$) if they produce the exact same truth value on every single truth-table row. Standard laws like De Morgan's Laws, Distributive Law, Absorption Law, and the Implication Law ($p \to q \equiv \neg p \lor q$) allow rewriting formulas without changing their meaning. Our analyzer uses truth tables to catch accidental duplicate rules written in different syntactic forms.
- **Code:** `chatbot/logic.py` → `are_equivalent()`, `verify_logical_laws()`; `chatbot/analyzer.py` → `find_equivalent_rules()`
- **Project example:** `R1` (`fee ∧ deadline`) and `R12` (`¬(¬fee ∨ ¬deadline)`) look completely different, yet are logically equivalent by De Morgan's Law across all 128 assignments.

### 4. Conditional, Converse, Inverse & Contrapositive
Every chatbot rule has the implication form $A \to B$ ("if condition $A$ holds, then give reply $B$"). Its **converse** is $B \to A$, its **inverse** is $\neg A \to \neg B$, and its **contrapositive** is $\neg B \to \neg A$. Crucially, a conditional is always logically equivalent to its contrapositive, but NOT to its converse or inverse.
- **Code:** `chatbot/logic.py` → `rule_variants()`, `verify_logical_laws()`
- **Project example:** For `R6`, the contrapositive is `¬(Reply_R6) → ¬(deadline ∧ (exam ∨ scholarship))`.

### 5. Canonical CNF and DNF
Disjunctive Normal Form (DNF) writes a formula as an OR of AND-clauses (one minterm per True row of the truth table). Conjunctive Normal Form (CNF) writes a formula as an AND of OR-clauses (one maxterm per False row). Converting rules into normal forms makes automated comparison and SAT-solver integration straightforward.
- **Code:** `chatbot/logic.py` → `to_dnf()`, `to_cnf()`
- **Project example:** For `R6`, DNF has 3 minterms (matching the 3 True rows) and CNF has 5 maxterms (matching the 5 False rows); both are verified equivalent to `R6`.

### 6. Modus Ponens (Rule of Inference)
Modus Ponens states: if $A$ is True and $A \to B$ is True, then we can validly conclude $B$. This is the inference rule that actually fires chatbot replies whenever a rule condition evaluates to True under the current question's truth assignment. Explain Mode prints this deduction step explicitly in English after every reply.
- **Code:** `chatbot/engine.py` → `fire()`, `answer()`
- **Project example:** When `fee=T, deadline=T, scholarship=T`, `R2`'s condition is True and `R2` states `condition → reply`, so by Modus Ponens the bot concludes `R2`'s reply.

### 7. Predicate Logic & Quantifiers (`∃`, `∀`, `∃!`)
Predicate logic extends propositional logic with variables and quantifiers: "there exists" ($\exists$), "for all" ($\forall$), and "there exists a unique" ($\exists!$). We define keyword membership as the existential predicate $\text{contains}(q, k) \equiv \exists w \in W(q): w = k$. We also state deterministic chatbot behaviour as $\forall v \in \{T, F\}^7 \; \exists! \text{ reply}$ ("every possible input produces exactly one reply").
- **Code:** `chatbot/preprocess.py` → `contains()`; `chatbot/engine.py` → `verify_total_function()`
- **Project example:** `contains({"hostel", "rooms"}, "hostel")` returns `True` because there exists a word `w = "hostel"` in $W(q)$.

### 8. Three Formal Proof Techniques (Cases, Structural Induction, Contradiction)
- **Proof by Cases (Total Function):** Splitting into 0 fired rules (fallback), 1 fired rule (unique), or $\ge 2$ fired rules (acyclic specificity + distinct priorities) proves $\forall v\; \exists! \text{ reply}$. Verified in `chatbot/engine.py` → `verify_total_function()`.
- **Structural Induction:** Showing that base-case atoms match $v(k)$ and every connective node combines child results using its truth-table definition proves recursive tree evaluation always matches truth-table semantics. Verified in `chatbot/logic.py` → `verify_structural_induction()`.
- **Proof by Contradiction:** Assuming a cycle exists in strict rule specificity implies two distinct classes imply each other, forcing them to be logically equivalent—a contradiction since equivalents were merged. Verified in `chatbot/engine.py` → `verify_no_cycles_after_merge()`.

---

## Module 2: Set Theory (Sets, Relations, Functions)

### 9. Sets, Set Operations & Power Set $\mathcal{P}(K)$
A set is an unordered collection of unique elements, meaning duplicates and word order do not matter. Cleaning a question produces the canonical word set $W(q)$, and our fixed keyword universe is $K$ with $|K| = 7$. The power set $\mathcal{P}(K)$ contains all $2^7 = 128$ possible subsets of keywords, matching the 128 possible truth assignments one-to-one, while Venn diagrams visualize how rule model sets overlap.
- **Code:** `chatbot/preprocess.py` → `preprocess()`, `set_operations()`, `power_set()`; `chatbot/analyzer.py` → `venn3_counts()`
- **Project example:** Both `"tuition fee fee?"` and `"fees tuition"` produce the same set `W(q) = {"fee"}`.

### 10. Equivalence Relations & Partitions (Synonyms)
A relation is an equivalence relation if it is reflexive ($x \sim x$), symmetric ($x \sim y \implies y \sim x$), and transitive ($x \sim y \land y \sim z \implies x \sim z$). Every equivalence relation splits its domain into non-overlapping equivalence classes called a partition. Our 41 vocabulary words form an equivalence relation partitioned into 7 disjoint synonym classes, ensuring any synonym maps cleanly to one canonical keyword.
- **Code:** `chatbot/relations.py` → `build_synonym_relation()`, `check_equivalence_relation()`, `equivalence_classes()`
- **Project example:** `[fee] = {challan, dues, fee, fees, payment, tuition}` — every pair in this class is related, and no word appears in two classes.

### 11. Partial Orders & Hasse Diagrams (Rule Specificity)
A partial order (poset) is reflexive, **antisymmetric** ($a \preceq b \land b \preceq a \implies a = b$), and transitive. Rule $R_j$ is at least as specific as $R_k$ ($R_j \preceq R_k$) when $A_j \Rightarrow A_k$. Once equivalent rules (`R1 ≡ R12`) are merged, specificity becomes a valid partial order, and its Hasse diagram draws only direct "cover" edges (omitting self-loops and transitive shortcuts like `R2 ⇒ R4`).
- **Code:** `chatbot/relations.py` → `merge_equivalent_rules()`, `build_specificity_relation()`, `check_partial_order()`, `hasse_edges()`
- **Project example:** Because `R2 ⇒ R1` and `R1 ⇒ R4`, the Hasse diagram draws `R2 → R1` and `R1 → R4` and omits the redundant shortcut `R2 → R4`.

### 12. Functions, Injectivity, Surjectivity & Composition
A function assigns every domain input to exactly one codomain output. It is **injective (1-to-1)** if distinct inputs always give distinct outputs, and **surjective (onto)** if every codomain element is actually reached. Function composition chains smaller functions together: our entire chatbot is `f = resolve ∘ fire ∘ evaluate ∘ preprocess`.
- **Code:** `chatbot/relations.py` → `analyze_function()`; `chatbot/engine.py` → `answer()`, `verify_total_function()`
- **Project example:** The synonym map `s: V → K` is surjective (all 7 keywords hit) but not injective (`tuition` and `dues` both map to `fee`). The chatbot `f` is neither injective (128 inputs > 13 outputs) nor surjective (`R4`, `R8`, `R12` are shadowed and never win).

---

## Module 3: Combinatorics & Discrete Probability

### 13. Counting Principles ($2^n$, $C(n,k)$, $P(n,k)$)
The Product Rule states that $n$ independent binary choices yield $2^n$ outcomes ($2^7 = 128$ assignments). Combinations $C(n, k)$ count unordered selections of $k$ keywords (e.g., $C(7, 2) = 21$ possible 2-keyword AND rules). Permutations $P(m, k)$ count ordered lists, such as $P(12, 3) = 1320$ ways to pick and rank a top-3 priority list of rules.
- **Code:** `chatbot/analyzer.py` → `combinatorics_summary()`
- **Project example:** Fixing $k$ distinct literals in a conjunctive rule leaves $7 - k$ free variables, giving $2^{7-k}$ satisfying assignments by the Product Rule.

### 14. Principle of Inclusion–Exclusion (PIE) & Coverage
When counting the size of a union of overlapping sets, simply adding their sizes double-counts the intersections; PIE corrects this by alternately adding odd-sized intersections and subtracting even-sized intersections. We use PIE in two places: analytically counting each rule's models (verified equal to brute-force enumeration on all 12 rules) and computing total rule-base coverage.
- **Code:** `chatbot/analyzer.py` → `count_models_formula()`, `coverage_analysis()`
- **Project example:** Over our 6 maximal rules, PIE sums `288 − 256 + 108 − 18 + 0 − 0 = 122` covered assignments, leaving exactly `128 − 122 = 6` fallback assignments.

### 15. Discrete & Conditional Probability (Uniform Model)
Assuming all $2^7 = 128$ truth assignments are equally likely (each with probability $1/128$), the probability that a rule fires is simply $|\text{models}(A_j)| / 128$. Conditional probability $P(A \mid B) = |\text{models}(A \land B)| / |\text{models}(B)|$ restricts the sample space to assignments where $B$ is already True.
- **Code:** `chatbot/analyzer.py` → `probability_table()`, `conditional_probability()`
- **Project example:** $P(R1 \text{ fires}) = 32/128 = 0.25$, while given that `fee` is True, $P(R1 \mid \text{fee}) = 32/64 = 0.50$.

---

## Module 4: Graph Theory

### 16. Expression Trees & Tree Traversals
A tree is a connected acyclic graph where $|E| = |V| - 1$. Every rule condition is parsed into a rooted expression tree whose internal nodes are connectives and leaves are keywords. Pre-order visits Root–Left–Right, In-order visits Left–Root–Right, and Post-order visits Left–Right–Root—which naturally feeds a stack evaluator because child values are computed before their parent operator.
- **Code:** `chatbot/graphs.py` → `preorder()`, `inorder()`, `postorder()`, `eval_postorder()`, `tree_nodes_and_edges()`
- **Project example:** For `R6`, post-order is `deadline exam scholarship ∨ ∧` (5 vertices, 4 edges).

### 17. Directed Acyclic Graphs (DAGs), Matrices & Degrees
A directed graph stores one-way arrows between vertices and can be represented as an adjacency list or a binary $|V| \times |V|$ adjacency matrix. Every vertex has an in-degree (incoming arrows) and out-degree (outgoing arrows), and their sums always equal $|E|$. Our rule-dependency graph (edge $R_j \to R_k$ whenever $A_j \Rightarrow A_k$) is verified acyclic (a DAG) via Kahn's topological sort.
- **Code:** `chatbot/graphs.py` → `build_rule_dag()`
- **Project example:** Across 11 merged rule classes, the DAG has 7 directed edges; `R2` has out-degree 3 (`R1, R4, R6`), `R4` has in-degree 3 (`R1, R2, R3`), and $\sum d^- = \sum d^+ = 7$.

### 18. Conversation Graph, Connectivity, BFS, DFS & Shortest Paths
An undirected graph links related FAQ topics so the chatbot can recommend helpful next questions. Breadth-First Search (BFS) explores level by level, producing both a spanning tree ($|E| = |V| - 1 = 6$ edges) and guaranteed shortest unweighted paths between topics; Depth-First Search (DFS) explores as far as possible along each branch before backtracking. Checking connected components proves whether any topic is isolated.
- **Code:** `chatbot/graphs.py` → `build_conversation_adj()`, `bfs()`, `dfs()`, `check_connectivity()`, `shortest_path()`
- **Project example:** Our 7-topic conversation graph has 1 connected component (0 isolated topics), and BFS finds the shortest path `scholarship → deadline → exam → library` (length 3 edges).
