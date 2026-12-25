#!/usr/bin/env python3
"""
Build Nature-style CISH v2.0 DOCX (with embedded Fig. 1 & Fig. 2, booktabs tables,
Box 1 callout frame, superscript citations, clean headers/footers) and LaTeX (.tex)
directly from docs/CISH_v2.0_Nature_Main.md.
"""
import re
import shutil
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from docx.shared import Inches, Pt, RGBColor

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
DOCS = REPO / "docs"
MD_PATH = DOCS / "CISH_v2.0_Nature_Main.md"
DOCX_PATH = DOCS / "CISH_v2.0_Nature_Main.docx"
TEX_PATH = DOCS / "CISH_v2.0_Nature_Main.tex"

SHARED_DIR = Path(r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics")

NAVY = RGBColor(0x14, 0x28, 0x4B)
DARK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x4A, 0x55, 0x68)
ACCENT = RGBColor(0x0B, 0x53, 0x94)


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_booktabs(table):
    """Apply clean Nature-style booktabs horizontal rules (no vertical lines)."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="10" w:space="0" w:color="14284B"/>'
        '<w:bottom w:val="single" w:sz="10" w:space="0" w:color="14284B"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def set_box_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="8" w:space="0" w:color="0B5394"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="0B5394"/>'
        '<w:left w:val="single" w:sz="18" w:space="0" w:color="0B5394"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Liu et al.  |  CISH v2.0 (Nature Article Format)  |  Page ")
    r1.font.name = "Arial"
    r1.font.size = Pt(8)
    r1.font.color.rgb = MUTED

    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r_num = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Arial")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "16")
    rPr.append(rFonts)
    rPr.append(sz)
    r_num.append(rPr)
    fld.append(r_num)
    p._p.append(fld)


# Inline token parser: **bold**, *italic*, ^sup^, `code`
INLINE_RE = re.compile(
    r"(\*\*[^*]+?\*\*|\*[^*]+?\*|\^[^^]+?\^|`[^`]+?`)"
)

CODE_MONO_PATTERNS = re.compile(
    r"(\.py|\.mjs|\.json|\.jsonl|\.tar\.gz|^https?://|^triza\.|^WM-P|^60c496|^byline-|^scripts/|^atlas/|^experiments/|^DESCRIPTION$|^NAMESPACE$|::|_)"
)


def add_formatted_runs(p, text, base_font="Georgia", base_size=10.0, base_color=DARK, force_bold=False, force_italic=False):
    text = text.replace("&nbsp;&nbsp;", "    ")
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            r.font.name = base_font
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            if force_bold:
                r.bold = True
            if force_italic:
                r.italic = True
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            inner = tok[2:-2]
            add_formatted_runs(p, inner, base_font, base_size, base_color, force_bold=True, force_italic=force_italic)
        elif tok.startswith("*") and tok.endswith("*"):
            inner = tok[1:-1]
            r = p.add_run(inner)
            r.font.name = base_font
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.italic = True
            if force_bold:
                r.bold = True
        elif tok.startswith("^") and tok.endswith("^"):
            inner = tok[1:-1]
            r = p.add_run(inner)
            r.font.name = base_font
            r.font.size = Pt(max(base_size - 1.5, 7.0))
            r.font.color.rgb = base_color
            r.font.superscript = True
            if force_bold:
                r.bold = True
        elif tok.startswith("`") and tok.endswith("`"):
            inner = tok[1:-1]
            is_mono = bool(CODE_MONO_PATTERNS.search(inner))
            if "^" in inner and not is_mono:
                add_formatted_runs(p, inner, base_font, base_size, base_color, force_bold=force_bold, force_italic=force_italic)
            else:
                r = p.add_run(inner)
                if is_mono:
                    r.font.name = "Consolas"
                    r.font.size = Pt(max(base_size - 1.0, 8.0))
                    r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
                else:
                    r.font.name = base_font
                    r.font.size = Pt(base_size)
                    r.font.color.rgb = base_color
                if force_bold:
                    r.bold = True
                if force_italic:
                    r.italic = True
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.font.name = base_font
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color
        if force_bold:
            r.bold = True
        if force_italic:
            r.italic = True


def build_docx(md_text: str):
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.27)   # A4 width
    section.page_height = Inches(11.69)  # A4 height
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.82)
    section.right_margin = Inches(0.82)
    add_page_number_footer(section)

    normal = doc.styles["Normal"]
    normal.font.name = "Georgia"
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = DARK

    lines = md_text.splitlines()
    i = 0
    in_references = False
    summary_done = False

    while i < len(lines):
        line = lines[i].rstrip()

        if not line.strip() or line.strip() == "---":
            i += 1
            continue

        # Title (# ...)
        if line.startswith("# ") and not line.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            add_formatted_runs(p, line[2:].strip(), base_font="Arial", base_size=16.5, base_color=NAVY, force_bold=True)
            i += 1
            continue

        # Section Heading (## ...)
        if line.startswith("## "):
            heading_text = line[3:].strip()
            if heading_text == "References":
                in_references = True
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(13)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, heading_text, base_font="Arial", base_size=11.5, base_color=NAVY, force_bold=True)
            i += 1
            continue

        # Subsection Heading (### ...)
        if line.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line[4:].strip(), base_font="Arial", base_size=10.0, base_color=DARK, force_bold=True)
            i += 1
            continue

        # Box 1 blockquote block
        if line.startswith("> "):
            box_lines = []
            while i < len(lines) and (lines[i].startswith(">") or not lines[i].strip()):
                if lines[i].startswith(">"):
                    box_lines.append(lines[i][1:].lstrip())
                elif box_lines and i + 1 < len(lines) and lines[i + 1].startswith(">"):
                    box_lines.append("")
                else:
                    break
                i += 1
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            set_box_borders(tbl)
            # Prevent Box 1 from splitting across pages
            trPr = tbl.rows[0]._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            cell = tbl.cell(0, 0)
            cell.width = Inches(6.6)
            set_cell_shading(cell, "F3F7FB")
            set_cell_margins(cell, top=120, bottom=120, left=160, right=140)
            first_p = True
            for bl in box_lines:
                if not bl.strip():
                    continue
                bp = cell.paragraphs[0] if first_p else cell.add_paragraph()
                first_p = False
                if bl.startswith("### "):
                    bp.paragraph_format.space_before = Pt(0)
                    bp.paragraph_format.space_after = Pt(5)
                    add_formatted_runs(bp, bl[4:].strip(), base_font="Arial", base_size=10.5, base_color=NAVY, force_bold=True)
                else:
                    bp.paragraph_format.space_before = Pt(2)
                    bp.paragraph_format.space_after = Pt(4)
                    bp.paragraph_format.line_spacing = 1.15
                    add_formatted_runs(bp, bl.strip(), base_font="Georgia", base_size=9.2, base_color=DARK)
            sp = doc.add_paragraph()
            sp.paragraph_format.space_before = Pt(0)
            sp.paragraph_format.space_after = Pt(4)
            continue

        # Embedded Figure (![Fig. X](filename.png))
        m_img = re.match(r"^!\[([^\]]+)\]\(([^)]+)\)$", line.strip())
        if m_img:
            img_file = DOCS / m_img.group(2).strip()
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(8)
            p_img.paragraph_format.space_after = Pt(4)
            p_img.paragraph_format.keep_with_next = True
            run = p_img.add_run()
            run.add_picture(str(img_file), width=Inches(6.55))
            i += 1
            # Consume blank lines and attach figure caption directly
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and lines[i].startswith("**Fig."):
                p_cap = doc.add_paragraph()
                p_cap.paragraph_format.space_before = Pt(2)
                p_cap.paragraph_format.space_after = Pt(10)
                p_cap.paragraph_format.line_spacing = 1.12
                add_formatted_runs(p_cap, lines[i].strip(), base_font="Arial", base_size=8.6, base_color=DARK)
                i += 1
            continue

        # Markdown Table
        if line.startswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            # Parse header and data rows (skip separator row)
            rows = []
            aligns = []
            for idx_r, tl in enumerate(tbl_lines):
                cells = [c.strip() for c in tl.strip("|").split("|")]
                if idx_r == 1 and all(re.match(r"^:?-+:?$", c) for c in cells):
                    aligns = ["R" if c.endswith(":") and not c.startswith(":") else "L" for c in cells]
                    continue
                rows.append(cells)

            ncols = len(rows[0])
            table = doc.add_table(rows=len(rows), cols=ncols)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_booktabs(table)

            for r_idx, row_vals in enumerate(rows):
                tr = table.rows[r_idx]
                for c_idx, val in enumerate(row_vals):
                    cell = tr.cells[c_idx]
                    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    set_cell_margins(cell, top=45, bottom=45, left=65, right=65)
                    if r_idx == 0:
                        set_cell_shading(cell, "EDF2F7")
                    elif r_idx % 2 == 0:
                        set_cell_shading(cell, "F9FAFB")
                    cp = cell.paragraphs[0]
                    cp.paragraph_format.space_before = Pt(0)
                    cp.paragraph_format.space_after = Pt(0)
                    cp.paragraph_format.line_spacing = 1.08
                    if c_idx < len(aligns) and aligns[c_idx] == "R":
                        cp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    add_formatted_runs(
                        cp,
                        val,
                        base_font="Arial",
                        base_size=7.9 if ncols >= 7 else 8.2,
                        base_color=NAVY if r_idx == 0 else DARK,
                        force_bold=(r_idx == 0),
                    )

            # Check immediately following table caption (*Table ...*)
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and lines[i].strip().startswith("*Table"):
                p_tc = doc.add_paragraph()
                p_tc.paragraph_format.space_before = Pt(3)
                p_tc.paragraph_format.space_after = Pt(9)
                p_tc.paragraph_format.line_spacing = 1.12
                add_formatted_runs(p_tc, lines[i].strip(), base_font="Arial", base_size=8.4, base_color=MUTED)
                i += 1
            continue

        # Author / affiliation lines (before summary)
        if not summary_done and not line.startswith("**"):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            is_affil = line.startswith("^1^")
            add_formatted_runs(
                p,
                line.strip(),
                base_font="Arial",
                base_size=8.8 if is_affil else 10.5,
                base_color=MUTED if is_affil else DARK,
                force_bold=(not is_affil),
            )
            i += 1
            continue

        # Bold Summary paragraph
        if not summary_done and line.startswith("**") and line.endswith("**"):
            summary_done = True
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(10)
            p.paragraph_format.line_spacing = 1.18
            # Add subtle top/bottom border to Summary block
            pPr = p._p.get_or_add_pPr()
            pBdr = parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                '<w:top w:val="single" w:sz="6" w:space="6" w:color="14284B"/>'
                '<w:bottom w:val="single" w:sz="6" w:space="6" w:color="14284B"/>'
                "</w:pBdr>"
            )
            pPr.append(pBdr)
            inner_sum = line.strip()[2:-2]
            add_formatted_runs(p, inner_sum, base_font="Georgia", base_size=9.7, base_color=DARK, force_bold=True)
            i += 1
            continue

        # Numbered References
        if in_references and re.match(r"^\d+\.\s+", line):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.left_indent = Inches(0.28)
            p.paragraph_format.first_line_indent = Inches(-0.28)
            p.paragraph_format.line_spacing = 1.10
            add_formatted_runs(p, line.strip(), base_font="Georgia", base_size=8.6, base_color=DARK)
            i += 1
            continue

        # Regular paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(5.5)
        p.paragraph_format.line_spacing = 1.18
        add_formatted_runs(p, line.strip(), base_font="Georgia", base_size=9.8, base_color=DARK)
        i += 1

    doc.save(str(DOCX_PATH))
    print(f"Saved DOCX: {DOCX_PATH} ({DOCX_PATH.stat().st_size:,} bytes)")


def tex_escape(s: str) -> str:
    s = s.replace("&nbsp;&nbsp;", r"\quad ")
    s = s.replace("\\", r"\textbackslash{}")
    s = s.replace("&", r"\&")
    s = s.replace("%", r"\%")
    s = s.replace("$", r"\$")
    s = s.replace("#", r"\#")
    s = s.replace("_", r"\_")
    s = s.replace("{", r"\{")
    s = s.replace("}", r"\}")
    s = s.replace("×", r"$\times$")
    s = s.replace("ᵃ", r"\textsuperscript{a}")
    return s


def md_inline_to_tex(text: str) -> str:
    out = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            out.append(tex_escape(text[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            out.append(r"\textbf{" + md_inline_to_tex(tok[2:-2]) + "}")
        elif tok.startswith("*") and tok.endswith("*"):
            out.append(r"\textit{" + tex_escape(tok[1:-1]) + "}")
        elif tok.startswith("^") and tok.endswith("^"):
            out.append(r"\textsuperscript{" + tex_escape(tok[1:-1]) + "}")
        elif tok.startswith("`") and tok.endswith("`"):
            inner = tok[1:-1]
            if CODE_MONO_PATTERNS.search(inner) or "::" in inner or "_" in inner:
                out.append(r"\texttt{" + tex_escape(inner) + "}")
            else:
                out.append(tex_escape(inner))
        pos = m.end()
    if pos < len(text):
        out.append(tex_escape(text[pos:]))
    return "".join(out)


def build_tex(md_text: str):
    lines = md_text.splitlines()
    out = [
        r"\documentclass[10.5pt,a4paper]{article}",
        r"\usepackage[margin=2.1cm]{geometry}",
        r"\usepackage{graphicx}",
        r"\usepackage{booktabs}",
        r"\usepackage{array}",
        r"\usepackage{tcolorbox}",
        r"\usepackage{hyperref}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{microtype}",
        r"\usepackage{titlesec}",
        r"\titleformat{\section}{\large\bfseries\sffamily}{}{0em}{}",
        r"\titleformat{\subsection}{\normalsize\bfseries\sffamily}{}{0em}{}",
        r"\setlength{\parskip}{5pt}",
        r"\setlength{\parindent}{0pt}",
        r"\begin{document}",
        "",
    ]

    i = 0
    in_refs = False
    summary_done = False

    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or line.strip() == "---":
            i += 1
            continue

        if line.startswith("# ") and not line.startswith("## "):
            out.append(r"{\LARGE\bfseries\sffamily " + md_inline_to_tex(line[2:].strip()) + r"}\\[6pt]")
            i += 1
            continue

        if line.startswith("## "):
            h = line[3:].strip()
            if h == "References":
                in_refs = True
                out.append(r"\section*{References}")
                out.append(r"\begin{enumerate}\small\setlength{\itemsep}{2pt}")
            else:
                out.append(r"\section*{" + md_inline_to_tex(h) + "}")
            i += 1
            continue

        if line.startswith("### "):
            out.append(r"\subsection*{" + md_inline_to_tex(line[4:].strip()) + "}")
            i += 1
            continue

        if line.startswith("> "):
            box_lines = []
            while i < len(lines) and (lines[i].startswith(">") or not lines[i].strip()):
                if lines[i].startswith(">"):
                    box_lines.append(lines[i][1:].lstrip())
                elif box_lines and i + 1 < len(lines) and lines[i + 1].startswith(">"):
                    box_lines.append("")
                else:
                    break
                i += 1
            title = "Box 1"
            body_l = []
            for bl in box_lines:
                if bl.startswith("### "):
                    title = md_inline_to_tex(bl[4:].strip())
                elif bl.strip():
                    body_l.append(md_inline_to_tex(bl.strip()))
            out.append(r"\begin{tcolorbox}[colback=blue!3!white,colframe=blue!45!black,title={" + title + "}]")
            out.append("\n\n".join(body_l))
            out.append(r"\end{tcolorbox}")
            continue

        m_img = re.match(r"^!\[([^\]]+)\]\(([^)]+)\)$", line.strip())
        if m_img:
            img_name = m_img.group(2).strip()
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            cap = ""
            if i < len(lines) and lines[i].startswith("**Fig."):
                cap = md_inline_to_tex(lines[i].strip())
                i += 1
            out.append(r"\begin{figure}[htbp]")
            out.append(r"\centering")
            out.append(r"\includegraphics[width=\textwidth]{" + img_name + "}")
            out.append(r"\vspace{4pt}")
            out.append(r"{\small\sffamily " + cap + "}")
            out.append(r"\end{figure}")
            continue

        if line.startswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            rows = []
            for idx_r, tl in enumerate(tbl_lines):
                cells = [c.strip() for c in tl.strip("|").split("|")]
                if idx_r == 1 and all(re.match(r"^:?-+:?$", c) for c in cells):
                    continue
                rows.append(cells)
            ncols = len(rows[0])
            colspec = "l" + "r" * (ncols - 1) if ncols >= 7 else "p{2.5cm}p{2.2cm}p{2.2cm}p{3.4cm}p{4.8cm}"
            out.append(r"\begin{table}[htbp]")
            out.append(r"\centering\footnotesize")
            out.append(r"\begin{tabular}{" + colspec + "}")
            out.append(r"\toprule")
            for r_idx, r_vals in enumerate(rows):
                row_tex = " & ".join(md_inline_to_tex(v) for v in r_vals) + r" \\"
                out.append(row_tex)
                if r_idx == 0:
                    out.append(r"\midrule")
            out.append(r"\bottomrule")
            out.append(r"\end{tabular}")
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and lines[i].strip().startswith("*Table"):
                out.append(r"\vspace{4pt}\\{\footnotesize\textit{" + md_inline_to_tex(lines[i].strip().strip("*")) + "}}")
                i += 1
            out.append(r"\end{table}")
            continue

        if not summary_done and line.startswith("**") and line.endswith("**"):
            summary_done = True
            out.append(r"\vspace{4pt}\hrule\vspace{6pt}")
            out.append(md_inline_to_tex(line.strip()))
            out.append(r"\vspace{6pt}\hrule\vspace{8pt}")
            i += 1
            continue

        if in_refs and re.match(r"^\d+\.\s+", line):
            ref_txt = re.sub(r"^\d+\.\s+", "", line.strip())
            out.append(r"\item " + md_inline_to_tex(ref_txt))
            i += 1
            continue

        out.append(md_inline_to_tex(line.strip()) + "\n")
        i += 1

    if in_refs:
        out.append(r"\end{enumerate}")
    out.append(r"\end{document}")
    TEX_PATH.write_text("\n".join(out), encoding="utf-8")
    print(f"Saved LaTeX: {TEX_PATH} ({TEX_PATH.stat().st_size:,} bytes)")


def main():
    md_text = MD_PATH.read_text(encoding="utf-8")
    build_docx(md_text)
    build_tex(md_text)

    # Mirror files to shared folder (PDF copied after Word COM export)
    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    for fname in [
        "CISH_v2.0_Nature_Main.md",
        "CISH_v2.0_Nature_Main.docx",
        "CISH_v2.0_Nature_Main.tex",
        "fig1_cish_v2_dynamics_precursors.svg",
        "fig1_cish_v2_dynamics_precursors.png",
        "fig2_cish_v2_ecosystems_cran.svg",
        "fig2_cish_v2_ecosystems_cran.png",
    ]:
        shutil.copy2(DOCS / fname, SHARED_DIR / fname)
    shutil.copy2(
        DOCS / "CISH_v2.0_中文通读稿.md",
        SHARED_DIR / "CISH_v2.0_Nature正刊投稿版_中文通读稿_20261225.md",
    )
    print(f"Mirrored deliverables to {SHARED_DIR}")


if __name__ == "__main__":
    main()
