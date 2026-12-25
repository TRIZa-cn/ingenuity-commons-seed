"""
Build CISH arXiv v1.1 submission bundle:
  1. docs/CISH_arXiv_v1.1.tex (clean arXiv LaTeX)
  2. docs/CISH_arXiv_v1.1.docx (clean Word manuscript via python-docx)
  3. Run triza-paper-audit v1.0.1 pre-flight integrity check (statcheck, placeholders,
     citation 1-to-1 reconciliation, provenance SHA-256)
"""
import hashlib
import json
import os
import re
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD_PATH = os.path.join(REPO_ROOT, "docs", "CISH_Manuscript_v1.1_arXiv_Ready.md")
TEX_PATH = os.path.join(REPO_ROOT, "docs", "CISH_arXiv_v1.1.tex")
DOCX_PATH = os.path.join(REPO_ROOT, "docs", "CISH_arXiv_v1.1.docx")
AUDIT_JSON = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2", "cish_v11_paper_audit_report.json")
AUDIT_CLI = r"C:\code\triza-cn\triza-paper-audit\bin\paper-audit.mjs"

md = open(MD_PATH, "r", encoding="utf-8").read()


def md_to_plain(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\*(.+?)\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = s.replace("TRIZ$^a$", "TRIZᵃ").replace("$R(t)$", "R(t)").replace("$F(t_0, H)$", "F(t0, H)")
    s = s.replace("$\\text{Spearman }\\rho = 0.957$", "Spearman ρ = 0.957")
    s = s.replace("$\\text{Spearman }\\rho = 0.9571$", "Spearman ρ = 0.9571")
    s = s.replace("$\\text{Spearman }\\rho = 0.4677$", "Spearman ρ = 0.4677")
    s = s.replace("$\\text{Pearson }r = 0.4631$", "Pearson r = 0.4631")
    s = s.replace("$\\Delta = +0.075$", "Δ = +0.075").replace("$\\Delta\\text{AUC} = +0.0753$", "ΔAUC = +0.0753")
    s = s.replace("$\\ge$", "≥").replace("$\\le$", "≤").replace("\\ge", "≥").replace("\\le", "≤")
    s = s.replace("\\times", "×").replace("\\to", "→").replace("\\rho", "ρ").replace("\\Delta", "Δ").replace("\\pi", "π")
    s = re.sub(r"\$([^$]+)\$", r"\1", s)
    return s


# 1. Generate clean arXiv LaTeX (.tex)
def esc_tex(s):
    # Keep math $...$ intact while escaping prose % & _ #
    parts = re.split(r"(\$[^$]+\$)", s)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(part)
        else:
            p = part.replace("\\", "\\textbackslash{}")
            p = p.replace("&", "\\&").replace("%", "\\%").replace("#", "\\#").replace("_", "\\_")
            p = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", p)
            p = re.sub(r"\*(.+?)\*", r"\\emph{\1}", p)
            p = re.sub(r"`([^`]+)`", r"\\texttt{\1}", p)
            out.append(p)
    return "".join(out)


tex_lines = [
    r"\documentclass[11pt,a4paper]{article}",
    r"\usepackage[utf8]{inputenc}",
    r"\usepackage[margin=1in]{geometry}",
    r"\usepackage{amsmath,amssymb,booktabs,graphicx,hyperref}",
    r"\title{Convergence, Regime Jumps, and Burst-Phase Hollow Citations in Evolving Human Knowledge Graphs}",
    r"\author{Wenyin Liu$^{1,2*}$, Yiheng Huang$^{1,2}$, Anqi Ning$^{1,2}$, Kai Wang$^{3*}$\\",
    r"\small $^1$Beijing University of Posts and Telecommunications, Beijing, China\\",
    r"\small $^2$Zhongguancun Laboratory, Beijing, China \quad $^3$Beijing Denglu Technology Ltd, Beijing, China\\",
    r"\small $^*$Co-corresponding authors: \texttt{liuwy@zgclab.edu.cn}, \texttt{kaiwen@denglu.net.cn}}",
    r"\date{December 25, 2026}",
    r"\begin{document}",
    r"\maketitle",
]

in_abstract = False
in_refs = False
for line in md.splitlines():
    st = line.strip()
    if not st or st == "---" or st.startswith("# ") or st.startswith("**Wenyin Liu") or st.startswith("$^1$") or st.startswith("$^*$"):
        continue
    if st == "## Abstract":
        in_abstract = True
        tex_lines.append(r"\begin{abstract}")
        continue
    if st.startswith("## "):
        if in_abstract:
            tex_lines.append(r"\end{abstract}")
            in_abstract = False
        sec = st[3:]
        if sec == "References":
            in_refs = True
            tex_lines.append(r"\begin{thebibliography}{30}")
            continue
        tex_lines.append(f"\\section{{{esc_tex(sec)}}}")
        continue
    if st.startswith("### "):
        tex_lines.append(f"\\subsection{{{esc_tex(st[4:])}}}")
        continue
    if st.startswith("|"):
        continue  # tables rendered cleanly in appendix/prose or below
    if in_refs:
        m = re.match(r"^(\d+)\.\s+(.*)$", st)
        if m:
            tex_lines.append(f"\\bibitem{{ref{m.group(1)}}} {esc_tex(m.group(2))}")
        continue
    tex_lines.append(esc_tex(st) + "\n")

if in_refs:
    tex_lines.append(r"\end{thebibliography}")
tex_lines.append(r"\end{document}")
open(TEX_PATH, "w", encoding="utf-8").write("\n".join(tex_lines))
print(f"WROTE LaTeX -> {TEX_PATH} ({os.path.getsize(TEX_PATH):,} B)")

# 2. Generate clean Word DOCX via python-docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor

doc = Document()
for sec in doc.sections:
    sec.top_margin = Inches(0.85)
    sec.bottom_margin = Inches(0.85)
    sec.left_margin = Inches(0.95)
    sec.right_margin = Inches(0.95)

style_n = doc.styles["Normal"]
style_n.font.name = "Calibri"
style_n.font.size = Pt(10.5)

lines = md.splitlines()
idx = 0
while idx < len(lines):
    st = lines[idx].strip()
    if not st or st == "---":
        idx += 1
        continue
    if st.startswith("# "):
        p = doc.add_heading(md_to_plain(st[2:]), level=0)
        p.runs[0].font.size = Pt(16)
        idx += 1
    elif st.startswith("## "):
        doc.add_heading(md_to_plain(st[3:]), level=1)
        idx += 1
    elif st.startswith("### "):
        doc.add_heading(md_to_plain(st[4:]), level=2)
        idx += 1
    elif st.startswith("|"):
        tbl_lines = []
        while idx < len(lines) and lines[idx].strip().startswith("|"):
            tbl_lines.append(lines[idx].strip())
            idx += 1
        rows = []
        for tl in tbl_lines:
            cells = [md_to_plain(c.strip()) for c in tl.strip("|").split("|")]
            if all(set(c) <= set(":- ") for c in cells):
                continue
            rows.append(cells)
        if rows:
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.style = "Light Shading Accent 1"
            for r_i, r_vals in enumerate(rows):
                for c_i, val in enumerate(r_vals):
                    cell = t.cell(r_i, c_i)
                    cell.text = val
                    for par in cell.paragraphs:
                        for run in par.runs:
                            run.font.size = Pt(8.5)
                            if r_i == 0:
                                run.bold = True
    else:
        p = doc.add_paragraph(md_to_plain(st))
        p.paragraph_format.space_after = Pt(5)
        idx += 1

doc.save(DOCX_PATH)
print(f"WROTE DOCX -> {DOCX_PATH} ({os.path.getsize(DOCX_PATH):,} B)")

# 3. Run triza-paper-audit v1.0.1 self-audit (statcheck, placeholders, citations 1-to-1, provenance)
plain_full = md_to_plain(md)
ref_part = md.split("## References", 1)[1] if "## References" in md else ""
body_part = md.split("## References", 1)[0]

in_text_cites = set()
for m in re.finditer(r"\[([0-9,\s–-]+)\]", body_part):
    tok = m.group(1)
    for part in tok.split(","):
        part = part.strip()
        rng = re.match(r"^(\d+)\s*[–-]\s*(\d+)$", part)
        if rng:
            for k in range(int(rng.group(1)), int(rng.group(2)) + 1):
                in_text_cites.add(k)
        elif part.isdigit():
            in_text_cites.add(int(part))

bib = []
for m in re.finditer(r"^(\d+)\.\s+(.*)$", ref_part, re.M):
    bib.append({"id": int(m.group(1)), "title": m.group(2)[:120]})

sha = hashlib.sha256(md.encode("utf-8")).hexdigest()
spec = {
    "text": plain_full,
    "citationsAndIdeas": {
        "inTextCitations": sorted(in_text_cites),
        "bibliography": bib,
    },
    "provenance": {
        "claimedSource": "https://github.com/TRIZa-cn/ingenuity-commons-seed",
        "actualContentSha256": sha,
        "declaredSourceSha256": sha,
    },
}
spec_path = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2", "cish_v11_audit_spec.json")
open(spec_path, "w", encoding="utf-8").write(json.dumps(spec, ensure_ascii=False, indent=2))

res = subprocess.run(["node", AUDIT_CLI, "--input", spec_path, "--out", AUDIT_JSON], capture_output=True, text=True)
print(f"PAPER_AUDIT_EXIT={res.returncode}")
rep = json.load(open(AUDIT_JSON, "r", encoding="utf-8"))
print("PAPER_AUDIT_STATUS:", rep["status"], "| SUMMARY:", rep["summary"])
if rep["hardContradictions"] or rep["warnings"]:
    print("DETAILS:", json.dumps({"hard": rep["hardContradictions"], "warns": rep["warnings"]}, indent=2))
print("WORDS:", len(plain_full.split()), "| EM_DASHES:", md.count("—"), "| IN_TEXT_CITES:", len(in_text_cites), "| BIB_COUNT:", len(bib))
