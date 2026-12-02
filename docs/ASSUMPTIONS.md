# Assumptions, Design Choices, and Placeholders to Fill In

## Placeholders to Fill In Before Final Submission

Before submitting `report/DM_Project_Report.docx` (and `DM_Project_Report.pdf`) or using `presentation/Team_Study_Deck.pptx`, replace these clearly marked placeholders:

1. **Report Cover Page (`report/DM_Project_Report.docx`)**:
   - Completed with Group Number `46`, Faculty `Prof. Abhinab Chakraborty`, and all four members: `Dhruv Jha (25UG00484)`, `Pranam Jogur (25UG00582)`, `Aditya B (25UG00388)`, `Nihal N (25UG00558)`.
   - Unrequired GitHub link removed per `Discrete_Mathematics_Project_Report_Structure.docx`.
2. **Team Study Deck (`presentation/Team_Study_Deck.pptx`, Slide 13 — Demo Plan)**:
   - `[MEMBER 1]`, `[MEMBER 2]`, `[MEMBER 3]`, `[MEMBER 4]` speaker assignments.
3. **Sample FAQ Data (`chatbot/rules.json`)**:
   - All 12 rule replies and the fallback reply are prefixed with `[sample]` placeholder text. No real university fee amounts, dates, or contact details were invented.

---

## Reference Files & Environment Notes

1. **Syllabus PDF filename**: The reference file present in the workspace is named `Course Outline Discrete Mathematics.pdf` (with spaces rather than underscores as written in the prompt). It was read in full without renaming or editing it.
2. **Report Structure DOCX**: `Discrete_Mathematics_Project_Report_Structure.docx` was read in full without editing it, and all 13 sections in `report/DM_Project_Report.docx` mirror its headings and order exactly.
3. **PDF Export Tool**: LibreOffice (`soffice`) is not installed on this machine, but Microsoft Office (`WINWORD.EXE` and `POWERPNT.EXE`) is installed. Therefore, PDF export of the Word report and slide PNG rendering for visual verification use Microsoft Word/PowerPoint COM automation on Windows.

---

## Mathematical & Implementation Choices

1. **Keyword Set Size ($n = 7$)**: We chose 7 university FAQ keywords: `fee`, `deadline`, `exam`, `hostel`, `scholarship`, `library`, `timetable`. This lies in the requested range (6–8), gives $2^7 = 128$ truth assignments (fast to exhaustively verify), and provides clean combinatorics ($\binom{7}{2}=21$, $P(7,3)=210$).
2. **Rule Base (12 Rules)**:
   - Includes overlapping rules (`R1`: `fee AND deadline`, `R2`: `fee AND deadline AND scholarship`, `R3`: `fee AND NOT deadline`, `R4`: `fee`) creating a 3-level specificity chain (`R2 => R1 => R4`) plus multiple-parent relation (`R2 => R6`) for a clear Hasse diagram showing transitivity reduction.
   - Includes negation (`¬`) in `R3`, `R7`, `R9`, `R10`, `R12` and disjunction (`∨`) in `R6`, `R11`, `R12`.
   - Includes one deliberately redundant pair: `R1` (`fee AND deadline`) and `R12` (`NOT (NOT fee OR NOT deadline)`), which are logically equivalent by De Morgan's Law. This allows our truth-table equivalence checker to detect the redundancy automatically and motivates merging equivalent rules before forming the specificity partial order (Proof 3).
   - `R4` (`fee`) and `R8` (`exam`) are intentionally general fallback-level topic rules that are shadowed by their complementary sub-rules (`R1`/`R3` and `R5`/`R7`). The Analyzer reports these shadowed rules and uses this to concretely demonstrate why `f` is not surjective onto `Replies ∪ {fallback}`.
3. **Connectives Supported**: `logic.py` supports all five propositional connectives (`AND`, `OR`, `NOT`, `IMPLIES`, `IFF`). FAQ rule conditions use `AND`, `OR`, `NOT` (since `IMPLIES` is vacuously true when the antecedent is false and would trigger on unrelated questions), while `IMPLIES` and `IFF` are actively used for entailment/specificity checking ($A_j \to A_k$), rule conditional/converse/contrapositive transformations, and logical law demonstrations.
4. **Uniform Probability Model (Module 3)**: As specified in Section 5, probabilities assume each of the $2^7 = 128$ truth assignments is equally likely ($1/128$ each). This is explicitly noted as a simplifying mathematical assumption in the Analyzer and the report's Limitations section.
5. **Core Code Dependency Rule**: All six core mathematical modules (`logic.py`, `preprocess.py`, `relations.py`, `engine.py`, `analyzer.py`, `graphs.py`) use only the Python standard library. Third-party libraries are strictly restricted to `app_web.py`, screenshot/diagram generators, report/deck build scripts, and `tests/`.
6. **Screenshot Rendering**: Web UI screenshots are captured from the real running Streamlit application using headless Google Chrome. Charts/diagrams are generated from real module outputs with `matplotlib`/`networkx`. Terminal outputs (`pytest`, CLI, tree structure) are captured from real command runs and rendered cleanly into PNGs via Pillow (labeled as rendered from real runs in captions as instructed).
7. **Vercel Deployment Architecture (Prompt 2)**: Streamlit requires persistent WebSockets and exceeds serverless bundle size limits with `matplotlib`/`pyarrow`. To deploy natively on Vercel while keeping the exact same verified Python mathematical engine, we added a zero-dependency PEP-3333 WSGI entrypoint (`api/index.py`) calling the standard-library `chatbot/` core modules, paired with a standalone interactive HTML/SVG frontend (`public/index.html`), `vercel.json`, and `.vercelignore` (which excludes local-only `requirements.txt`, `.venv`, and report artifacts from the serverless upload). All local Streamlit, CLI, and `pytest` workflows remain completely unchanged.
