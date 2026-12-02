# 10-Minute Live Demo Script

**Format:** Live program demo + mathematical explanation (no PPT submitted to faculty).  
**Before stepping up (2 minutes prior):**
1. Open Terminal 1 and run `.\.venv\Scripts\pytest -v` (confirm `29 passed`).
2. Open Terminal 2 and run `.\.venv\Scripts\streamlit run chatbot/app_web.py` so the browser tab is already open at `http://localhost:8501`.
3. Keep Terminal 1 visible for the quick CLI and `pytest` check at the end.

---

## Segment 1 (0:00 – 1:00 | 1 Minute): Problem & Mathematical Model
**Speaker:** `[MEMBER 1]`  
**Screen:** Streamlit Chatbot tab (top header & sidebar visible).

- **Say:** "Good morning/afternoon Sir. We built a Rule-Based University FAQ Chatbot powered explicitly by Modules 1–4 of Discrete Mathematics—not ad-hoc if/else string matching."
- **Point to sidebar:** "We have $n = 7$ canonical keywords (`fee`, `deadline`, `exam`, `hostel`, `scholarship`, `library`, `timetable`), which define $2^7 = 128$ possible truth assignments, and 12 propositional rules stored externally in `rules.json` with `[sample]` placeholder replies."
- **State the core model:** "Every question $q$ passes through a function composition $f = \text{resolve} \circ \text{fire} \circ \text{evaluate} \circ \text{preprocess}$: words become a canonical set $W(q)$, predicates `contains(q, k) ≡ ∃w ∈ W(q): w = k` build a truth assignment $v$, parse trees fire rules by Modus Ponens, and a specificity partial order picks a unique winner."

---

## Segment 2 (1:00 – 5:00 | 4 Minutes): Live Questions with Explain Mode
**Speaker:** `[MEMBER 2]`  
**Screen:** Streamlit Chatbot tab with **Explain Mode ON**. Type (or click quick buttons for) these exact 5 queries in order:

### Query 1 — Simple Single-Rule Match + Synonyms + Follow-ups (~40 sec)
- **Type:** `How do hostel rooms and mess work?`
- **Expected output:**
  - `W(q) = {hostel, rooms, work}` (note `mess` mapped to `hostel` via the synonym equivalence class!)
  - `Assignment v`: only `hostel = True (1)`
  - `Rules fired`: 1 (`R9: hostel ∧ ¬fee`) → **Winner: R9**
  - **Point out:** "Modus Ponens fires `R9`, and at the top we see 2 follow-up buttons (`[fee]` and `[timetable]`) pulled directly from adjacent edges of our Module 4 conversation graph."

### Query 2 — Multi-Rule Conflict Resolved by Strict Specificity (~60 sec)
- **Type:** `What is the lastdate for tuition dues with scholarship waiver?`
- **Expected output:**
  - `W(q) = {deadline, fee, scholarship}` (`lastdate → deadline`, `tuition/dues → fee`, `waiver → scholarship`)
  - `Rules fired`: **5 rules** (`R1, R2, R4, R6, R12`)
  - **Winner: R2** (`(fee ∧ deadline) ∧ scholarship`)
  - `Conflict Resolution`: `R2 is strictly more specific (Aj ⇒ Ak) than R1, R4, R6, R12.`
  - **Point out:** "Notice why logic beats if/else ordering: 5 rules matched, and our specificity partial order proved `R2` logically implies all four others, so `R2` wins automatically regardless of rule order in `rules.json`."

### Query 3 — Negation (`¬`) Rule (~45 sec)
- **Type:** `What is the tuition fee?`
- **Expected output:**
  - `W(q) = {fee}` (`fee = True`, `deadline = False`)
  - `Rules fired`: 2 (`R3: fee ∧ ¬deadline`, `R4: fee`)
  - **Winner: R3** (strictly more specific than `R4`)
  - **Point out:** "Because `deadline` is False, `¬deadline` is True, so `R3` fires and beats the broad rule `R4`."

