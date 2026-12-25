#!/usr/bin/env python3
"""Build CISH v2.1 DOCX (embedded Fig. 1 & Fig. 2, booktabs tables, superscript refs) and LaTeX."""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_cish_v2_nature_bundle as b

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
DOCS = REPO / "docs"
SHARED_DIR = Path(r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics")

b.MD_PATH = DOCS / "CISH_v2.1_Manuscript.md"
b.DOCX_PATH = DOCS / "CISH_v2.1_Manuscript.docx"
b.TEX_PATH = DOCS / "CISH_v2.1_Manuscript.tex"

# Override footer label to honest CISH v2.1 Manuscript
orig_footer = b.add_page_number_footer
def v21_footer(section):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Liu et al.  |  CISH v2.1 Manuscript  |  Page ")
    r1.font.name = "Arial"
    r1.font.size = Pt(8)
    r1.font.color.rgb = b.MUTED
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

b.add_page_number_footer = v21_footer


def main():
    md_text = b.MD_PATH.read_text(encoding="utf-8")
    b.build_docx(md_text)
    b.build_tex(md_text)

    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    for fname in [
        "CISH_v2.1_Manuscript.md",
        "CISH_v2.1_Manuscript.docx",
        "CISH_v2.1_Manuscript.tex",
        "fig1_cish_v21_ecosystems_cran.svg",
        "fig1_cish_v21_ecosystems_cran.png",
        "fig2_cish_v21_dynamics_baselines.svg",
        "fig2_cish_v21_dynamics_baselines.png",
    ]:
        shutil.copy2(DOCS / fname, SHARED_DIR / fname)
    shutil.copy2(
        DOCS / "CISH_v2.1_中文通读稿.md",
        SHARED_DIR / "CISH_v2.1_中文通读稿_20261225.md",
    )
    print(f"Mirrored CISH v2.1 deliverables to {SHARED_DIR}")


if __name__ == "__main__":
    main()
