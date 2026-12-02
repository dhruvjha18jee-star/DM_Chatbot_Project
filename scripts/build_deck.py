"""Build presentation/Team_Study_Deck.pptx (16-slide internal team study deck, not for faculty submission)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

SHOTS = ROOT / "screenshots"
PRES_DIR = ROOT / "presentation"
PRES_DIR.mkdir(exist_ok=True)
OUT_PPTX = PRES_DIR / "Team_Study_Deck.pptx"

NAVY = RGBColor(0x0F, 0x26, 0x5C)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
CARD_BG = RGBColor(0xEF, 0xF6, 0xFF)
GREEN_BG = RGBColor(0xEC, 0xFD, 0xF5)
GREEN_TX = RGBColor(0x06, 0x5F, 0x46)
RED_BG = RGBColor(0xFE, 0xF2, 0xF2)
RED_TX = RGBColor(0x99, 0x1B, 0x1B)
AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
AMBER_TX = RGBColor(0x92, 0x40, 0x0E)
DARK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, tag: str, slide_num: int, total: int = 16) -> None:
    set_bg(slide, WHITE)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    # Category pill
    tb_tag = slide.shapes.add_textbox(Inches(0.55), Inches(0.24), Inches(9.5), Inches(0.32))
    p_tag = tb_tag.text_frame.paragraphs[0]
    r_tag = p_tag.add_run()
    r_tag.text = tag.upper()
    r_tag.font.name = "Calibri"
    r_tag.font.size = Pt(11)
    r_tag.font.bold = True
    r_tag.font.color.rgb = BLUE

    # Title
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.52), Inches(12.2), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(27)
    r.font.bold = True
    r.font.color.rgb = NAVY

    # Divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.22), Inches(12.23), Inches(0.025))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(12.23), Inches(0.32))
    pf = ft.text_frame.paragraphs[0]
    rf = pf.add_run()
    rf.text = f"Internal Team Study Deck (Not for Submission)  |  Discrete Mathematics (ECS211/EAI211)  |  Slide {slide_num} of {total}"
    rf.font.name = "Calibri"
    rf.font.size = Pt(10.5)
    rf.font.color.rgb = MUTED


def add_card(slide, left, top, width, height, title, bullets, bg=CARD_BG, title_color=NAVY, font_size=15.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.shadow.inherit = False
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg
    shape.line.color.rgb = BORDER
    shape.line.width = Pt(1.2)
    tf = shape.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.word_wrap = True
    tf.margin_left = Inches(0.24)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.22)
    tf.margin_bottom = Inches(0.16)

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(6)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = "Calibri"
    r0.font.size = Pt(font_size + 2)
    r0.font.bold = True
    r0.font.color.rgb = title_color

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(5)
        if isinstance(b, tuple):
            rb = p.add_run()
            rb.text = "• " + b[0]
            rb.font.name = "Calibri"
            rb.font.size = Pt(font_size)
            rb.font.bold = True
            rb.font.color.rgb = DARK
            rt = p.add_run()
            rt.text = b[1]
            rt.font.name = "Calibri"
            rt.font.size = Pt(font_size)
            rt.font.color.rgb = DARK
        else:
            r = p.add_run()
            r.text = "• " + b
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK
    return shape


def add_picture_fit(slide, filename: str, left: float, top: float, max_w: float, max_h: float) -> None:
    path = SHOTS / filename
    assert path.exists(), f"Missing screenshot for deck: {path}"
    with Image.open(path) as im:
        w_px, h_px = im.size
    ratio = w_px / h_px
    w_in, h_in = max_w, max_w / ratio
    if h_in > max_h:
        h_in = max_h
        w_in = max_h * ratio
    x_in = left + (max_w - w_in) / 2
    y_in = top + (max_h - h_in) / 2
    # Light frame behind screenshot
    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x_in - 0.04), Inches(y_in - 0.04), Inches(w_in + 0.08), Inches(h_in + 0.08))
    frame.fill.solid()
    frame.fill.fore_color.rgb = WHITE
    frame.line.color.rgb = BORDER
    frame.line.width = Pt(1.2)
    slide.shapes.add_picture(str(path), Inches(x_in), Inches(y_in), width=Inches(w_in), height=Inches(h_in))


def add_simple_table(slide, left, top, width, height, headers, rows, font_size=13.5, col_widths=None):
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for c_i, h in enumerate(headers):
        cell = tbl.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        r.font.name = "Calibri"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE
    for r_i, row in enumerate(rows):
        bg = WHITE if r_i % 2 == 0 else LIGHT_BG
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i + 1, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.bold = (c_i == 0)
            r.font.color.rgb = DARK


def build_deck() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = RGBColor(0x3B, 0x82, 0xF6)
    accent.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95), Inches(1.1), Inches(6.2), Inches(0.55))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(0xFE, 0xF3, 0xC7)
    badge.line.fill.background()
    pb = badge.text_frame.paragraphs[0]
    pb.alignment = PP_ALIGN.CENTER
    rb = pb.add_run()
    rb.text = "Internal team study deck, not for submission"
    rb.font.name = "Calibri"
    rb.font.size = Pt(17)
    rb.font.bold = True
    rb.font.color.rgb = AMBER_TX

    tb = s1.shapes.add_textbox(Inches(0.95), Inches(2.0), Inches(11.4), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "Simple Rule-Based University FAQ Chatbot\nUsing Discrete Mathematics"
    r1.font.name = "Calibri"
    r1.font.size = Pt(40)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(14)
    r2 = p2.add_run()
    r2.text = "How every topic in Modules 1–4 powers our working Python chatbot & how to ace the 10-minute demo + viva"
    r2.font.name = "Calibri"
    r2.font.size = Pt(20)
    r2.font.color.rgb = RGBColor(0xBF, 0xDB, 0xFE)

    tb_meta = s1.shapes.add_textbox(Inches(0.95), Inches(5.35), Inches(11.4), Inches(1.4))
    pm = tb_meta.text_frame.paragraphs[0]
    rm = pm.add_run()
    rm.text = (
        "Course: Discrete Mathematics (ECS211 / EAI211)  |  Chanakya University, School of Engineering\n"
        "Faculty: Abhinab Chakraborty  |  Group: [GROUP NUMBER / GROUP NAME]"
    )
    rm.font.name = "Calibri"
    rm.font.size = Pt(15.5)
    rm.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    # =========================================================================
    # SLIDE 2: BIG PICTURE IN 30 SECONDS
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "The Big Picture in 30 Seconds", "Overview", 2)
    add_card(s2, 0.55, 1.48, 5.9, 5.2, "What We Built", [
        ("Topic: ", "A deterministic university FAQ chatbot answering fee, exam, hostel, scholarship, library, and timetable queries."),
        ("Core idea: ", "Turn every user question into a set of keywords W(q) and a True/False assignment over 7 atoms."),
        ("Rules as Logic: ", "12 rules stored in rules.json using ∧, ∨, ¬ — evaluated as parse trees, resolved by specificity."),
        ("Transparency: ", "Explain Mode shows every mathematical step; the Analyzer audits all 4 syllabus modules live."),
        ("Sample Data: ", "All replies are clearly tagged [sample] placeholders — zero fake university data."),
    ], font_size=16)
    add_card(s2, 6.75, 1.48, 6.0, 5.2, "Key Numbers to Know Cold", [
        ("7 keywords (K): ", "2⁷ = 128 possible truth assignments."),
        ("41 synonym words: ", "Partitioned cleanly into 7 equivalence classes."),
        ("12 FAQ rules: ", "Includes 1 deliberate De Morgan twin (R1 ≡ R12)."),
        ("11 rule classes: ", "Form a verified acyclic partial order (Hasse diagram)."),
        ("Coverage = 122 / 128: ", "95.31% covered, 6 / 128 (4.69%) fallback (Enum == PIE)."),
        ("29 / 29 pytest checks: ", "Exhaustively pass over all 128 states in ~1s."),
    ], bg=GREEN_BG, title_color=GREEN_TX, font_size=16)

    # =========================================================================
    # SLIDE 3: ONE QUESTION TRACED STEP BY STEP
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "One Question Traced End-to-End", "Pipeline Walkthrough", 3)
    add_card(s3, 0.55, 1.45, 5.75, 5.3, "Query: \"lastdate for tuition dues with scholarship waiver?\"", [
        ("1. Preprocess (Sets): ", "lastdate→deadline, tuition/dues→fee, waiver→scholarship ⇒ W(q) = {deadline, fee, scholarship}."),
        ("2. Evaluate (Predicates): ", "fee=T, deadline=T, scholarship=T; all other 4 keywords = F."),
        ("3. Fire (Modus Ponens): ", "5 rules evaluate to True: R1, R2, R4, R6, R12."),
        ("4. Resolve (Poset): ", "R2 (fee ∧ deadline ∧ scholarship) strictly implies R1, R4, R6, R12 ⇒ R2 wins by specificity!"),
        ("5. Follow-ups (Graph): ", "Topic 'scholarship' suggests neighbor edges: [fee] & [deadline]."),
    ], font_size=15)
    add_picture_fit(s3, "fig02_web_specificity_winner.png", 6.5, 1.45, 6.28, 5.3)

    # =========================================================================
    # SLIDE 4: ARCHITECTURE DIAGRAM
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "System Architecture as Function Composition", "Architecture", 4)
    add_picture_fit(s4, "fig16_architecture_pipeline.png", 0.55, 1.45, 12.23, 3.35)
    add_card(s4, 0.55, 5.0, 3.9, 1.85, "Core Code Rule", [
        "All 6 math modules use Python standard library ONLY.",
        "Rules live in chatbot/rules.json.",
    ], font_size=14.5)
    add_card(s4, 4.7, 5.0, 3.9, 1.85, "Why Composition Matters", [
        "f = resolve ∘ fire ∘ evaluate ∘ preprocess",
        "Each stage is a pure, testable mathematical function.",
    ], bg=GREEN_BG, title_color=GREEN_TX, font_size=14.5)
    add_card(s4, 8.85, 5.0, 3.93, 1.85, "Dual Interfaces", [
        "Terminal CLI (--explain, --analyze) + Streamlit Web UI.",
        "Same engine powers both + pytest.",
    ], bg=AMBER_BG, title_color=AMBER_TX, font_size=14.5)

    # =========================================================================
    # SLIDE 5: MODULE 1 — LOGIC & PROOFS
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Module 1: Logic and Proofs", "Syllabus Module 1", 5)
    add_card(s5, 0.55, 1.45, 5.65, 5.3, "Concept → Code → Example", [
        ("What it is: ", "Propositional connectives (¬, ∧, ∨, →, ↔), truth tables, CNF/DNF, predicate quantifiers (∃, ∀, ∃!), and Modus Ponens."),
        ("Where in code: ", "chatbot/logic.py & chatbot/analyzer.py."),
        ("Live Example (R6): ", "deadline ∧ (exam ∨ scholarship) is True on 3/8 local rows → contingency; converted to exact CNF & DNF."),
        ("Redundancy catch: ", "Truth tables prove R1 (fee ∧ deadline) ≡ R12 (¬(¬fee ∨ ¬deadline)) by De Morgan's Law."),
        ("Predicate form: ", "contains(q, k) ≡ ∃w ∈ W(q): w = k; determinism is ∀v ∃! reply."),
    ], font_size=15)
    add_picture_fit(s5, "fig05_truth_table_r6.png", 6.42, 1.45, 6.36, 5.3)

    # =========================================================================
    # SLIDE 6: MODULE 2 — SETS, RELATIONS & FUNCTIONS
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Module 2: Sets, Relations, and Functions", "Syllabus Module 2", 6)
    add_card(s6, 0.55, 1.45, 5.5, 5.3, "Concept → Code → Example", [
        ("Sets: ", "Word set W(q), keyword universe K, operations (∪, ∩, \\, △, complement), and power set |P(K)| = 128."),
        ("Equivalence Relation: ", "Synonym relation on 41 words is reflexive, symmetric & transitive → partitions V into 7 classes."),
        ("Partial Order: ", "After merging R1 ≡ R12, specificity (Aj ⇒ Ak) is reflexive, antisymmetric & transitive → Hasse diagram omits transitive R2 ⇒ R4."),
        ("Functions: ", "Synonym map s: V → K is onto, not 1-1. Chatbot f is neither 1-1 nor onto (R4, R8, R12 unreached!)."),
        ("Where in code: ", "chatbot/preprocess.py & chatbot/relations.py."),
    ], font_size=14.8)
    add_picture_fit(s6, "fig09_hasse_diagram.png", 6.25, 1.45, 6.53, 5.3)

    # =========================================================================
    # SLIDE 7: MODULE 3 — COMBINATORICS & PROBABILITY
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Module 3: Combinatorics & Discrete Probability", "Syllabus Module 3", 7)
    add_card(s7, 0.55, 1.45, 5.85, 5.3, "Concept → Code → Example", [
        ("Counting: ", "2⁷ = 128 states; C(7, 2) = 21 two-keyword conjunctive rules; P(7, 3) = 210 & P(12, 3) = 1320 ordered rankings."),
        ("Two-Way Counting: ", "Every rule counted by (1) Enumeration AND (2) Product Rule / PIE — asserted equal on all 12 rules!"),
        ("Example (R6): ", "2⁵ + 2⁵ − 2⁴ = 32 + 32 − 16 = 48 models."),
        ("Coverage (PIE): ", "122 / 128 covered (95.31%), 6 / 128 fallback (4.69%)."),
        ("Uniform Probability: ", "P(R1 fires) = 32/128 = 0.25; conditional P(R1 | fee) = 32/64 = 0.50; P(R6 | deadline) = 48/64 = 0.75."),
        ("Where in code: ", "chatbot/analyzer.py."),
    ], font_size=14.8)
    add_picture_fit(s7, "fig08_venn_diagram.png", 6.62, 1.45, 6.16, 5.3)

    # =========================================================================
    # SLIDE 8: MODULE 4 — GRAPH THEORY & TREES
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Module 4: Graph Theory, Trees, and Connectivity", "Syllabus Module 4", 8)
    add_card(s8, 0.55, 1.45, 5.2, 5.3, "Concept → Code → Example", [
        ("Parse Trees: ", "R6 has 5 nodes, 4 = |V|−1 edges. Post-order [deadline exam scholarship ∨ ∧] evaluates formulas with a stack."),
        ("Rule DAG: ", "11 merged rule nodes, 7 directed edges; Kahn's topological sort proves acyclic; ∑d⁻ = ∑d⁺ = 7."),
        ("Conversation Graph: ", "7 topics, 9 edges, connected (0 isolated)."),
        ("BFS & Shortest Path: ", "BFS spanning tree from 'fee' has 6 edges; shortest path scholarship → deadline → exam → library (3 edges)."),
        ("Where in code: ", "chatbot/graphs.py."),
    ], font_size=14.5)
    add_picture_fit(s8, "fig10_parse_tree_r6.png", 5.95, 1.45, 6.83, 2.55)
    add_picture_fit(s8, "fig11_conversation_graph_bfs.png", 5.95, 4.15, 6.83, 2.65)

    # =========================================================================
    # SLIDE 9: THE THREE PROOFS EXPLAINED SIMPLY
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "The Three Formal Proofs Explained Simply", "Proofs (Module 1)", 9)
    add_card(s9, 0.55, 1.5, 3.9, 5.2, "Proof 1: Proof by Cases\n(Total Function)", [
        ("Statement: ", "Every assignment v gets at least one and at most one reply (∀v ∃! reply)."),
        ("Case 1 (0 fire): ", "Fallback returns 1 reply."),
        ("Case 2 (1 fires): ", "That rule wins uniquely."),
        ("Case 3 (≥2 fire): ", "Acyclic specificity leaves ≥1 winner; unique priorities pick 1."),
        ("Code check: ", "engine.verify_total_function checks 128/128."),
    ], bg=CARD_BG, title_color=NAVY, font_size=14.5)
    add_card(s9, 4.72, 1.5, 3.9, 5.2, "Proof 2: Structural Induction\n(Tree == Truth Table)", [
        ("Statement: ", "Evaluating the parse tree always equals the truth-table semantics."),
        ("Base case: ", "Single atom leaf k returns v(k) directly."),
        ("Inductive step: ", "Assume children match; parent applies the exact connective table."),
        ("Conclusion: ", "Holds for any formula depth."),
        ("Code check: ", "logic.verify_structural_induction (12 × 128 = 1,536 checks)."),
    ], bg=GREEN_BG, title_color=GREEN_TX, font_size=14.5)
    add_card(s9, 8.88, 1.5, 3.9, 5.2, "Proof 3: Contradiction\n(No Specificity Cycles)", [
        ("Statement: ", "Merging equivalent rules removes all cycles from strict specificity ≺."),
        ("Assume cycle: ", "[R_a1] ≺ … ≺ [R_at] ≺ [R_a1]."),
        ("Deduction: ", "Transitivity of ⇒ gives A_a1 ⇒ A_a2 and A_a2 ⇒ A_a1, so A_a1 ≡ A_a2."),
        ("Contradiction: ", "They are the SAME class, violating strictness!"),
        ("Code check: ", "Kahn's topo sort on 11 classes → acyclic = True."),
    ], bg=AMBER_BG, title_color=AMBER_TX, font_size=14.5)

    # =========================================================================
    # SLIDE 10: WHY LOGIC INSTEAD OF PLAIN STRING MATCHING
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Why Discrete Maths Instead of Plain String Matching?", "Design Justification", 10)
    add_simple_table(
        s10, 0.55, 1.55, 12.23, 4.85,
        ["Scenario", "Naive if/elif String Matching", "Our Discrete Mathematics Engine"],
        [
            ["Synonyms ('tuition', 'dues')", "Misses rule unless every phrase is hard-coded in every if-branch.", "Equivalence classes map all 41 synonyms cleanly to 7 canonical atoms."],
            ["Negation & OR Rules", "Messy nested booleans; easy to get precedence wrong.", "Parsed expression tree with proven structural-induction semantics."],
            ["Overlapping Rules", "Winner depends randomly on line order of if-statements!", "Specificity partial order (Aj ⇒ Ak) always picks the most specific rule."],
            ["Duplicate / Dead Rules", "Hidden bugs stay undetected forever.", "Truth-table equivalence catches R1 ≡ R12 automatically across all 128 rows."],
            ["Coverage & Auditability", "No idea what inputs fall through to fallback.", "Inclusion–Exclusion proves 122/128 (95.31%) covered, 6/128 fallback."],
            ["Follow-up Guidance", "Dead-end single answer.", "Connected conversation graph suggests valid neighbor topics via BFS."],
        ],
        font_size=14.0,
        col_widths=[2.5, 4.6, 5.13],
    )

    # =========================================================================
    # SLIDE 11: 10-MINUTE DEMO PLAN
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "10-Minute Live Demo Plan & Team Split", "Demo Rehearsal", 11)
    add_simple_table(
        s11, 0.55, 1.55, 12.23, 4.95,
        ["Time", "Presenter", "What to Show Live", "Key Maths Concept to Highlight"],
        [
            ["0:00 – 1:00\n(1 min)", "[MEMBER 1]", "State the problem & show f = resolve ∘ fire ∘ evaluate ∘ preprocess.", "Set K (7 keywords), 2⁷ = 128 states, function composition."],
            ["1:00 – 5:00\n(4 min)", "[MEMBER 2]", "Type 5 live queries in Web UI with Explain Mode ON:\n(1) hostel rooms (R9), (2) lastdate+tuition+waiver (R2), (3) tuition fee (R3 ¬), (4) scholarship cutoff (R6 ∨), (5) cafeteria (fallback).", "Synonyms, W(q), Modus Ponens, strict specificity beating 4 rules, negation/OR, fallback ¬(∨Aj), follow-up edges."],
            ["5:00 – 8:00\n(3 min)", "[MEMBER 3]", "Open Analyzer tabs 1–4: R6 truth table & R1≡R12, Hasse diagram & Venn, PIE 122/128 & P(R1|fee), Parse tree + BFS shortest path.", "All 4 modules live — emphasize 3 formal proofs & dynamic highlights."],
            ["8:00 – 10:00\n(2 min)", "[MEMBER 4]", "Run pytest -v (29 passed), state honest limits (2ⁿ scaling, uniform prob, bag-of-words), invite faculty Q&A.", "Exhaustive verification, honest engineering maturity."],
        ],
        font_size=13.5,
        col_widths=[1.35, 1.5, 5.2, 4.18],
    )

    # =========================================================================
    # SLIDE 12: 10 VIVA QUESTIONS (1-5)
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "Top 10 Viva Questions — Part 1 (Modules 1–3)", "Viva Preparation", 12)
    add_simple_table(
        s12, 0.55, 1.5, 12.23, 5.15,
        ["#", "Likely Faculty Question", "Crisp Model Answer"],
        [
            ["Q1", "How does Modus Ponens work in your chatbot?", "When rule condition Aj evaluates to True under v, and rule Aj → Bj is in rules.json, Modus Ponens derives reply Bj."],
            ["Q2", "Why is the synonym relation an equivalence relation, not a partial order?", "Synonyms are symmetric (tuition ~ fee implies fee ~ tuition). Partial orders are antisymmetric, not symmetric."],
            ["Q3", "Why did you merge R1 and R12 before drawing the Hasse diagram?", "Because R1 ⇒ R12 and R12 ⇒ R1 with R1 ≠ R12 violates antisymmetry; merging equivalent rules restores a valid poset."],
            ["Q4", "Why is the chatbot function f NOT surjective (onto)?", "R4 ('fee') is always beaten by R1 or R3; R8 ('exam') by R5 or R7; R12 by R1. So 3 of 13 codomain replies are never output."],
            ["Q5", "How does Inclusion–Exclusion verify coverage without checking 128 rows?", "Over the 6 maximal rules, alternating sums of k-way intersections (288 − 256 + 108 − 18 + 0 − 0) give exactly 122 covered."],
        ],
        font_size=14.0,
        col_widths=[0.6, 4.3, 7.33],
    )

    # =========================================================================
    # SLIDE 13: 10 VIVA QUESTIONS (6-10)
    # =========================================================================
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "Top 10 Viva Questions — Part 2 (Module 4, Proofs & Design)", "Viva Preparation", 13)
    add_simple_table(
        s13, 0.55, 1.5, 12.23, 5.15,
        ["#", "Likely Faculty Question", "Crisp Model Answer"],
        [
            ["Q6", "Why does post-order traversal evaluate the expression tree?", "Post-order visits Left, then Right, then Operator — so child truth values are ready on the stack before the operator runs."],
            ["Q7", "What is the difference between your Rule DAG and the Hasse diagram?", "The DAG has all 7 strict implications including transitive R2 → R4; the Hasse diagram removes transitive edges (6 cover edges)."],
            ["Q8", "How does Structural Induction validate expression-tree evaluation?", "Base case: leaf atom returns v(k). Inductive step: parent applies the exact connective truth table to its children's values."],
            ["Q9", "What theorem does your conversation-graph BFS spanning tree verify?", "A connected graph with |V| = 7 topics has a spanning tree with |E| = |V| − 1 = 6 edges and shortest unweighted paths."],
            ["Q10", "What breaks if you scale from 7 keywords to 50 keywords?", "2⁵⁰ truth tables explode exponentially! We would swap truth tables for a SAT solver or BDD while keeping the same logic model."],
        ],
        font_size=14.0,
        col_widths=[0.6, 4.3, 7.33],
    )

    # =========================================================================
    # SLIDE 14: COMMON MISTAKES & THINGS NOT TO SAY
    # =========================================================================
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "Common Viva Mistakes & Things NOT to Say", "Exam Pitfalls", 14)
    add_card(s14, 0.55, 1.55, 5.95, 5.1, "DON'T Say This ❌", [
        "\"This is an AI / NLP / Machine Learning chatbot.\"",
        "\"Converse and contrapositive mean the same thing.\"",
        "\"Every rule in rules.json can win (f is onto).\"",
        "\"P(R1) = 0.25 means 25% of real students ask about fee deadlines.\"",
        "\"NOT deadline checks if the user typed the word 'not'.\"",
        "\"A Hasse diagram includes self-loops and transitive edges.\"",
    ], bg=RED_BG, title_color=RED_TX, font_size=15.5)
    add_card(s14, 6.8, 1.55, 5.98, 5.1, "SAY This Instead ✅", [
        "\"It is a deterministic rule-based chatbot powered by propositional logic.\"",
        "\"Contrapositive (¬B→¬A) is equivalent to A→B; converse (B→A) is NOT.\"",
        "\"f is NOT onto because R4, R8, and R12 are shadowed by stricter/higher-priority rules.\"",
        "\"0.25 is under the uniform model over 2⁷ = 128 states (a stated simplification).\"",
        "\"NOT deadline means 'deadline ∉ W(q)' — the keyword is absent from the query.\"",
        "\"Hasse diagrams omit reflexive loops and transitive shortcuts like R2 ⇒ R4.\"",
    ], bg=GREEN_BG, title_color=GREEN_TX, font_size=15.5)

    # =========================================================================
    # SLIDE 15: FINAL CHECKLIST & LIVE TEST PROOF
    # =========================================================================
    s15 = prs.slides.add_slide(blank)
    add_header(s15, "Pre-Demo Checklist & Verified Test Suite", "Ready for Viva", 15)
    add_card(s15, 0.55, 1.48, 5.3, 5.2, "5-Minute Pre-Demo Setup", [
        ("1. Fill placeholders: ", "Group name, member names & roll numbers in DM_Project_Report.docx."),
        ("2. Open terminal: ", "Run .\\.venv\\Scripts\\pytest -v to verify 29/29 pass."),
        ("3. Launch Web UI: ", ".\\.venv\\Scripts\\streamlit run chatbot/app_web.py"),
        ("4. Keep CLI ready: ", "python -m chatbot.cli --explain --question \"...\""),
        ("5. Know your file: ", "Each member should read docs/CONCEPTS.md and docs/VIVA_PREP.md!"),
    ], font_size=15.5)
    add_picture_fit(s15, "fig14_pytest_passing.png", 6.1, 1.48, 6.68, 5.2)

    prs.save(OUT_PPTX)
    print(f"Successfully built Team Study Deck: {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_deck()