### Query 4 — Disjunction (`∨`) Rule (~45 sec)
- **Type:** `When is the scholarship cutoff date?`
- **Expected output:**
  - `W(q) = {date, deadline, scholarship}` (`cutoff → deadline`)
  - `Rules fired`: 1 (`R6: deadline ∧ (exam ∨ scholarship)`) → **Winner: R6**
  - **Point out:** "Here `exam` is False, `scholarship` is True, so the OR subtree `(exam ∨ scholarship)` is True and `R6` fires."

### Query 5 — Fallback Condition (~40 sec)
- **Type:** `Where is the campus cafeteria?`
- **Expected output:**
  - `W(q) = {cafeteria, campus}`, all 7 keywords `False (0)`, **0 rules fired** → **FALLBACK**
  - **Point out:** "When no rule fires, the fallback condition $\neg(A_1 \lor \dots \lor A_{12})$ holds, ensuring the chatbot is a total function ($\forall v\; \exists! \text{ reply}$)."

---

## Segment 3 (5:00 – 8:00 | 3 Minutes): Live Discrete Maths Analyzer (Modules 1–4)
**Speaker:** `[MEMBER 3]`  
**Screen:** Switch sidebar radio to **Discrete Maths Analyzer** and step smoothly through all 4 modules (~45 sec each):

1. **Module 1 (Logic & Proofs):**
   - Show **Truth Table for `R6`** (8 rows, 3 True, contingency) + canonical DNF & CNF + Contrapositive.
   - Scroll to **Equivalence & Contradiction Report**: highlight `1 redundant pair: (R1, R12)` caught via De Morgan's Law, `14 mutually exclusive pairs`, `6/6 logical laws`, and all **3 formal proofs passing**.
2. **Module 2 (Sets, Relations & Functions):**
   - Flash the **Venn Diagram** (`R4, R6, R8` — 8 non-empty regions summing to 128).
   - Click **Specificity Partial Order (Hasse)** tab: point out the merged amber node `[R1, R12]` (required for antisymmetry!) and the omitted dashed transitive edge `R2 ⇒ R4`.
   - Note from **Synonym Equivalence & Functions** tab: 41 words → 7 equivalence classes; chatbot `f` is neither injective nor surjective (`R4, R8, R12` unreached).
3. **Module 3 (Combinatorics & Probability):**
   - Point to the 4 headline metrics: `128` assignments, `C(7,2) = 21`, `Coverage = 122 / 128 (95.31%)` verified BOTH by enumeration and Inclusion–Exclusion, `Fallback = 6 / 128 (4.69%)`.
   - Point to the table confirming `Enum Count == Formula Count` for all 12 rules, plus conditional probability `P(R1 | fee) = 32/64 = 0.5000`.
4. **Module 4 (Graphs & Trees):**
   - Show `R6`'s **Expression Parse Tree** (`|V|=5, |E|=4`) and its Pre/In/Post-order traversals.
   - Click **Conversation Graph (BFS/DFS)**: highlight `Connected = True, Isolated = 0`, BFS spanning tree (6 edges), and shortest path `scholarship → deadline → exam → library` (3 edges).

---

## Segment 4 (8:00 – 10:00 | 2 Minutes): Verification, Limitations & Q&A
**Speaker:** `[MEMBER 4]`  
**Screen:** Switch to Terminal 1.

- **Run live (takes 1 second):** `.\.venv\Scripts\pytest -v`
  - **Expected output:** `29 passed in ~1.0s`
  - **Say:** "All 6 core math modules use Python's standard library only and pass 29 automated tests, including exhaustive verification over all 128 truth assignments."
- **State 3 honest limitations (~45 sec):**
  1. "Truth-table enumeration scales as $2^n$; beyond ~20 keywords we would replace truth tables with a SAT solver or BDD."
  2. "Module 3 probabilities assume a uniform distribution over all 128 states rather than real campus query logs."
  3. "Bag-of-words preprocessing treats `¬k` as absence of keyword `k`, not English grammatical negation, and all replies are `[sample]` placeholders."
- **Close:** "Thank you, Sir—we are ready for any questions on the mathematics or the code."
