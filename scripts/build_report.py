"""Build report/DM_Project_Report.docx strictly matching Discrete_Mathematics_Project_Report_Structure.docx
using live numbers computed directly from the chatbot modules and real screenshots."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

from chatbot.analyzer import (
    classify_all_rules,
    combinatorics_summary,
    conditional_probability,
    coverage_analysis,
    find_contradictory_rules,
    find_equivalent_rules,
    find_overlapping_rules,
    probability_table,
    rule_truth_table,
    venn3_counts,
)
from chatbot.engine import (
    answer,
    fire,
    load_knowledge_base,
    resolve,
    verify_no_cycles_after_merge,
    verify_total_function,
)
from chatbot.graphs import (
    bfs,
    build_conversation_adj,
    build_rule_dag,
    check_connectivity,
    dfs,
    inorder,
    postorder,
    preorder,
    shortest_path,
)
from chatbot.logic import (
    rule_variants,
    to_cnf,
    to_dnf,
    verify_logical_laws,
    verify_structural_induction,
)
from chatbot.preprocess import build_synonym_map, set_operations
from chatbot.relations import (
    analyze_function,
    build_specificity_relation,
    build_synonym_relation,
    check_equivalence_relation,
    check_partial_order,
    equivalence_classes,
    hasse_edges,
    merge_equivalent_rules,
)

SHOTS = ROOT / "screenshots"
REPORT_DIR = ROOT / "report"
ASSETS_DIR = REPORT_DIR / "assets"
REPORT_DIR.mkdir(exist_ok=True)
OUT_DOCX = REPORT_DIR / "DM_Project_Report.docx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
DARK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)
LINK_BLUE = RGBColor(0x1D, 0x4E, 0xD8)


def set_cell_shading(cell, hex_color: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def style_table(table, col_widths: list[float] | None = None, font_size: float = 9.0) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="8" w:color="1E3A8A"/>'
        '<w:left w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="E2E8F0"/>'
        '<w:insideV w:val="single" w:sz="4" w:color="E2E8F0"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)

    for r_idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0:
            trPr.append(OxmlElement("w:tblHeader"))
        for c_idx, cell in enumerate(row.cells):
            if col_widths and c_idx < len(col_widths):
                cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=55, bottom=55, left=85, right=85)
            if r_idx == 0:
                set_cell_shading(cell, "1E3A8A")
            elif r_idx % 2 == 0:
                set_cell_shading(cell, "F8FAFC")
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                # Keep header row (and small tables) attached to following rows so headers never orphan!
                if r_idx == 0 or (len(table.rows) <= 10 and r_idx < len(table.rows) - 1):
                    p.paragraph_format.keep_with_next = True
                for run in p.runs:
                    run.font.name = "Calibri"
                    run.font.size = Pt(font_size)
                    if r_idx == 0:
                        run.bold = True
                        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    else:
                        run.font.color.rgb = DARK


def add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths=None, font_size=9.0):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    for i, h in enumerate(headers):
        tbl.rows[0].cells[i].text = str(h)
    for r_i, row_vals in enumerate(rows):
        for c_i, val in enumerate(row_vals):
            tbl.rows[r_i + 1].cells[c_i].text = str(val)
    style_table(tbl, col_widths=col_widths, font_size=font_size)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def add_callout(doc: Document, title: str, body_lines: list[str], fill="EFF6FF", border_color="1D4ED8") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.5)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, top=90, bottom=90, left=140, right=120)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:color="{border_color}"/>'
        '<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        "</w:tcBorders>"
    ))
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(1)
    p0.paragraph_format.space_after = Pt(3)
    r0 = p0.add_run(title)
    r0.bold = True
    r0.font.name = "Calibri"
    r0.font.size = Pt(10.5)
    r0.font.color.rgb = NAVY
    for line in body_lines:
        p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(line)
        r.font.name = "Calibri"
        r.font.size = Pt(9.8)
        r.font.color.rgb = DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_code_block(doc: Document, title: str, code: str, keep_together: bool = True) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.5)
    set_cell_shading(cell, "F1F5F9")
    set_cell_margins(cell, top=75, bottom=75, left=110, right=110)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/>'
        '<w:left w:val="single" w:sz="12" w:color="475569"/>'
        '<w:right w:val="single" w:sz="4" w:color="CBD5E1"/>'
        "</w:tcBorders>"
    ))
    if keep_together:
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_after = Pt(3)
    r0 = p0.add_run(title)
    r0.bold = True
    r0.font.name = "Calibri"
    r0.font.size = Pt(9.2)
    r0.font.color.rgb = NAVY
    for line in code.rstrip().splitlines():
        p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(8.3)
        r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, filename: str, fig_num: int, caption: str, max_width: float = 6.0, max_height: float = 4.6) -> None:
    img_path = SHOTS / filename
    assert img_path.exists(), f"Missing screenshot: {img_path}"
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / w_px
    width_in = max_width
    if width_in * aspect > max_height:
        width_in = max_height / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(8)
    rc1 = p_cap.add_run(f"Figure {fig_num}: ")
    rc1.bold = True
    rc1.font.name = "Calibri"
    rc1.font.size = Pt(9.2)
    rc1.font.color.rgb = NAVY
    rc2 = p_cap.add_run(caption)
    rc2.italic = True
    rc2.font.name = "Calibri"
    rc2.font.size = Pt(9.2)
    rc2.font.color.rgb = MUTED


def add_field(paragraph, field_text: str) -> None:
    run = paragraph.add_run()
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = f" {field_text} "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def configure_styles_and_cover_section(doc: Document) -> None:
    """Configure global document typography and Section 1 (Cover Page with outer border only)."""
    sec1 = doc.sections[0]
    sec1.top_margin = Inches(0.62)
    sec1.bottom_margin = Inches(0.58)
    sec1.left_margin = Inches(0.85)
    sec1.right_margin = Inches(0.85)
    sec1.different_first_page_header_footer = False

    # Add crisp outer rectangular page border on Section 1 (Cover Page ONLY) matching reference Image 1.
    pg_borders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        '<w:top w:val="single" w:sz="10" w:space="24" w:color="1B365D"/>'
        '<w:bottom w:val="single" w:sz="10" w:space="24" w:color="1B365D"/>'
        '<w:left w:val="single" w:sz="10" w:space="24" w:color="1B365D"/>'
        '<w:right w:val="single" w:sz="10" w:space="24" w:color="1B365D"/>'
        "</w:pgBorders>"
    )
    sec1._sectPr.append(pg_borders)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(5)

    for lvl, size, color in ((1, 15, NAVY), (2, 12.5, BLUE), (3, 11, NAVY)):
        h = doc.styles[f"Heading {lvl}"]
        h.font.name = "Calibri"
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = color
        h.paragraph_format.space_before = Pt(12 if lvl == 1 else 8)
        h.paragraph_format.space_after = Pt(4)
        h.paragraph_format.keep_with_next = True

    # Ensure Word updates fields (like TOC & page numbers) when opened.
    doc.settings.element.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))


def start_content_section_with_college_header(doc: Document) -> None:
    """Start Section 2 (all pages after Cover Page) with no page border, top-right Chanakya University
    logo + full-width divider line in the header (matching reference Image 2), and page-number footer."""
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.top_margin = Inches(1.18)
    sec2.bottom_margin = Inches(0.85)
    sec2.left_margin = Inches(0.95)
    sec2.right_margin = Inches(0.95)
    sec2.header_distance = Inches(0.26)
    sec2.footer_distance = Inches(0.38)
    sec2.different_first_page_header_footer = False

    # Ensure Section 2 does NOT inherit Section 1's page border.
    for existing in sec2._sectPr.findall(qn("w:pgBorders")):
        sec2._sectPr.remove(existing)

    # Header: right-aligned stacked Chanakya University logo + thin full-width navy divider line.
    header = sec2.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.space_before = Pt(0)
    hp.paragraph_format.space_after = Pt(2)
    header_logo = ASSETS_DIR / "chanakya_logo_header.png"
    assert header_logo.exists(), f"Missing header logo: {header_logo}"
    hp.add_run().add_picture(str(header_logo), width=Inches(0.86))
    hp._p.get_or_add_pPr().append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            '<w:bottom w:val="single" w:sz="8" w:space="4" w:color="1B365D"/>'
            "</w:pBdr>"
        )
    )

    # Footer: centered page counter across all content pages.
    footer = sec2.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_left = fp.add_run("Discrete Mathematics Project Report (ECS211 / EAI211)   |   Page ")
    r_left.font.name = "Calibri"
    r_left.font.size = Pt(9)
    r_left.font.color.rgb = MUTED
    add_field(fp, "PAGE")
    r_mid = fp.add_run(" of ")
    r_mid.font.name = "Calibri"
    r_mid.font.size = Pt(9)
    r_mid.font.color.rgb = MUTED
    add_field(fp, "NUMPAGES")


def p_body(doc: Document, text: str, bold_prefix: str | None = None):
    p = doc.add_paragraph()
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.color.rgb = NAVY
    p.add_run(text)
    return p


def p_bullet(doc: Document, text: str, bold_prefix: str | None = None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.color.rgb = DARK
    p.add_run(text)
    return p


def build_report() -> None:
    kb = load_knowledge_base()
    keywords = kb["keywords"]
    rules = kb["rules"]

    # Gather ALL live computed metrics directly from our verified modules.
    r6 = next(r for r in rules if r["id"] == "R6")
    cols_r6, rows_r6 = rule_truth_table(r6)
    dnf_r6 = to_dnf(r6["condition"], cols_r6)
    cnf_r6 = to_cnf(r6["condition"], cols_r6)
    variants_r6 = rule_variants(r6["condition"], "Reply_R6")
    laws = verify_logical_laws()
    eq_pairs = find_equivalent_rules(rules, keywords)
    contra_pairs = find_contradictory_rules(rules, keywords)
    overlaps = find_overlapping_rules(rules, keywords)
    p1 = verify_total_function(kb)
    p2_all = all(verify_structural_induction(r["condition"], keywords) for r in rules)
    p3 = verify_no_cycles_after_merge(kb)

    vocab, syn_pairs = build_synonym_relation(kb["synonym_classes"])
    syn_eq = check_equivalence_relation(vocab, syn_pairs)
    syn_classes = equivalence_classes(vocab, syn_pairs)
    syn_fn = analyze_function(build_synonym_map(kb["synonym_classes"]), set(keywords))
    raw_spec = build_specificity_relation(rules, keywords)
    raw_po = check_partial_order([r["id"] for r in rules], raw_spec)
    reps, merged_groups = merge_equivalent_rules(rules, keywords)
    rep_ids = [r["id"] for r in reps]
    po_pairs = build_specificity_relation(reps, keywords)
    po_check = check_partial_order(rep_ids, po_pairs)
    h_edges = hasse_edges(rep_ids, po_pairs)
    venn_counts = venn3_counts("fee", "deadline AND (exam OR scholarship)", "exam", keywords)
    sample_set_ops = set_operations({"fee", "deadline"}, {"deadline", "exam"}, set(keywords))

    comb = combinatorics_summary(len(keywords), len(rules))
    cov = coverage_analysis(rules, keywords)
    ptable = probability_table(
        rules, keywords,
        resolve_fn=lambda v: (resolve(fire(v, kb), kb)["winner"] or {}).get("id", "FALLBACK"),
    )
    cp_r1 = conditional_probability("fee AND deadline", "fee", keywords)
    cp_r2 = conditional_probability("fee AND deadline AND scholarship", "fee", keywords)
    cp_r6 = conditional_probability("deadline AND (exam OR scholarship)", "deadline", keywords)
    cp_r11 = conditional_probability("library AND (timetable OR exam)", "library", keywords)

    dag = build_rule_dag(rules, keywords)
    conv_adj = build_conversation_adj(kb["conversation_graph"])
    conn = check_connectivity(conv_adj)
    bfs_fee = bfs(conv_adj, "fee")
    dfs_fee = dfs(conv_adj, "fee")
    sp_sch_lib = shortest_path(conv_adj, "scholarship", "library")

    # Core code line counts from actual files.
    core_files = ["logic.py", "preprocess.py", "relations.py", "engine.py", "analyzer.py", "graphs.py"]
    core_counts = {}
    for cf in core_files:
        lines = (ROOT / "chatbot" / cf).read_text(encoding="utf-8").splitlines()
        core_counts[cf] = (len(lines), sum(1 for l in lines if l.strip()))
    total_nonblank = sum(v[1] for v in core_counts.values())

    doc = Document()
    configure_styles_and_cover_section(doc)

    # =========================================================================
    # 1. COVER PAGE (Matches Chanakya University Reference Cover Page Exactly)
    # =========================================================================
    def add_cover_line(
        text: str = "",
        *,
        size: float = 11.0,
        bold: bool = False,
        italic: bool = False,
        color: RGBColor = DARK,
        space_before: float = 0,
        space_after: float = 4,
        bold_label: str | None = None,
        link_text: str | None = None,
    ):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        if bold_label:
            rl = p.add_run(bold_label)
            rl.bold = True
            rl.font.name = "Times New Roman"
            rl.font.size = Pt(size)
            rl.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
        if text:
            r = p.add_run(text)
            r.bold = bold
            r.italic = italic
            r.font.name = "Times New Roman"
            r.font.size = Pt(size)
            r.font.color.rgb = color
        if link_text:
            rk = p.add_run(link_text)
            rk.underline = True
            rk.font.name = "Times New Roman"
            rk.font.size = Pt(size)
            rk.font.color.rgb = LINK_BLUE
        return p

    # Top Chanakya University horizontal logo
    cover_uni_logo = ASSETS_DIR / "chanakya_logo_cover.png"
    assert cover_uni_logo.exists(), f"Missing cover university logo: {cover_uni_logo}"
    p_ulogo = doc.add_paragraph()
    p_ulogo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ulogo.paragraph_format.space_before = Pt(4)
    p_ulogo.paragraph_format.space_after = Pt(6)
    p_ulogo.add_run().add_picture(str(cover_uni_logo), width=Inches(2.55))

    add_cover_line("School of Engineering", size=13.5, bold=True, color=NAVY, space_before=2, space_after=16)

    add_cover_line("DISCRETE MATHEMATICS", size=15.5, bold=True, color=RGBColor(0x11, 0x18, 0x27), space_after=6)
    add_cover_line("PROJECT REPORT", size=14.5, bold=True, color=RGBColor(0x11, 0x18, 0x27), space_after=16)

    # Centered App Logo (3rd uploaded image)
    cover_app_logo = ASSETS_DIR / "app_logo.png"
    assert cover_app_logo.exists(), f"Missing app logo: {cover_app_logo}"
    p_alogo = doc.add_paragraph()
    p_alogo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_alogo.paragraph_format.space_before = Pt(2)
    p_alogo.paragraph_format.space_after = Pt(10)
    p_alogo.add_run().add_picture(str(cover_app_logo), width=Inches(1.85))

    add_cover_line("DM FAQ Chatbot", size=16.0, bold=True, color=NAVY, space_after=5)
    add_cover_line(
        "Simple Rule-Based University FAQ Chatbot",
        size=12.5,
        bold=True,
        color=RGBColor(0x11, 0x18, 0x27),
        space_after=4,
    )
    add_cover_line(
        "Propositional Logic, Set Theory, Combinatorics, and Graph Theory in Action",
        size=10.5,
        italic=True,
        color=RGBColor(0x37, 0x41, 0x51),
        space_after=18,
    )

    add_cover_line("Discrete Mathematics (ECS211 / EAI211)", bold_label="Course: ", size=11.0, space_after=4)
    add_cover_line("III Semester, B.Tech (2026–27)", bold_label="Semester: ", size=11.0, space_after=4)
    add_cover_line("Prof. Abhinab Chakraborty", bold_label="Faculty In-Charge: ", size=11.0, space_after=4)
    add_cover_line("46", bold_label="Group Number: ", size=11.0, space_after=15)

    add_cover_line("Submitted By:", size=11.5, bold=True, color=RGBColor(0x11, 0x18, 0x27), space_after=5)
    add_cover_line("Dhruv Jha (25UG00484)", size=11.0, space_after=3)
    add_cover_line("Pranam Jogur (25UG00582)", size=11.0, space_after=3)
    add_cover_line("Aditya B (25UG00388)", size=11.0, space_after=3)
    add_cover_line("Nihal N (25UG00558)", size=11.0, space_after=15)

    add_cover_line("2026–2027", bold_label="Academic Year: ", size=10.5, space_after=4)
    add_cover_line("", bold_label="Live Application: ", link_text="https://dm-chatbot-project.vercel.app", size=10.5, space_after=0)

    # Start Section 2 on next page with Chanakya University header logo on EVERY page!
    start_content_section_with_college_header(doc)

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    p_toc_title = doc.add_paragraph()
    p_toc_title.paragraph_format.space_before = Pt(6)
    p_toc_title.paragraph_format.space_after = Pt(8)
    r_tt = p_toc_title.add_run("Table of Contents")
    r_tt.bold = True
    r_tt.font.name = "Calibri"
    r_tt.font.size = Pt(16)
    r_tt.font.color.rgb = NAVY
    p_toc = doc.add_paragraph()
    add_field(p_toc, 'TOC \\o "1-2" \\h \\z \\u')
    doc.add_page_break()

    # =========================================================================
    # 2. ABSTRACT
    # =========================================================================
    doc.add_heading("2. Abstract", level=1)
    p_body(
        doc,
        "This project designs, implements, and mathematically verifies a Simple Rule-Based University FAQ Chatbot "
        "built explicitly around Modules 1–4 of the Discrete Mathematics syllabus (ECS211 / EAI211). "
        "Student helpdesks frequently handle repetitive questions regarding tuition fees, payment deadlines, examinations, "
        "hostels, scholarships, library hours, and timetables. Naive keyword-matching scripts fail silently when users "
        "phrase queries with synonyms, combine multiple topics, ask questions involving negations, or trigger conflicting rules.",
    )
    p_body(
        doc,
        f"To solve this rigorously, we model the chatbot as a composed mathematical function "
        f"f = resolve ∘ fire ∘ evaluate ∘ preprocess operating over {len(keywords)} canonical keywords "
        f"(2^{len(keywords)} = {comb['total_assignments']} truth assignments) and {len(rules)} propositional-logic rules "
        f"(using sample placeholder FAQ replies). Every component directly applies Discrete Mathematics: "
        f"Module 1 provides propositional expression trees, truth tables, CNF/DNF forms, Modus Ponens inference, "
        f"predicate quantifiers, and three formal proofs; Module 2 supplies canonical word sets, a verified synonym "
        f"equivalence relation ({len(vocab)} words partitioned into {len(syn_classes)} classes), a specificity partial order "
        f"with its Hasse diagram, and function analysis; Module 3 evaluates combinatorics, two-way model counting, "
        f"Inclusion–Exclusion coverage ({cov['covered_enumeration']}/{cov['total_assignments']} = "
        f"{cov['coverage_probability']:.2%}), and uniform/conditional probabilities; and Module 4 models parse-tree traversals, "
        f"a rule-dependency DAG, and a connected conversation graph with BFS/DFS follow-up suggestions. An automated pytest suite "
        f"(29 tests) exhaustively checks every claim over all {comb['total_assignments']} assignments.",
    )

    # =========================================================================
    # 3. PROBLEM STATEMENT
    # =========================================================================
    doc.add_heading("3. Problem Statement", level=1)
    p_body(
        doc,
        "Universities receive hundreds of routine student inquiries every week covering tuition fees, payment cutoffs, "
        "examination schedules, hostel rooms, scholarships, and library timings. A simple rule-based FAQ chatbot automates "
        "these answers without requiring heavy machine-learning infrastructure or risking hallucinated responses.",
    )
    p_body(
        doc,
        "However, building a rule-based chatbot with ad-hoc if/elif string matching creates four concrete engineering problems:",
    )
    p_bullet(doc, "Synonyms such as 'tuition', 'dues', and 'challan' fail to trigger a rule written only for 'fee'.", "Vocabulary mismatch: ")
    p_bullet(doc, "When two rules match the same question (e.g., 'fee ∧ deadline' and 'fee'), the reply depends arbitrarily on the order of if-statements rather than logical specificity.", "Unpredictable rule conflicts: ")
    p_bullet(doc, "Authors accidentally introduce logically equivalent (duplicate) rules, mutually contradictory rules, or broad rules that are permanently shadowed by narrower rules.", "Hidden rule-base bugs: ")
    p_bullet(doc, "Without mathematical auditing, administrators cannot tell what percentage of possible queries are answered versus falling back to a default apology, nor explain to a user why a particular reply was selected.", "Lack of coverage guarantees and explainability: ")
    p_body(
        doc,
        "Real-world relevance: Explainable rule engines backed by formal logic, partial orders, and graphs are widely used "
        "in university student portals, banking compliance checkers, medical triage checklists, firewall policy analyzers, "
        "and customer-support routing systems where deterministic, auditable answers are legally or operationally required.",
    )

    # =========================================================================
    # 4. OBJECTIVES
    # =========================================================================
    doc.add_heading("4. Objectives", level=1)
    p_bullet(doc, "Formally model a rule-based university FAQ chatbot as a function composition f = resolve ∘ fire ∘ evaluate ∘ preprocess over a finite set of canonical keywords K and propositional rules Aj → Bj.")
    p_bullet(doc, "Implement all six core mathematical engines in clean, first-year-readable Python using only the standard library, keeping domain rules externalized in chatbot/rules.json.")
    p_bullet(doc, "Apply, implement, and verify every syllabus topic across Modules 1–4 (Logic & Proofs, Sets/Relations/Functions, Combinatorics & Probability, and Graph Theory).")
    p_bullet(doc, "Provide an interactive Explain Mode (in both CLI and Web UI) that exposes W(q), truth assignment v, firing rules, specificity resolution, Modus Ponens inference, and conversation-graph follow-up suggestions.")
    p_bullet(doc, "Build a Discrete Mathematics Analyzer that automatically detects redundant rules via truth tables, mutually exclusive pairs, coverage via Inclusion–Exclusion, Hasse diagrams, parse trees, and graph connectivity.")
    p_bullet(doc, "Verify three formal mathematical proofs (total function, structural induction, and cycle-free specificity order) both theoretically and exhaustively in pytest over all 2⁷ = 128 truth assignments.")

    # =========================================================================
    # 5. DISCRETE MATHEMATICS CONCEPTS USED
    # =========================================================================
    doc.add_heading("5. Discrete Mathematics Concepts Used", level=1)
    p_body(
        doc,
        "Below is an overview of each Discrete Mathematics concept required by the syllabus, its theoretical definition, "
        "and exactly how it is embedded inside our chatbot architecture. Detailed numerical audits and formal proofs appear in Section 9.",
    )

    doc.add_heading("5.1 Logic, Propositional Logic, Predicate Logic, and Proofs (Module 1)", level=2)
    p_body(
        doc,
        "Propositional logic studies declarative statements that are either True (T) or False (F), combined using "
        "logical connectives (¬, ∧, ∨, →, ↔). In our chatbot, each keyword kᵢ ∈ K induces an atomic proposition "
        "pᵢ = 'kᵢ ∈ W(q)', and each rule condition Aj is a compound proposition parsed into a recursive expression tree. "
        "Truth tables exhaustively evaluate a formula over all 2^n assignments to classify it as a tautology, contradiction, "
        "or contingency, verify logical equivalences (De Morgan, Distributive, Absorption, Implication laws), construct "
        "conditional/converse/contrapositive forms, and produce canonical CNF and DNF forms. Rule firing uses Modus Ponens "
        "(from Aj and Aj → Bj, conclude Bj). Predicate logic formalizes membership via the existential quantifier "
        "contains(q, k) ≡ ∃w ∈ W(q): w = k and expresses determinism via ∀v ∈ {T, F}ⁿ ∃! reply. Three formal proof techniques "
        "(proof by cases, structural induction, and proof by contradiction) establish correctness.",
    )

    doc.add_heading("5.2 Sets and Set Operations (Module 2)", level=2)
    p_body(
        doc,
        "A set is an unordered collection of distinct elements. We treat the canonical keyword universe K (|K| = 7) "
        "and each cleaned user query W(q) as sets, ignoring duplicate words and word order. Standard set operations "
        "(union ∪, intersection ∩, set difference \\, symmetric difference △, and complement with respect to K) "
        "describe query overlaps and rule satisfaction sets. The power set P(K) contains all 2⁷ = 128 possible keyword "
        "subsets—corresponding one-to-one with all truth assignments—and Venn diagrams visualize overlapping rule model sets.",
    )

    doc.add_heading("5.3 Relations and Functions (Module 2)", level=2)
    p_body(
        doc,
        "A binary relation R ⊆ A × A is an equivalence relation if it is reflexive, symmetric, and transitive; such a "
        "relation uniquely partitions A into disjoint equivalence classes. Our synonym vocabulary V (41 words) forms an "
        "equivalence relation partitioning V into 7 canonical keyword classes (e.g., [fee] = {challan, dues, fee, fees, "
        "payment, tuition}). A relation is a partial order (poset) if it is reflexive, antisymmetric, and transitive. "
        "After merging logically equivalent rules, rule specificity (Rj ⪯ Rk iff Aj ⇒ Ak) is a partial order whose "
        "Hasse diagram removes reflexive loops and transitive shortcuts to visualize the rule hierarchy. Finally, a "
        "function maps every domain element to exactly one codomain element: both the synonym map s: V → K and the "
        "chatbot pipeline f = resolve ∘ fire ∘ evaluate ∘ preprocess are analyzed for domain, codomain, range, "
        "injectivity (one-to-one), and surjectivity (onto).",
    )

    doc.add_heading("5.4 Combinatorics and Discrete Probability (Module 3)", level=2)
    p_body(
        doc,
        "Combinatorics counts finite configurations systematically. With n = 7 keywords, the Product Rule yields "
        "2⁷ = 128 truth assignments; combinations C(n, k) count distinct k-keyword conjunctive rules; permutations "
        "P(n, k) and P(m, k) count ordered keyword or rule-priority lists. The Principle of Inclusion–Exclusion (PIE) "
        "computes exact union sizes when sets overlap, allowing us to count every rule's satisfying models analytically "
        "and determine overall rule-base coverage versus fallback without brute-force enumeration. Assuming a uniform "
        "discrete distribution over all 128 assignments, P(Aj) = |models(Aj)| / 128 and conditional probabilities "
        "P(A | B) = |models(A ∧ B)| / |models(B)| quantify firing rates given a specific topic.",
    )

    doc.add_heading("5.5 Recurrence Relations (Connection to Tree & Truth-Table Growth)", level=2)
    p_body(
        doc,
        "Recurrence relations define sequences recursively from smaller subproblems. Two recurrences naturally govern "
        "our chatbot's complexity: (1) adding one keyword doubles the truth-table size, giving T(n) = 2·T(n − 1) with "
        "base case T(0) = 1, whose closed-form solution is T(n) = 2ⁿ (explaining why n = 7 gives 128 rows while large n "
        "becomes exponential); and (2) recursively evaluating a binary expression tree visits subtrees via "
        "E(T) = E(T_left) + E(T_right) + 1 (base case E(leaf) = 1), solving to E(T) = |V| operations—linear in formula size.",
    )

    doc.add_heading("5.6 Graph Theory and Trees (Module 4)", level=2)
    p_body(
        doc,
        "A tree is a connected acyclic graph satisfying |E| = |V| − 1. Every rule condition Aj is represented as a "
        "rooted expression (parse) tree; pre-order, in-order, and post-order traversals visit its nodes systematically, "
        "with post-order enabling bottom-up stack evaluation. A Directed Acyclic Graph (DAG) represents the full "
        "rule-dependency relation (edge Rj → Rk whenever Aj ⇒ Ak), inspected via adjacency lists, adjacency matrices, "
        "and in-/out-degrees. Finally, an undirected Conversation Graph connects related FAQ topics; Breadth-First "
        "Search (BFS) and Depth-First Search (DFS) prove connectivity, construct a spanning tree, compute shortest topic "
        "paths, and power suggested follow-up questions after every bot reply.",
    )

    # =========================================================================
    # 6. METHODOLOGY / WORKING PRINCIPLE
    # =========================================================================
    doc.add_heading("6. Methodology / Working Principle", level=1)
    p_body(
        doc,
        "Our chatbot processes every user question through a deterministic four-stage mathematical pipeline followed "
        "by graph-based follow-up generation, illustrated in Figure 1.",
    )
    add_figure(
        doc,
        "fig16_architecture_pipeline.png",
        1,
        "System architecture modeled as function composition f = resolve ∘ fire ∘ evaluate ∘ preprocess with conversation-graph follow-up suggestions.",
        max_width=6.2,
        max_height=2.6,
    )

    p_bullet(doc, "Lowercase the input string q, remove punctuation via regular expression [a-z]+, discard stopwords, and map every recognized synonym to its canonical representative in K via the synonym function s: V → K, yielding the set W(q).", "Stage 1 — preprocess(q): ")
    p_bullet(doc, "For each keyword kᵢ ∈ K, evaluate the existential predicate contains(q, kᵢ) ≡ ∃w ∈ W(q): w = kᵢ to produce the truth assignment v: K → {True, False}.", "Stage 2 — evaluate(W(q)): ")
    p_bullet(doc, "Evaluate every rule condition Aj as an expression tree under v (equivalent to post-order stack evaluation). Whenever Aj evaluates to True, Modus Ponens (Aj, Aj → Bj ⊢ Bj) adds rule Rj to the fired set.", "Stage 3 — fire(v): ")
    p_bullet(doc, "If no rule fires, ¬(A₁ ∨ … ∨ A₁₂) holds and the fallback reply is returned. If one or more rules fire, eliminate any rule Rk that is strictly dominated by a firing rule Rj (i.e., Aj ⇒ Ak and Ak ⇏ Aj). Among the remaining maximally specific rules, select the rule with the smallest numeric priority.", "Stage 4 — resolve(fired): ")
    p_bullet(doc, "Look up the winning rule's topic node in the undirected conversation graph and return 2 to 3 adjacent topic questions as suggested follow-ups.", "Stage 5 — followups(topic): ")

    p_body(
        doc,
        "Table 1 lists the complete 12-rule university FAQ knowledge base stored in chatbot/rules.json over the "
        "7 canonical keywords K = {fee, deadline, exam, hostel, scholarship, library, timetable}. All reply texts are "
        "explicitly marked [sample] placeholder data.",
    )
    rule_rows = [
        [r["id"], r["name"], r["formatted"], str(r["priority"]), r["topic"]]
        for r in rules
    ]
    add_table(
        doc,
        ["ID", "Rule Name", "Logical Condition (Aj)", "Priority", "Topic"],
        rule_rows,
        col_widths=[0.5, 1.9, 2.5, 0.7, 0.9],
        font_size=8.6,
    )
    p_body(
        doc,
        "Notice how the rule base intentionally includes negation (R3, R7, R9, R10, R12), disjunction (R6, R11, R12), "
        "a 3-level specificity chain (R2 ⇒ R1 ⇒ R4), a multiple-parent rule (R2 ⇒ R6), overlapping fee/exam rules, "
        "and one deliberately redundant De Morgan equivalent rule (R12: ¬(¬fee ∨ ¬deadline) ≡ R1: fee ∧ deadline) so "
        "that our truth-table equivalence analyzer has a real redundancy finding to detect.",
    )

    # =========================================================================
    # 7. IMPLEMENTATION
    # =========================================================================
    doc.add_heading("7. Implementation", level=1)
    p_body(
        doc,
        f"The system is implemented in Python 3.11. To ensure clarity and zero black-box shortcuts, all six core "
        f"mathematical modules use exclusively the Python standard library and total just {total_nonblank} non-blank "
        f"lines of readable, first-year-friendly code. External libraries are restricted to the user interface "
        f"(Streamlit), mathematical plotting (Matplotlib and NetworkX), automated testing (pytest), and document/screenshot "
        f"generation (python-docx, python-pptx, Pillow). Figure 2 shows the exact workspace folder layout.",
    )
    add_figure(
        doc,
        "fig15_project_folder_structure.png",
        2,
        "Workspace folder structure of DM_Chatbot_Project (terminal output rendered from a real run).",
        max_width=5.6,
        max_height=7.2,
    )

    mod_rows = [
        ["chatbot/rules.json", "External Data", "7 keywords, 7 synonym classes (41 words), 12 rules, conversation graph"],
        ["chatbot/logic.py", f"Module 1 ({core_counts['logic.py'][1]} SLOC)", "Recursive-descent parser, eval_tree, truth tables, CNF/DNF, logical laws, Proof 2"],
        ["chatbot/preprocess.py", f"Module 2 ({core_counts['preprocess.py'][1]} SLOC)", "Word set W(q), synonym map, contains(q,k) predicate, set ops, power set"],
        ["chatbot/relations.py", f"Module 2 ({core_counts['relations.py'][1]} SLOC)", "Equivalence relation & classes, partial order & Hasse edges, function analyzer"],
        ["chatbot/engine.py", f"Pipeline ({core_counts['engine.py'][1]} SLOC)", "Modus Ponens fire(), specificity resolve(), answer(), Proofs 1 & 3 checks"],
        ["chatbot/analyzer.py", f"Modules 1 & 3 ({core_counts['analyzer.py'][1]} SLOC)", "Equivalence/contradiction/overlap, combinatorics, 2-way counting, PIE, probability"],
        ["chatbot/graphs.py", f"Module 4 ({core_counts['graphs.py'][1]} SLOC)", "Pre/in/post-order traversals, rule DAG matrix/degrees, BFS/DFS, shortest path"],
        ["chatbot/cli.py & app_web.py", "Interfaces", "Terminal CLI (--explain, --analyze) and Streamlit Web App with live Analyzer"],
    ]
    add_table(doc, ["File", "Role / Size", "Key Responsibilities"], mod_rows, col_widths=[1.75, 1.35, 3.4], font_size=8.6)

    p_body(doc, "Three short excerpts below illustrate how directly the Python code mirrors the mathematical definitions:")

    add_code_block(
        doc,
        "Excerpt 1 — Recursive Expression-Tree Evaluation (chatbot/logic.py : eval_tree)",
        """def eval_tree(expr, assignment: dict[str, bool]) -> bool:
    \"\"\"Evaluate a propositional expression tree under truth assignment v: K -> {True, False}.\"\"\"
    node = _tree(expr)
    if node["op"] == "ATOM":
        return bool(assignment[node["name"]])
    if node["op"] == "NOT":
        return not eval_tree(node["child"], assignment)
    return _apply_binary(node["op"], eval_tree(node["left"], assignment), eval_tree(node["right"], assignment))""",
    )
    p_body(
        doc,
        "In Excerpt 1, the base case looks up an atomic keyword in the truth assignment v, and the recursive cases "
        "mirror the exact truth-table definitions of ¬, ∧, ∨, →, and ↔.",
    )

    add_code_block(
        doc,
        "Excerpt 2 — Specificity Poset Conflict Resolution (chatbot/engine.py : resolve)",
        """    spec = kb["specificity"]
    most_specific = [
        rj for rj in fired_rules
        if not any((rk["id"], rj["id"]) in spec and (rj["id"], rk["id"]) not in spec
                   for rk in fired_rules if rk["id"] != rj["id"])
    ]
    most_specific.sort(key=lambda r: (r["priority"], r["id"]))
    winner = most_specific[0]""",
    )
    p_body(
        doc,
        "In Excerpt 2, any firing rule Rj that is strictly implied by another firing rule Rk (Rk ⇒ Rj but Rj ⇏ Rk) "
        "is eliminated. Remaining incomparable or equivalent rules break ties deterministically by priority.",
    )

    add_code_block(
        doc,
        "Excerpt 3 — Post-Order Stack Evaluation of Expression Trees (chatbot/graphs.py : eval_postorder)",
        """def eval_postorder(expr, assignment: dict[str, bool]) -> bool:
    \"\"\"Evaluate a propositional formula via a stack over its post-order tree traversal.\"\"\"
    stack = []
    for tok in postorder(expr):
        if tok == "¬":
            stack.append(not stack.pop())
        elif tok in ("∧", "∨", "→", "↔"):
            r, l = stack.pop(), stack.pop()
            ops = {"∧": l and r, "∨": l or r, "→": (not l) or r, "↔": l == r}
            stack.append(ops[tok])
        else:
            stack.append(bool(assignment[tok]))
    return stack[0]""",
    )
    p_body(
        doc,
        "In Excerpt 3, visiting the expression tree in post-order guarantees both child truth values are pushed onto "
        "the stack before their parent operator executes, matching recursive tree evaluation on every assignment.",
    )

    # =========================================================================
    # 8. RESULTS AND OUTPUT
    # =========================================================================
    doc.add_heading("8. Results and Output", level=1)
    p_body(
        doc,
        "Figures 3 through 7 show real screenshots captured from the live deployed web application "
        "(https://dm-chatbot-project.vercel.app) demonstrating all core chatbot behaviours with Explain Mode enabled: "
        "a simple single-rule query, multi-rule specificity resolution, a negation rule (¬), a disjunction rule (∨), "
        "and the fallback condition.",
    )

    add_figure(
        doc,
        "fig01_web_simple_question.png",
        3,
        "Web chatbot answering a simple query ('How do hostel rooms and mess work?'): synonyms map to {hostel}, single rule R9 fires, and conversation-graph follow-ups appear.",
    )
    add_figure(
        doc,
        "fig02_web_specificity_winner.png",
        4,
        "Conflict resolution by strict specificity ('What is the lastdate for tuition dues with scholarship waiver?'): five rules fire (R1, R2, R4, R6, R12) and R2 wins because R2 ⇒ R1, R4, R6, R12.",
    )
    add_figure(
        doc,
        "fig03a_web_negation_rule.png",
        5,
        "Negation rule firing ('What is the tuition fee?'): deadline is False, so R3 (fee ∧ ¬deadline) and R4 (fee) both fire, and R3 wins by strict specificity.",
    )
    add_figure(
        doc,
        "fig03b_web_or_rule.png",
        6,
        "Disjunction (OR) rule firing ('When is the scholarship cutoff date?'): R6 (deadline ∧ (exam ∨ scholarship)) evaluates to True because scholarship is True.",
    )
    add_figure(
        doc,
        "fig04_web_fallback.png",
        7,
        "Fallback reply ('Where is the campus cafeteria?'): no keyword in K matches, all 12 rule conditions evaluate to False, and ¬(A₁ ∨ … ∨ A₁₂) triggers the fallback.",
    )

    p_body(
        doc,
        "Table 2 summarizes ten representative test queries executed live through answer(q, kb), confirming that "
        "synonyms, compound connectives, specificity dominance, priority tie-breaking, and fallbacks all behave "
        "deterministically.",
    )
    demo_qs = [
        "How do hostel rooms and mess work?",
        "What is the tuition fee?",
        "When is the fee payment deadline?",
        "What is the lastdate for tuition dues with scholarship waiver?",
        "Show me the midsem examination schedule.",
        "When is the scholarship cutoff date?",
        "Tell me about exam deadline.",
        "What are the library timings?",
        "Tell me about tuition fee and exam rules.",
        "Where is the campus cafeteria?",
    ]
    sample_io_rows = []
    for dq in demo_qs:
        r = answer(dq, kb)
        w_str = "{" + ", ".join(sorted(r["word_set"])) + "}" if r["word_set"] else "∅"
        fired_str = ", ".join(r["fired_rules"]) if r["fired_rules"] else "(none)"
        sample_io_rows.append([dq, w_str, fired_str, r["winner"] or "FALLBACK", r["reason"]])
    add_table(
        doc,
        ["Sample Question", "W(q)", "Fired Rules", "Winner", "Resolution Reason"],
        sample_io_rows,
        col_widths=[2.15, 1.25, 1.1, 0.75, 1.25],
        font_size=8.3,
    )

    p_body(
        doc,
        "All 29 automated pytest unit and exhaustive verification tests pass in ~1 second, validating every mathematical "
        "claim across all 2⁷ = 128 assignments (Figure 8).",
    )
    add_figure(
        doc,
        "fig14_pytest_passing.png",
        8,
        "Complete pytest run showing all 29 tests passing across Modules 1–4 and 20 end-to-end sample queries (terminal output rendered from a real run).",
        max_width=6.0,
        max_height=4.0,
    )

    # =========================================================================
    # 9. ANALYSIS AND APPLICATION OF DISCRETE MATHEMATICS (MOST IMPORTANT!)
    # =========================================================================
    doc.add_heading("9. Analysis and Application of Discrete Mathematics", level=1)
    p_body(
        doc,
        "This section is the core of our report. Organized by Modules 1–4 of the syllabus, it presents the exact verified "
        "outputs generated by running our codebase, three formal mathematical proofs with matching exhaustive code checks, "
        "and a clear explanation of why each mathematical structure is necessary and how it improves the chatbot.",
    )

    # ---- 9.1 MODULE 1 ----
    doc.add_heading("9.1 Module 1: Logic and Proofs", level=2)
    p_body(
        doc,
        "Why Logic is Necessary: Plain substring matching cannot express compound exclusions ('fee AND NOT deadline') "
        "or shared alternatives ('deadline AND (exam OR scholarship)'), nor can it verify whether two rules say the same "
        "thing in different words. Representing every rule condition Aj as a propositional formula enables exact "
        "truth-table auditing, normal-form conversion, and formal proof of correctness.",
    )
    p_body(
        doc,
        f"Truth Table, Normal Forms, and Rule Variants (Rule R6): Table 3 and Figure 9 present the complete 2³ = 8-row "
        f"truth table for R6: {r6['formatted']}, which evaluates to True on 3 of 8 local rows (equivalently 3 × 2⁴ = 48 "
        f"of 128 global assignments), classifying it as a contingency. All 12 rules in rules.json are contingencies "
        f"(none is a vacuous tautology or dead contradiction).",
    )
    tt_rows = [[("T" if v[c] else "F") for c in cols_r6] + [("T" if res else "F")] for v, res in rows_r6]
    add_table(doc, cols_r6 + ["R6 Result"], tt_rows, col_widths=[1.4, 1.4, 1.4, 1.4], font_size=8.8)

    p_bullet(doc, f"{dnf_r6}", "Canonical DNF (R6): ")
    p_bullet(doc, f"{cnf_r6}", "Canonical CNF (R6): ")
    p_bullet(doc, f"Conditional: {variants_r6['conditional']}  |  Converse: {variants_r6['converse']}  |  Contrapositive: {variants_r6['contrapositive']} (logically equivalent to conditional).", "Rule Implication Variants (R6): ")

    add_figure(
        doc,
        "fig05_truth_table_r6.png",
        9,
        "Live Web App Analyzer screenshot (Module 1) showing the complete 8-row truth table for R6: (deadline ∧ (exam ∨ scholarship)) with the active matching query row highlighted.",
    )

    p_body(
        doc,
        f"Logical Laws, Redundancy, and Contradictions: All {sum(laws.values())}/{len(laws)} fundamental equivalences "
        f"(De Morgan for AND/OR, Distributive, Absorption, Implication Law p → q ≡ ¬p ∨ q, and Contrapositive Law) "
        f"passed exhaustive verification. Running the rule-base analyzer (Figure 10) over all 66 rule pairs automatically "
        f"detected: (1) 1 redundant equivalent pair {eq_pairs} — R12 (¬(¬fee ∨ ¬deadline)) is logically equivalent to "
        f"R1 (fee ∧ deadline) by De Morgan's Law; (2) {len(contra_pairs)} mutually exclusive pairs whose conjunction is a "
        f"contradiction (e.g., R1 & R3, R5 & R7, R4 & R9); and (3) {len(overlaps)} overlapping pairs that can fire "
        f"simultaneously and therefore require our specificity partial order.",
    )
    add_figure(
        doc,
        "fig06_equivalence_contradiction_report.png",
        10,
        "Live Analyzer screenshot of the Module 1 equivalence (R1 ≡ R12), contradiction, overlap, logical-law, and proof verification report.",
    )

    p_body(
        doc,
        "Predicate Logic Formalization: Membership of a keyword in a preprocessed question is defined using the "
        "existential quantifier: contains(q, k) ≡ ∃w ∈ W(q): w = k (implemented in preprocess.contains). "
        "Deterministic totality of the chatbot is expressed using universal and uniqueness quantifiers: "
        "∀v ∈ {T, F}⁷ ∃! y ∈ (Replies ∪ {fallback}) such that f(v) = y.",
    )

    add_callout(
        doc,
        "Theorem 1 (Proof by Cases): The Chatbot Defines a Total Function (∀v ∃! reply)",
        [
            "Claim: Every truth assignment v : K → {T, F} produces at least one and at most one reply.",
            "Proof (by cases on the set F(v) = {Rj : eval(Aj, v) = T} of firing rules):",
            "• Case 1 (F(v) = ∅): No rule condition holds, so ¬(A₁ ∨ … ∨ A₁₂) is True and resolve() returns the single fallback reply.",
            "• Case 2 (|F(v)| = 1): Exactly one rule Rj fires; it cannot be dominated by any other firing rule, so resolve() returns Bj uniquely.",
            "• Case 3 (|F(v)| ≥ 2): By Theorem 3, the strict specificity relation on firing rules has no cycles; because F(v) is finite and non-empty, its set of minimal (most-specific) elements M(v) is non-empty. Sorting M(v) by distinct numeric priorities (with rule ID as tie-breaker) selects a single unique winner.",
            "In all three exhaustive cases, exactly one reply is produced. Q.E.D.",
            f"Exhaustive Code Check (engine.verify_total_function): Checked all {p1['domain_size']}/{p1['domain_size']} assignments → unique = {p1['all_assignments_have_unique_reply']}.",
        ],
    )

    add_callout(
        doc,
        "Theorem 2 (Proof by Structural Induction): Expression-Tree Evaluation Matches Truth-Table Semantics",
        [
            "Claim: For every well-formed propositional formula φ and every truth assignment v : K → {T, F}, recursive tree evaluation eval_tree(parse(φ), v) equals the truth-table semantic value ⟦φ⟧_v.",
            "• Base Case: φ is an atomic keyword k ∈ K. parse(k) produces an ATOM leaf; eval_tree returns v(k) = ⟦k⟧_v directly.",
            "• Inductive Hypothesis: Assume eval_tree(T_α, v) = ⟦α⟧_v and eval_tree(T_β, v) = ⟦β⟧_v for all strictly smaller subformulas α, β.",
            "• Inductive Step: If φ = ¬α, eval_tree returns ¬eval_tree(T_α, v) = ¬⟦α⟧_v = ⟦¬α⟧_v by the inductive hypothesis. If φ = α ∘ β for ∘ ∈ {∧, ∨, →, ↔}, eval_tree evaluates both child subtrees and applies the exact truth-table operator ∘, yielding ⟦α⟧_v ∘ ⟦β⟧_v = ⟦α ∘ β⟧_v.",
            "By structural induction on the parse tree, equality holds for every formula φ. Q.E.D.",
            f"Exhaustive Code Check (logic.verify_structural_induction): Verified across all {len(rules)} rules × {comb['total_assignments']} assignments = {len(rules)*comb['total_assignments']} evaluations → PASS ({p2_all}).",
        ],
    )

    add_callout(
        doc,
        "Theorem 3 (Proof by Contradiction): Merged Specificity Relation Is Acyclic, Guaranteeing a Winner",
        [
            "Claim: Once logically equivalent rules are collapsed into equivalence classes [R], the strict specificity relation [Rj] ≺ [Rk] (meaning Aj ⇒ Ak and Ak ⇏ Aj) contains no directed cycle; hence every non-empty firing set has a minimal (most-specific) element.",
            "Proof (by contradiction): Suppose for contradiction that a directed cycle [R_a1] ≺ [R_a2] ≺ … ≺ [R_at] ≺ [R_a1] exists (t ≥ 2).",
            "1. By transitivity of logical implication (⇒), following the path from [R_a1] to [R_a2] and back around the cycle yields both A_a1 ⇒ A_a2 and A_a2 ⇒ A_a1.",
            "2. Therefore A_a1 ≡ A_a2, meaning R_a1 and R_a2 are logically equivalent and belong to the same equivalence class ([R_a1] = [R_a2]).",
            "3. This contradicts the definition of strict specificity [R_a1] ≺ [R_a2], which requires A_a2 ⇏ A_a1 (distinct classes).",
            "Hence no cycle can exist. In any finite acyclic relation, every non-empty subset has at least one minimal element, so a most-specific winner always exists. Q.E.D.",
            f"Exhaustive Code Check (engine.verify_no_cycles_after_merge): Merged {len(rules)} rules into {p3['num_classes']} classes (R1 ≡ R12); Kahn's topological sort confirms is_acyclic = {p3['is_acyclic']}.",
        ],
    )

    # ---- 9.2 MODULE 2 ----
    doc.add_heading("9.2 Module 2: Set Theory (Sets, Relations, and Functions)", level=2)
    p_body(
        doc,
        "Why Set Theory, Relations, and Functions are Necessary: Modeling queries as sets eliminates order/duplication "
        "noise; modeling synonyms as an equivalence relation guarantees consistent vocabulary canonicalization without "
        "contradictory overlaps; modeling rule specificity as a partial order eliminates arbitrary if-else ordering bugs; "
        "and analyzing the bot as a function reveals shadowed/unreachable rules.",
    )
    p_body(
        doc,
        f"Sets, Power Set, and Venn Diagram: With K = {{{', '.join(keywords)}}}, |P(K)| = 2⁷ = 128 subsets. "
        f"For sample sets A = {{fee, deadline}} and B = {{deadline, exam}} in universe K, our code computes "
        f"A ∪ B = {{{', '.join(sorted(sample_set_ops['union']))}}}, A ∩ B = {{{', '.join(sorted(sample_set_ops['intersection']))}}}, "
        f"A \\ B = {{{', '.join(sorted(sample_set_ops['difference_a_minus_b']))}}}, and "
        f"K \\ A = {{{', '.join(sorted(sample_set_ops['complement_a']))}}}. Figure 11 draws the exact 3-set Venn diagram "
        f"of satisfying truth assignments for R4 (fee), R6 (deadline ∧ (exam ∨ scholarship)), and R8 (exam), where all "
        f"8 disjoint regions are non-empty and sum to {sum(venn_counts.values())} (union = {128 - venn_counts['000']}, "
        f"outside = {venn_counts['000']}).",
    )
    add_figure(
        doc,
        "fig08_venn_diagram.png",
        11,
        "Three-set Venn diagram of satisfying assignments for R4 (64), R6 (48), and R8 (64) across all 2⁷ = 128 assignments.",
        max_width=5.5,
        max_height=4.0,
    )

    p_body(
        doc,
        f"Synonym Equivalence Relation: On the {len(vocab)}-word vocabulary V, relations.check_equivalence_relation "
        f"exhaustively verified reflexive = {syn_eq['reflexive']}, symmetric = {syn_eq['symmetric']}, and "
        f"transitive = {syn_eq['transitive']}, partitioning V into {len(syn_classes)} disjoint equivalence classes (Table 4).",
    )
    syn_rows = [[canon, ", ".join(words), str(len(words))] for canon, words in kb["synonym_classes"].items()]
    add_table(doc, ["Canonical Keyword (k ∈ K)", "Equivalence Class [k] ⊆ V", "Size"], syn_rows, col_widths=[1.6, 4.1, 0.8], font_size=8.8)

    p_body(
        doc,
        f"Specificity Partial Order & Hasse Diagram: Before merging equivalent rules, the raw 12-rule specificity relation "
        f"is reflexive ({raw_po['reflexive']}) and transitive ({raw_po['transitive']}) but NOT antisymmetric "
        f"({raw_po['antisymmetric']}) because R1 ⇒ R12 and R12 ⇒ R1 while R1 ≠ R12. After collapsing equivalent rules "
        f"into {len(reps)} equivalence classes ({merged_groups['R1']} merged), check_partial_order confirms reflexive = "
        f"{po_check['reflexive']}, antisymmetric = {po_check['antisymmetric']}, and transitive = {po_check['transitive']} "
        f"(a valid poset!). Removing reflexive loops and the transitive shortcut R2 ⇒ R4 yields the {len(h_edges)} Hasse "
        f"cover edges {h_edges}, visualized in Figure 12.",
    )
    add_figure(
        doc,
        "fig09_hasse_diagram.png",
        12,
        "Hasse diagram of the rule specificity partial order after merging [R1, R12], highlighting the omitted transitive edge R2 ⇒ R4.",
        max_width=6.0,
        max_height=3.6,
    )

    p_body(
        doc,
        "Function Analysis: Table 5 contrasts the two key functions in our project—the synonym map s: V → K and the "
        "overall chatbot function f: {T, F}⁷ → Replies ∪ {fallback} (built by composition f = resolve ∘ fire ∘ evaluate ∘ preprocess).",
    )
    fn_rows = [
        [
            "Synonym Map s: V → K",
            f"|V| = {syn_fn['domain_size']} words",
            f"|K| = {syn_fn['codomain_size']} keywords",
            f"{syn_fn['range_size']} keywords",
            f"No (e.g., '{syn_fn['non_injective_witness'][0]}' & '{syn_fn['non_injective_witness'][1]}' → '{syn_fn['non_injective_witness'][2]}')",
            "Yes (all 7 keywords hit)",
        ],
        [
            "Chatbot f: {T,F}⁷ → Replies∪{FB}",
            f"2⁷ = {p1['domain_size']} assignments",
            f"{p1['codomain_size']} (12 rules + FB)",
            f"{p1['range_size']} outputs",
            "No (128 inputs > 13 outputs; Pigeonhole Principle)",
            f"No (unreached: {', '.join(sorted(p1['unreached_codomain']))})",
        ],
    ]
    add_table(doc, ["Function", "Domain", "Codomain", "Range", "Injective?", "Surjective (Onto)?"], fn_rows, col_widths=[1.4, 0.9, 0.95, 0.75, 1.35, 1.15], font_size=8.2)
    p_body(
        doc,
        "Insight: Discovering that f is NOT surjective immediately reveals a subtle rule-base quality issue—R4 ('fee') "
        "is shadowed because R1 ('fee ∧ deadline') and R3 ('fee ∧ ¬deadline') partition all 'fee' assignments; similarly "
        "R8 ('exam') is shadowed by R5 and R7, and R12 is shadowed by its higher-priority De Morgan twin R1.",
    )

    # ---- 9.3 MODULE 3 ----
    doc.add_heading("9.3 Module 3: Combinatorics and Discrete Probability", level=2)
    p_body(
        doc,
        "Why Combinatorics & Probability are Necessary: Counting and Inclusion–Exclusion let us quantify rule-base "
        "coverage, detect blind spots (fallback assignments), and predict how often each rule triggers—without manually "
        "testing every user phrasing. Under the stated uniform probability assumption (each of the 2⁷ = 128 truth "
        "assignments has equal probability 1/128), firing and conditional probabilities follow directly from model counts.",
    )
    p_bullet(doc, f"Total truth assignments: 2⁷ = {comb['total_assignments']}.", "Product Rule: ")
    p_bullet(doc, f"Possible k-keyword conjunctive rules C(7, k): " + ", ".join(f"C(7,{k})={v}" for k, v in comb["combinations_C_n_k"].items()) + ".", "Combinations: ")
    p_bullet(doc, f"Ordered 3-keyword selections P(7, 3) = {comb['permutations_P_n_3']}; ordered top-3 rule priority rankings P(12, 3) = {comb['rule_priority_P_m_3']} (and 12! = {comb['total_rule_orderings']:,} total orderings).", "Permutations: ")

    p_body(
        doc,
        f"Coverage via Inclusion–Exclusion: Eliminating subsumed rules leaves the {len(cov['maximal_rules_for_pie'])} "
        f"maximal coverage rules {cov['maximal_rules_for_pie']}. Applying the Principle of Inclusion–Exclusion across "
        f"intersection sizes 1 through {len(cov['maximal_rules_for_pie'])} yields alternating layer sums "
        f"{cov['pie_layer_sums']}, giving an exact covered union of {cov['covered_inclusion_exclusion']} assignments "
        f"({cov['coverage_probability']:.2%}) and exactly {cov['fallback_count']} fallback assignments "
        f"({cov['fallback_probability']:.2%}), matching direct enumeration ({cov['covered_enumeration']}/128) identically.",
    )

    p_body(
        doc,
        "Two-Way Model Counting and Uniform Probability Table: Table 6 and Figure 13 show that for EVERY single rule, "
        "exhaustive enumeration over all 128 rows agrees 100% with the analytical Product-Rule / Inclusion–Exclusion formula. "
        "Notice also that summing P(wins) across all 12 rules plus P(fallback) = 6/128 = 0.0469 equals exactly 1.0000.",
    )
    prob_rows = [
        [r["id"], r["condition"], str(r["models_enum"]), r["formula"], f"{r['p_fires']:.4f}", str(r["wins"]), f"{r['p_wins']:.4f}"]
        for r in ptable
    ]
    add_table(
        doc,
        ["Rule", "Condition", "Enum", "Analytical Formula (= Count)", "P(fires)", "Wins", "P(wins)"],
        prob_rows,
        col_widths=[0.48, 1.72, 0.5, 1.9, 0.65, 0.55, 0.7],
        font_size=8.1,
    )

    p_body(doc, "Conditional Probabilities (Uniform Model): Table 7 evaluates key conditional probabilities P(Rj | k) = |models(Aj ∧ k)| / |models(k)|.")
    add_table(
        doc,
        ["Conditional Event", "|models(Aj ∧ k)|", "|models(k)|", "Exact Fraction", "Decimal"],
        [
            ["P(R1 | fee)", str(cp_r1["joint_models"]), str(cp_r1["given_models"]), f"{cp_r1['joint_models']}/{cp_r1['given_models']}", f"{cp_r1['probability']:.4f}"],
            ["P(R2 | fee)", str(cp_r2["joint_models"]), str(cp_r2["given_models"]), f"{cp_r2['joint_models']}/{cp_r2['given_models']}", f"{cp_r2['probability']:.4f}"],
            ["P(R6 | deadline)", str(cp_r6["joint_models"]), str(cp_r6["given_models"]), f"{cp_r6['joint_models']}/{cp_r6['given_models']}", f"{cp_r6['probability']:.4f}"],
            ["P(R11 | library)", str(cp_r11["joint_models"]), str(cp_r11["given_models"]), f"{cp_r11['joint_models']}/{cp_r11['given_models']}", f"{cp_r11['probability']:.4f}"],
        ],
        col_widths=[1.6, 1.3, 1.2, 1.2, 1.2],
        font_size=8.8,
    )
    add_figure(
        doc,
        "fig07_coverage_probability_tables.png",
        13,
        "Live Analyzer Module 3 view showing combinatorics metrics, Inclusion–Exclusion coverage (122/128), two-way model counts, and conditional probabilities.",
        max_width=5.6,
        max_height=7.4,
    )

    # ---- 9.4 MODULE 4 ----
    doc.add_heading("9.4 Module 4: Graph Theory (Graphs, Trees, and Connectivity)", level=2)
    p_body(
        doc,
        "Why Graph Theory is Necessary: Trees naturally represent nested logical operators and guarantee linear-time "
        "evaluation; Directed Acyclic Graphs formalize rule dependencies and prove conflict resolution terminates "
        "without infinite loops; and an undirected topic graph turns a stateless single-turn FAQ bot into a connected, "
        "guided conversational assistant via BFS and DFS.",
    )
    p_body(
        doc,
        f"Expression Parse Tree & Traversals: Figure 14 displays the binary parse tree for R6: {r6['formatted']} "
        f"(|V| = 5 nodes, |E| = 4 = |V| − 1 edges). Its three standard traversals are: Pre-order = [{' '.join(preorder(r6['tree']))}], "
        f"In-order = [{' '.join(inorder(r6['tree']))}], and Post-order = [{' '.join(postorder(r6['tree']))}]. "
        f"Our test suite verifies that post-order stack evaluation (graphs.eval_postorder) agrees identically with "
        f"recursive eval_tree across all 12 rules × 128 assignments.",
    )
    add_figure(
        doc,
        "fig10_parse_tree_r6.png",
        14,
        "Expression (parse) tree for rule R6: deadline ∧ (exam ∨ scholarship) showing Pre-order, In-order, and Post-order traversals.",
        max_width=5.6,
        max_height=3.8,
    )

    p_body(
        doc,
        f"Rule-Dependency DAG: Over the {len(dag['nodes'])} merged equivalence classes, directed edges Rj → Rk denote "
        f"strict implication Aj ⇒ Ak (|E| = {len(dag['edges'])} edges, including the transitive edge R2 → R4 omitted "
        f"from the Hasse diagram). Kahn's topological sort confirms is_dag = {dag['is_dag']} with valid topological order "
        f"{dag['topological_order']}. Table 8 lists the adjacency list and in-/out-degrees (verifying the directed "
        f"Handshaking Lemma: ∑ in-deg = ∑ out-deg = {sum(dag['in_degree'].values())} = |E|), and Table 9 prints the "
        f"11 × 11 adjacency matrix.",
    )
    dag_deg_rows = [
        [u, str(dag["in_degree"][u]), str(dag["out_degree"][u]), ", ".join(dag["adj_list"][u]) or "—"]
        for u in dag["nodes"]
    ]
    add_table(doc, ["Rule Class", "In-Degree d⁻", "Out-Degree d⁺", "Adjacency List (Aj ⇒ Ak)"], dag_deg_rows, col_widths=[1.1, 1.1, 1.2, 3.1], font_size=8.4)

    mat_headers = ["From \\ To"] + dag["nodes"]
    mat_rows = [[dag["nodes"][i]] + [str(v) for v in dag["adj_matrix"][i]] for i in range(len(dag["nodes"]))]
    add_table(doc, mat_headers, mat_rows, col_widths=[0.85] + [0.51] * len(dag["nodes"]), font_size=7.6)

    p_body(
        doc,
        f"Conversation Graph, Connectivity, BFS Spanning Tree & Shortest Path: The 7-topic conversation graph has "
        f"|V| = {len(conv_adj)} vertices and |E| = {sum(len(v) for v in conv_adj.values()) // 2} undirected edges. "
        f"Running graphs.check_connectivity proves is_connected = {conn['is_connected']} ({conn['num_components']} "
        f"component, isolated topics = {conn['isolated_nodes']}). Starting from 'fee', BFS visits {bfs_fee['order']} "
        f"and builds a spanning tree of {len(bfs_fee['tree_edges'])} = |V| − 1 edges: {bfs_fee['tree_edges']}; "
        f"DFS visits {dfs_fee}. BFS finds the shortest path from 'scholarship' to 'library' as "
        f"{' → '.join(sp_sch_lib)} (distance = {len(sp_sch_lib) - 1} edges), illustrated in Figure 15.",
    )
    add_figure(
        doc,
        "fig11_conversation_graph_bfs.png",
        15,
        "Undirected topic conversation graph showing vertex degrees, BFS spanning tree from 'fee' (blue), and shortest path scholarship → deadline → exam → library (red).",
        max_width=6.0,
        max_height=3.6,
    )

    # =========================================================================
    # 10. LIMITATIONS AND FUTURE SCOPE
    # =========================================================================
    doc.add_heading("10. Limitations and Future Scope", level=1)
    p_body(doc, "An honest academic assessment highlights four current limitations and clear directions for future work:")
    p_bullet(doc, "Bag-of-words preprocessing ignores word order and natural-language negation phrases such as 'not interested in hostel'; our ¬ operator checks whether a canonical keyword is absent from W(q), not grammatical sentiment.", "Limitation 1 — Surface preprocessing: ")
    p_bullet(doc, "Truth-table analysis scales as O(2ⁿ) with the number of keywords n. While instantaneous for n = 7 (128 assignments), expanding to n = 30+ keywords would require a SAT solver (e.g., DPLL/CDCL) or Binary Decision Diagrams (BDDs) instead of full truth tables.", "Limitation 2 — Exponential truth-table scaling: ")
    p_bullet(doc, "Module 3 probabilities assume every truth assignment is equally likely (1/128). Real campus queries are skewed (e.g., fee and exam queries peak before deadlines).", "Limitation 3 — Uniform probability assumption: ")
    p_bullet(doc, "All FAQ replies in rules.json are sample placeholders ([sample]) and synonyms are manually curated rather than learned from institutional logs.", "Limitation 4 — Sample data & static lexicon: ")

    p_body(doc, "Future Scope:", bold_prefix="")
    p_bullet(doc, "Replace brute-force truth-table entailment with a SAT solver or BDD engine to scale to hundreds of university FAQ topics.")
    p_bullet(doc, "Estimate empirical keyword distributions from anonymized helpdesk logs to compute realistic Bayesian probabilities and optimize rule priorities.")
    p_bullet(doc, "Add multi-turn state tracking (finite-state automaton / weighted conversation graph) and lightweight lemmatization/spell-correction while preserving full formal explainability.")

    # =========================================================================
    # 11. CONCLUSION
    # =========================================================================
    doc.add_heading("11. Conclusion", level=1)
    p_body(
        doc,
        f"We successfully designed, implemented, tested, and verified a complete Rule-Based University FAQ Chatbot "
        f"grounded in Modules 1–4 of the Discrete Mathematics syllabus. Rather than treating Discrete Mathematics "
        f"as abstract theory disconnected from software engineering, every module solved a tangible engineering problem: "
        f"propositional logic and Modus Ponens powered explainable reasoning; set theory and equivalence relations unified "
        f"synonyms; partial orders and Hasse diagrams resolved rule conflicts deterministically; combinatorics and "
        f"Inclusion–Exclusion audited coverage (122/128 = 95.31%) and detected shadowed rules; and graph theory enabled "
        f"parse-tree evaluation, DAG verification, and connected follow-up suggestions. The resulting codebase is concise "
        f"({total_nonblank} non-blank core lines across 6 modules, standard library only), fully verified by 29 automated "
        f"pytest checks, and transparent enough for every team member to explain line by line during the viva.",
    )

    # =========================================================================
    # 12. REFERENCES
    # =========================================================================
    doc.add_heading("12. References", level=1)
    refs = [
        "[1] K. H. Rosen, Discrete Mathematics and Its Applications, 8th ed., McGraw-Hill Education, 2019. (Primary course textbook)",
        "[2] B. Kolman, R. C. Busby, and S. C. Ross, Discrete Mathematical Structures, 6th ed., Pearson Education, 2009. (Course textbook)",
        "[3] NPTEL Discrete Mathematics Video Lecture Series, https://www.youtube.com/watch?v=sPQ3ptUMltA&list=PLyqSpQzTE6M_f9q2YVF0rx9oSO_UAteS0&index=2 (Course digital resource)",
        "[4] Chanakya University, School of Engineering, Course Outline: Discrete Mathematics (ECS211 and EAI211), Faculty: Abhinab Chakraborty, 2025.",
        "[5] Python Software Foundation, Python 3.11 Standard Library Documentation, https://docs.python.org/3/",
        "[6] Streamlit Inc., Streamlit Documentation, https://docs.streamlit.io/",
        "[7] A. Hagberg, D. Schult, and P. Swart, NetworkX Documentation, https://networkx.org/documentation/stable/",
        "[8] J. D. Hunter et al., Matplotlib Visualization Library Documentation, https://matplotlib.org/",
        "[9] Antigravity (Google Gemini AI Coding Assistant), used transparently for code drafting, test generation, and document assembly as logged verbatim in Section 13.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(3)

    # =========================================================================
    # 13. AI PROMPTS (VERBATIM FROM docs/PROMPT_LOG.md)
    # =========================================================================
    doc.add_page_break()
    doc.add_heading("13. AI Prompts (If AI Tools Were Used)", level=1)
    p_body(
        doc,
        "In accordance with faculty guidelines, AI assistance was used transparently during project development. "
        "Every team member reviewed and can explain all code and mathematical proofs. Below is the complete, "
        "unmodified prompt log copied verbatim from docs/PROMPT_LOG.md.",
    )
    add_table(
        doc,
        ["Prompt #", "Date", "AI Tool", "Model", "Purpose"],
        [
            [
                "Prompt 1",
                "2026-11-22",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "End-to-end architecture, Modules 1–5 Python implementation, pytest suite, real screenshots, report, team study deck, and viva prep documents.",
            ],
            [
                "Prompt 2",
                "2026-11-23",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Convert the Discrete Mathematics Rule-Based FAQ Chatbot into a Vercel web application with live Python serverless APIs and deploy it.",
            ],
            [
                "Prompt 3",
                "2026-11-23",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Run full end-to-end testing of all local and Vercel features, fix any defects found, and provide testing, usage, and viva preparation guidance.",
            ],
            [
                "Prompt 4",
                "2026-11-30",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Beginner-friendly step-by-step explanation (feature-wise and mathematical) of the Chatbot Explain Mode interface.",
            ],
            [
                "Prompt 5",
                "2026-12-01",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Explain how conversation-graph edges are defined and how synonym equivalence classes map words like dues→fee and waiver→scholarship.",
            ],
            [
                "Prompt 6",
                "2026-12-01",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Beginner-friendly step-by-step walkthrough (feature-wise and mathematically) of all five modules in the Discrete Maths Analyzer tab.",
            ],
            [
                "Prompt 7",
                "2026-12-01",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Redesign Vercel web UI with golden header bar, light vanilla background, ruby red buttons, simplified Module 1 layout, and fluid OS-style animations.",
            ],
            [
                "Prompt 8",
                "2026-12-01",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Evaluate how Modules 1, 2, and 3 are applied across the project and provide simple viva-ready explanations for presenting to faculty.",
            ],
            [
                "Prompt 9",
                "2026-12-01",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Explain the mathematical and practical reasons behind choosing 12 rules for the 7-keyword rule base.",
            ],
            [
                "Prompt 10",
                "2026-12-02",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Update web app with the new custom logo, recapture all web screenshots, format cover page and college logo headers per reference images, and rebuild report.",
            ],
            [
                "Prompt 11",
                "2026-12-02",
                "Antigravity",
                "Google Gemini (Antigravity Agent)",
                "Populate Group Number 46 and all four member names/registration numbers on cover page, and remove the unrequired GitHub repository link.",
            ],
        ],
        col_widths=[0.8, 0.9, 1.0, 1.5, 2.3],
        font_size=8.6,
    )

    prompt_log_text = (ROOT / "docs" / "PROMPT_LOG.md").read_text(encoding="utf-8")
    add_code_block(doc, "Verbatim Prompt Log (copied directly from docs/PROMPT_LOG.md)", prompt_log_text, keep_together=False)

    doc.save(OUT_DOCX)
    print(f"Successfully built report: {OUT_DOCX} ({OUT_DOCX.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_report()
