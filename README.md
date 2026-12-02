# Discrete Mathematics Rule-Based FAQ Chatbot

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?logo=vercel)](https://dm-chatbot-project.vercel.app)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/pytest-29%20passed-2ea44f?logo=pytest&logoColor=white)](tests/)
[![UI](https://img.shields.io/badge/UI-Vercel%20Web%20App%20%26%20Streamlit-FF4B4B)](chatbot/app_web.py)

**Course:** Discrete Mathematics (`ECS211 / EAI211`), School of Engineering, Chanakya University  
**Faculty:** Abhinab Chakraborty  
**Live Deployment:** [https://dm-chatbot-project.vercel.app](https://dm-chatbot-project.vercel.app)

A deterministic, explainable university FAQ chatbot designed from the ground up around **Modules 1–4 of the Discrete Mathematics syllabus**. Rather than using black-box ML models, every query is processed through an explicit mathematical pipeline:

$$f = \text{resolve} \circ \text{fire} \circ \text{evaluate} \circ \text{preprocess}$$

Every core mathematical module in `chatbot/` uses **Python's standard library only**, paired with an interactive Vercel web application, a Streamlit dashboard, a terminal CLI, matplotlib/networkx diagram generators, and an exhaustive automated test suite over all $2^7 = 128$ truth assignments.

> **Sample Data Notice:** All FAQ replies in [`chatbot/rules.json`](chatbot/rules.json) are labelled `[sample]` placeholder text created for academic demonstration. They do not contain official university fee figures, dates, or contact numbers.

---

## Architecture Pipeline

![Architecture Pipeline](screenshots/fig16_architecture_pipeline.png)

1. **`preprocess`** (`chatbot/preprocess.py`) — Lowercases, strips punctuation, removes stopwords, and maps 41 vocabulary words via 7 disjoint synonym equivalence classes to a canonical word set $W(q)$.
2. **`evaluate`** (`chatbot/engine.py`) — Applies the existential predicate $\text{contains}(q, k) \equiv \exists w \in W(q) : w = k$ to produce a Boolean truth assignment $v : K \to \{T, F\}$ over the 7 keywords.
3. **`fire`** (`chatbot/engine.py`, `chatbot/logic.py`) — Evaluates all 12 propositional rule expression trees under $v$ and collects firing rules via **Modus Ponens** ($A_j \text{ true and } A_j \to B_j \vdash B_j$).
4. **`resolve`** (`chatbot/engine.py`, `chatbot/relations.py`) — Selects a **unique** winning reply using the strict rule-specificity partial order ($A_j \Rightarrow A_k$) with deterministic numeric priority tie-breaking (or fallback if no rule fires), then recommends related follow-up questions from the **Conversation Graph**.

---

## Syllabus Coverage (Modules 1–4)

| Module | Discrete Mathematics Concepts Implemented | Primary Code |
| :--- | :--- | :--- |
| **Module 1: Logic & Proofs** | Propositional connectives (`¬, ∧, ∨, →, ↔`), recursive-descent expression parser, truth tables, tautology/contradiction/contingency classification, logical equivalence detection (`R1 ≡ R12` via De Morgan's Law), canonical CNF & DNF, converse/inverse/contrapositive, Modus Ponens, quantifiers ($\forall, \exists, \exists!$), and **3 verified formal proofs** (Proof by Cases for total function, Structural Induction on parse trees, Proof by Contradiction for acyclicity). | [`chatbot/logic.py`](chatbot/logic.py)<br>[`chatbot/engine.py`](chatbot/engine.py) |
| **Module 2: Set Theory** | Word sets $W(q)$, keyword universe $K$ ($|K|=7$), power set $\mathcal{P}(K)$ ($2^7 = 128$ subsets), 3-rule Venn diagram counts, synonym equivalence relation & 7-class partition, rule-specificity partial order (poset) & Hasse diagram cover edges, function analysis (injectivity/surjectivity), and function composition. | [`chatbot/preprocess.py`](chatbot/preprocess.py)<br>[`chatbot/relations.py`](chatbot/relations.py) |
| **Module 3: Combinatorics & Probability** | Product Rule ($2^7 = 128$ assignments), combinations $C(n,k)$, permutations $P(m,k)$, two-way model counting (analytical formula vs. brute-force enumeration), Principle of Inclusion–Exclusion (PIE) coverage (**122 / 128 = 95.31%** covered, **6** fallback assignments), and uniform discrete & conditional probabilities $P(A \mid B)$. | [`chatbot/analyzer.py`](chatbot/analyzer.py) |
| **Module 4: Graph Theory** | Rooted expression trees with pre-order, in-order, and post-order stack evaluation; directed acyclic rule-dependency graph (11 merged rule classes, 7 directed edges, verified DAG via Kahn's topological sort, adjacency list/matrix & in/out-degrees); undirected 7-topic conversation graph with connectivity check, BFS/DFS, BFS spanning tree, and unweighted shortest paths. | [`chatbot/graphs.py`](chatbot/graphs.py)<br>[`chatbot/diagrams.py`](chatbot/diagrams.py) |

---

## Knowledge Base Summary (`chatbot/rules.json`)

The knowledge base defines **7 canonical keywords** (`fee`, `deadline`, `exam`, `hostel`, `scholarship`, `library`, `timetable`) and **12 propositional rules** (including `R12`, an intentional De Morgan duplicate of `R1` used to demonstrate equivalence detection and quotient merging):

| ID | Rule Name | Propositional Condition | Priority | Topic |
| :---: | :--- | :--- | :---: | :--- |
| `R1` | Fee Payment Deadline | `fee AND deadline` | 2 | `fee` |
| `R2` | Scholarship Fee Deadline | `fee AND deadline AND scholarship` | 1 | `scholarship` |
| `R3` | General Tuition Fee Structure | `fee AND NOT deadline` | 3 | `fee` |
| `R4` | Broad Fee Helpdesk | `fee` | 10 | `fee` |
| `R5` | Exam Timetable | `exam AND timetable` | 4 | `exam` |
| `R6` | Academic Deadlines for Exams or Scholarships | `deadline AND (exam OR scholarship)` | 5 | `deadline` |
| `R7` | Exam Rules and Guidelines | `exam AND NOT timetable` | 6 | `exam` |
| `R8` | Broad Exam Helpdesk | `exam` | 11 | `exam` |
| `R9` | Hostel Rooms and Mess | `hostel AND NOT fee` | 7 | `hostel` |
| `R10` | Scholarship Eligibility | `scholarship AND NOT deadline` | 8 | `scholarship` |
| `R11` | Library Hours and Exam Access | `library AND (timetable OR exam)` | 9 | `library` |
| `R12` | Fee Deadline Duplicate (De Morgan Form) | `NOT (NOT fee OR NOT deadline)` | 12 | `fee` |

---

## Quick Start

### 1. Clone and install dependencies

```powershell
git clone https://github.com/dhruvjha18jee-star/DM_Chatbot_Project.git
cd DM_Chatbot_Project
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

*(On macOS/Linux, use `source .venv/bin/activate` and `pip install -r requirements.txt`.)*

### 2. Run the automated test suite

Verifies all 4 syllabus modules, exhaustive checks over all $2^7 = 128$ truth assignments, the chatbot engine, and the Vercel WSGI API (**29 tests**):

```powershell
.\.venv\Scripts\pytest -v
```

### 3. Launch the Chatbot

#### Option A: Streamlit Web Dashboard (Chat + Explain Mode + Full Analyzer + Diagrams)
```powershell
.\.venv\Scripts\streamlit run chatbot/app_web.py
```

#### Option B: Terminal CLI
```powershell
# Interactive chat with step-by-step logic explanation
.\.venv\Scripts\python -m chatbot.cli --explain

# Answer a single question and exit
.\.venv\Scripts\python -m chatbot.cli --explain --question "What is the lastdate for tuition dues with scholarship waiver?"

# Print the complete Modules 1–4 Discrete Mathematics Analyzer report
.\.venv\Scripts\python -m chatbot.cli --analyze --rule R6
```

#### Option C: Live Web App (Vercel)
Open **[https://dm-chatbot-project.vercel.app](https://dm-chatbot-project.vercel.app)** to use the standalone single-page UI backed by the Python WSGI serverless function in [`api/index.py`](api/index.py).

---

## Serverless API Reference (`api/index.py`)

The Vercel deployment exposes a zero-dependency PEP-3333 Python WSGI entrypoint configured via [`vercel.json`](vercel.json):

| Endpoint | Method | Query / Body Parameters | Description |
| :--- | :---: | :--- | :--- |
| `/` | `GET` | — | Serves the interactive single-page web UI ([`public/index.html`](public/index.html)). |
| `/api/chat` | `GET` / `POST` | `q` (query) or `{"question": "..."}` (JSON) | Runs $f = \text{resolve} \circ \text{fire} \circ \text{evaluate} \circ \text{preprocess}$ and returns word set, truth assignment, fired rules, winner, Modus Ponens trace, reply, and follow-ups. |
| `/api/analyze` | `GET` | `rule` (default `R6`), `q`, `venn` (e.g. `R1,R12,R4`), `bfs`, `sp_from`, `sp_to` | Returns complete live JSON analytics for Modules 1–4 (truth tables, CNF/DNF, Hasse edges, PIE coverage, probabilities, parse tree, DAG, BFS/DFS, shortest paths). |
| `/api/health` | `GET` | — | Returns service health, rule count, and keyword count. |

---

## Visual Highlights

<table>
  <tr>
    <td width="50%">
      <strong>Explain Mode — Specificity Resolution (<code>R2</code> beats <code>R1, R4, R6, R12</code>)</strong><br>
      <img src="screenshots/fig02_web_specificity_winner.png" alt="Web UI Specificity Winner" />
    </td>
    <td width="50%">
      <strong>Module 2 — Rule Specificity Hasse Diagram</strong><br>
      <img src="screenshots/fig09_hasse_diagram.png" alt="Rule Specificity Hasse Diagram" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Module 4 — Expression Parse Tree (<code>R6</code>)</strong><br>
      <img src="screenshots/fig10_parse_tree_r6.png" alt="Parse Tree for R6" />
    </td>
    <td width="50%">
      <strong>Module 4 — Topic Conversation Graph & BFS Tree</strong><br>
      <img src="screenshots/fig11_conversation_graph_bfs.png" alt="Conversation Graph BFS" />
    </td>
  </tr>
</table>

---

## Project Structure

```text
DM_Chatbot_Project/
├── api/
│   └── index.py                     # Vercel Python WSGI serverless entrypoint (UI + JSON APIs)
├── public/
│   ├── index.html                   # Standalone interactive Web UI for Vercel
│   └── logo.png                     # Application icon
├── chatbot/
│   ├── rules.json                   # Knowledge base: 7 keywords, 41 synonyms, 12 rules, topic graph
│   ├── preprocess.py                # Tokenization, stopword removal, synonym equivalence map, sets
│   ├── logic.py                     # Propositional parser, AST evaluator, CNF/DNF, logical laws
│   ├── relations.py                 # Equivalence relations, specificity poset, Hasse edges, functions
│   ├── analyzer.py                  # Truth tables, equivalence/contradiction finder, PIE & probability
│   ├── graphs.py                    # Tree traversals, rule-dependency DAG, BFS/DFS, shortest paths
│   ├── engine.py                    # Modus Ponens inference, specificity conflict resolver, proofs
│   ├── diagrams.py                  # Matplotlib/NetworkX generators (Venn, Hasse, Tree, Graph, Arch)
│   ├── cli.py                       # Interactive & batch terminal CLI
│   └── app_web.py                   # Streamlit dashboard (Chatbot + Full Discrete Maths Analyzer)
├── tests/                           # 29 pytest unit & integration tests (Modules 1–4, engine, API)
├── docs/
│   ├── CONCEPTS.md                  # Plain-English reference for all 18 Discrete Maths concepts
│   ├── VIVA_PREP.md                 # 30 viva questions & answers
│   ├── DEMO_SCRIPT.md               # 10-minute live presentation walkthrough
│   ├── ASSUMPTIONS.md               # Modeling assumptions & sample-data notes
│   └── PROMPT_LOG.md                # Verbatim AI assistance prompt log
├── report/
│   ├── DM_Project_Report.pdf        # Final formatted academic project report (PDF)
│   ├── DM_Project_Report.docx       # Editable Word version of the project report
│   └── assets/                      # Report logos and cover assets
├── screenshots/                     # Captured UI, analyzer, test, and diagram figures (fig01–fig16)
├── scripts/                         # Report builder, slide deck builder, and screenshot automation
├── requirements.txt                 # Python dependencies for Streamlit, diagrams, tests & reports
├── pytest.ini                       # Pytest configuration
└── vercel.json                      # Vercel API rewrite rules
```

---

## Documentation & Academic Deliverables

- **[Concept Guide](docs/CONCEPTS.md)** — Plain-English explanations of all 18 Discrete Mathematics concepts mapped directly to files and functions.
- **[Viva Preparation](docs/VIVA_PREP.md)** — 30 targeted viva questions and answers covering proofs, edge cases, and implementation choices.
- **[Demo Script](docs/DEMO_SCRIPT.md)** — Step-by-step 10-minute live demonstration flow.
- **[Assumptions & Sample Data](docs/ASSUMPTIONS.md)** — Explicit assumptions, design trade-offs, and placeholder data disclosures.
- **[Final Project Report (PDF)](report/DM_Project_Report.pdf)** — Complete academic report with formal proofs, tables, and embedded figures.
