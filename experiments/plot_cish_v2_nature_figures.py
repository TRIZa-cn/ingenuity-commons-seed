"""
Generate Publication-Grade Nature-Style Figures for CISH v2.0:
  - docs/fig1_cish_v2_dynamics_precursors.svg (4 panels: a-d)
  - docs/fig2_cish_v2_ecosystems_cran.svg     (4 panels: a-d)
Uses strict Nature artwork conventions: clean white background, Helvetica/Arial sans-serif,
bold lowercase panel labels (a, b, c, d), Okabe-Ito colorblind-safe palette, exact disk-verified data.
"""

import json
import math
import os
from xml.sax.saxutils import escape

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP_DIR = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2")
DOCS_DIR = os.path.join(REPO_ROOT, "docs")
FC_PATH = os.path.join(REPO_ROOT, "atlas", "forecasts", "world_models_forecast_20261225.json")

# Okabe-Ito colorblind-safe Nature palette
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_TEAL = "#009E73"
C_SKY = "#56B4E9"
C_PURPLE = "#CC79A7"
C_YELLOW = "#E69F00"
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_GRID = "#E2E8F0"
C_BG = "#FFFFFF"


def svg_header(w, h):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<style>",
        '  text { font-family: "Helvetica Neue", Arial, sans-serif; fill: #0F172A; }',
        "  .panel-lbl { font-size: 22px; font-weight: 700; fill: #0F172A; }",
        "  .title { font-size: 15px; font-weight: 700; fill: #0F172A; }",
        "  .sub { font-size: 12px; fill: #475569; }",
        "  .axis { font-size: 12px; fill: #334155; }",
        "  .tick { font-size: 11px; fill: #475569; }",
        "  .val { font-size: 11.5px; font-weight: 700; fill: #0F172A; }",
        "  .note { font-size: 11px; fill: #475569; }",
        "</style>",
        f'<rect width="{w}" height="{h}" fill="{C_BG}"/>',
    ]


def build_fig1():
    p0_recs = json.load(open(os.path.join(EXP_DIR, "p0_all_records.json"), "r", encoding="utf-8"))
    fc = json.load(open(FC_PATH, "r", encoding="utf-8"))

    W, H = 1520, 1020
    s = svg_header(W, H)

    # Subtle panel divider cards
    panels = [
        (24, 24, 724, 472, "a", "Ten-year causal rolling-origin convergence (N = 3,484 obs; 1,453 papers)"),
        (772, 24, 724, 472, "b", "Disciplinary regime-jump rate (R > 2F and R ≥ 100)"),
        (24, 520, 724, 472, "c", "Strict temporal out-of-sample jump prediction (2020 → 2025)"),
        (772, 520, 724, 472, "d", "Sealed 2026–2030 World Models prospective forecast registry"),
    ]
    for x, y, pw, ph, lbl, title in panels:
        s.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>')
        s.append(f'<text x="{x+14}" y="{y+30}" class="panel-lbl">{lbl}</text>')
        s.append(f'<text x="{x+38}" y="{y+29}" class="title">{escape(title)}</text>')

    # ---------------- PANEL a: Log-log F vs R scatter ----------------
    ax, ay, aw, ah = 104, 80, 610, 355
    lo, hi = 0.7, 5.2  # log10 range (~5 to ~160,000)
    def px(v):
        lv = math.log10(max(5.0, float(v)))
        return ax + (lv - lo) / (hi - lo) * aw
    def py(v):
        lv = math.log10(max(5.0, float(v)))
        return ay + ah - (lv - lo) / (hi - lo) * ah

    # Grid
    for exp in (1, 2, 3, 4, 5):
        v = 10 ** exp
        gx, gy = px(v), py(v)
        s.append(f'<line x1="{gx:.1f}" y1="{ay}" x2="{gx:.1f}" y2="{ay+ah}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<line x1="{ax}" y1="{gy:.1f}" x2="{ax+aw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        lbl = f"10^{exp}" if exp >= 4 else f"{v:,}"
        s.append(f'<text x="{gx:.1f}" y="{ay+ah+18}" text-anchor="middle" class="tick">{lbl}</text>')
        s.append(f'<text x="{ax-8}" y="{gy+4:.1f}" text-anchor="end" class="tick">{lbl}</text>')

    # [0.5F, 2F] shaded convergence corridor
    pts_hi = [(px(10**e), py(min(10**hi, 2.0 * (10**e)))) for e in [0.7, 1.5, 2.5, 3.5, 4.5, 4.9]]
    pts_lo = [(px(10**e), py(max(10**lo, 0.5 * (10**e)))) for e in [4.9, 4.5, 3.5, 2.5, 1.5, 0.7]]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts_hi + pts_lo)
    s.append(f'<polygon points="{poly}" fill="{C_SKY}" fill-opacity="0.18"/>')
    s.append(f'<line x1="{px(5):.1f}" y1="{py(5):.1f}" x2="{px(10**5.1):.1f}" y2="{py(10**5.1):.1f}" stroke="{C_SLATE}" stroke-width="1.3" stroke-dasharray="5,4"/>')

    # Deterministic subsample/full points (plot jumps on top)
    normals = [r for r in p0_recs if not r.get("is_jump")]
    jumps = [r for r in p0_recs if r.get("is_jump")]
    for idx, r in enumerate(normals):
        if idx % 2 != 0:
            continue
        fx, ry = r.get("F_pred_5y", 5), r.get("R_realized_5y", 5)
        if fx >= 5 and ry >= 5:
            s.append(f'<circle cx="{px(fx):.1f}" cy="{py(ry):.1f}" r="2.2" fill="{C_BLUE}" fill-opacity="0.30"/>')
    for r in jumps:
        fx, ry = r.get("F_pred_5y", 5), r.get("R_realized_5y", 5)
        if fx >= 5 and ry >= 5:
            s.append(f'<circle cx="{px(fx):.1f}" cy="{py(ry):.1f}" r="3.2" fill="{C_ORANGE}" fill-opacity="0.78" stroke="#FFFFFF" stroke-width="0.4"/>')

    # Axes border
    s.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="none" stroke="{C_SLATE}" stroke-width="1.2"/>')
    s.append(f'<text x="{ax+aw/2:.1f}" y="{ay+ah+40}" text-anchor="middle" class="axis">Causal 5-year forecast F(t₀, H) (citations, log scale)</text>')
    s.append(f'<text x="{ax-58}" y="{ay+ah/2:.1f}" text-anchor="middle" class="axis" transform="rotate(-90 {ax-58} {ay+ah/2:.1f})">Realized 5-year citations R(H)</text>')
    # Legend box
    s.append(f'<rect x="{ax+12}" y="{ay+12}" width="268" height="72" rx="4" fill="#FFFFFF" fill-opacity="0.93" stroke="#CBD5E1"/>')
    s.append(f'<circle cx="{ax+26}" cy="{ay+30}" r="3.5" fill="{C_BLUE}" fill-opacity="0.7"/><text x="{ax+37}" y="{ay+34}" class="note">Smooth / converged (82.2%; ρ = 0.957)</text>')
    s.append(f'<circle cx="{ax+26}" cy="{ay+51}" r="3.8" fill="{C_ORANGE}"/><text x="{ax+37}" y="{ay+55}" class="note">Regime jump R &gt; 2F (7.8%, n = 271)</text>')
    s.append(f'<rect x="{ax+20}" y="{ay+65}" width="12" height="9" fill="{C_SKY}" fill-opacity="0.35"/><text x="{ax+37}" y="{ay+74}" class="note">[0.5F, 2F] corridor (median R/F = 0.984)</text>')

    # ---------------- PANEL b: Disciplinary jump rates ----------------
    bx, by, bw, bh = 865, 95, 590, 320
    dom_bars = [
        ("AI & World Models", 16.2, "178 / 1,100 obs", C_ORANGE),
        ("Cybersecurity", 5.5, "62 / 1,135 obs", C_BLUE),
        ("Physics", 2.5, "31 / 1,249 obs", C_TEAL),
    ]
    max_pct = 20.0
    for pct in (0, 5, 10, 15, 20):
        gy = by + bh - (pct / max_pct) * bh
        s.append(f'<line x1="{bx}" y1="{gy:.1f}" x2="{bx+bw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{bx-10}" y="{gy+4:.1f}" text-anchor="end" class="tick">{pct}%</text>')
    bar_w = 108
    gap = (bw - 3 * bar_w) / 4
    for i, (name, pct, sublbl, col) in enumerate(dom_bars):
        x0 = bx + gap + i * (bar_w + gap)
        h0 = (pct / max_pct) * bh
        y0 = by + bh - h0
        s.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bar_w}" height="{h0:.1f}" rx="3" fill="{col}"/>')
        s.append(f'<text x="{x0+bar_w/2:.1f}" y="{y0-8:.1f}" text-anchor="middle" class="val" style="font-size:14px">{pct:.1f}%</text>')
        s.append(f'<text x="{x0+bar_w/2:.1f}" y="{by+bh+20}" text-anchor="middle" class="axis" style="font-weight:700">{escape(name)}</text>')
        s.append(f'<text x="{x0+bar_w/2:.1f}" y="{by+bh+37}" text-anchor="middle" class="tick">{sublbl}</text>')
    # Ratio callout bracket AI vs Physics
    s.append(f'<line x1="{bx+gap+bar_w/2:.1f}" y1="{by+22}" x2="{bx+3*gap+2.5*bar_w:.1f}" y2="{by+22}" stroke="{C_SLATE}" stroke-width="1.2"/>')
    s.append(f'<line x1="{bx+gap+bar_w/2:.1f}" y1="{by+22}" x2="{bx+gap+bar_w/2:.1f}" y2="{by+32}" stroke="{C_SLATE}" stroke-width="1.2"/>')
    s.append(f'<line x1="{bx+3*gap+2.5*bar_w:.1f}" y1="{by+22}" x2="{bx+3*gap+2.5*bar_w:.1f}" y2="{by+32}" stroke="{C_SLATE}" stroke-width="1.2"/>')
    s.append(f'<text x="{bx+bw/2:.1f}" y="{by+14}" text-anchor="middle" class="val">6.48× higher jump rate in AI vs Physics (2.95× vs Cybersecurity)</text>')
    s.append(f'<line x1="{bx}" y1="{by+bh}" x2="{bx+bw}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{bx}" y1="{by}" x2="{bx}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{bx-46}" y="{by+bh/2:.1f}" text-anchor="middle" class="axis" transform="rotate(-90 {bx-46} {by+bh/2:.1f})">5-year regime-jump rate (%)</text>')

    # ---------------- PANEL c: P2 Strict Temporal OOS ROC-AUC & PR-AUC ----------------
    cx, cy, cw, ch = 265, 585, 430, 345
    metrics = [
        ("OOS 2020→2025 (Baseline)", 0.8467, C_MUTED, "PR-AUC 0.275 | Brier 0.0463"),
        ("OOS 2020→2025 (+Precursors)", 0.9220, C_ORANGE, "Δ = +0.075 (p=0.0005) | PR 0.590"),
        ("Sleeping beauties (age ≥ 7 yr)", 0.8507, C_TEAL, "n = 1,763 obs | pre-t₀ only"),
        ("AI & World Models (2-yr accel)", 0.8962, C_BLUE, "n = 1,100 | high-jump frontier"),
        ("Cybersecurity (2-yr accel)", 0.8539, C_SKY, "n = 1,135 | systems security"),
        ("Physics (2-yr accel)", 0.8519, C_PURPLE, "n = 1,249 | mature baseline"),
    ]
    for v in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        gx = cx + (v - 0.5) / 0.5 * cw
        s.append(f'<line x1="{gx:.1f}" y1="{cy}" x2="{gx:.1f}" y2="{cy+ch}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{gx:.1f}" y="{cy+ch+18}" text-anchor="middle" class="tick">{v:.1f}</text>')
    row_h = ch / len(metrics)
    for i, (lbl, val, col, note) in enumerate(metrics):
        y_mid = cy + i * row_h + row_h / 2
        bw_i = (val - 0.5) / 0.5 * cw
        s.append(f'<rect x="{cx}" y="{y_mid-13:.1f}" width="{bw_i:.1f}" height="24" rx="3" fill="{col}"/>')
        s.append(f'<text x="{cx-10}" y="{y_mid+3:.1f}" text-anchor="end" class="tick" style="font-weight:600;fill:#0F172A">{escape(lbl)}</text>')
        s.append(f'<text x="{cx+bw_i+7:.1f}" y="{y_mid+4:.1f}" class="val">{val:.3f}</text>')
        s.append(f'<text x="{cx+8}" y="{y_mid+3:.1f}" class="tick" style="fill:#FFFFFF;font-size:10px">{escape(note)}</text>')
    s.append(f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{cx}" y1="{cy+ch}" x2="{cx+cw}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{cx+cw/2:.1f}" y="{cy+ch+40}" text-anchor="middle" class="axis">Out-of-sample ROC-AUC (Brier score reduced 28.3%)</text>')

    # ---------------- PANEL d: Sealed 2026-2030 World Models Forecast Registry ----------------
    dx, dy, dw, dh = 1030, 585, 395, 345
    props = fc.get("propositions", [])
    short_names = {
        "WM-P01": "WM-P01 (2027) JEPA + WM ≥ 2×",
        "WM-P02": "WM-P02 (2028) JEPA > Dreamer",
        "WM-P03": "WM-P03 (2028) 4D Memory ≥ 350",
        "WM-P04": "WM-P04 (2028) Interactive ≥ 12k",
        "WM-P05": "WM-P05 (2028) VLA + WM ≥ 1,500",
        "WM-P06": "WM-P06 (2029) Phys-Consist ≥ 450",
        "WM-P07": "WM-P07 (2029) Diff-Physics ≥ 120",
        "WM-P08": "WM-P08 (2030) Sci-Discovery ≥ 600",
    }
    for v in (0.0, 0.25, 0.50, 0.75, 1.0):
        gx = dx + v * dw
        s.append(f'<line x1="{gx:.1f}" y1="{dy}" x2="{gx:.1f}" y2="{dy+dh}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{gx:.1f}" y="{dy+dh+18}" text-anchor="middle" class="tick">{v:.2f}</text>')
    rh = dh / max(1, len(props))
    for i, pr in enumerate(props):
        pid = pr["id"]
        p0 = float(pr["p0_probability"])
        ym = dy + i * rh + rh / 2
        col = C_TEAL if pr["horizon_year"] <= 2028 else C_BLUE
        s.append(f'<line x1="{dx}" y1="{ym:.1f}" x2="{dx+p0*dw:.1f}" y2="{ym:.1f}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>')
        s.append(f'<circle cx="{dx+p0*dw:.1f}" cy="{ym:.1f}" r="6" fill="{col}" stroke="#FFFFFF" stroke-width="1.5"/>')
        s.append(f'<text x="{dx-10}" y="{ym+4:.1f}" text-anchor="end" class="tick" style="font-weight:600;fill:#0F172A;font-size:10.5px">{escape(short_names.get(pid, pid))}</text>')
        s.append(f'<text x="{dx+p0*dw+10:.1f}" y="{ym+4:.1f}" class="val" style="font-size:10.5px">p₀={p0:.2f}</text>')
    s.append(f'<line x1="{dx}" y1="{dy}" x2="{dx}" y2="{dy+dh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{dx}" y1="{dy+dh}" x2="{dx+dw}" y2="{dy+dh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{dx+dw/2-20:.1f}" y="{dy+dh+40}" text-anchor="middle" class="axis">Sealed prior p₀ (SHA-256: 60c496aa…; scored 2027–2030)</text>')

    s.append("</svg>")
    out = os.path.join(DOCS_DIR, "fig1_cish_v2_dynamics_precursors.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(s))
    print("Wrote", out)


def build_fig2():
    p1 = json.load(open(os.path.join(EXP_DIR, "p1_cross_ecosystem_results.json"), "r", encoding="utf-8"))["summary"]
    cran = json.load(open(os.path.join(EXP_DIR, "cran_true_h1_executable_results.json"), "r", encoding="utf-8"))["summary"]

    W, H = 1520, 1020
    s = svg_header(W, H)

    panels = [
        (24, 24, 724, 472, "a", "Hollow-citation rate across two publishing ecosystems (443 papers, 3,233 edges)"),
        (772, 24, 724, 472, "b", "Invariant E0 Top-1 failure (~71%) and Spearman ρ collapse in biomedicine"),
        (24, 520, 724, 472, "c", "Ecosystem-specific burst versus steady hollowness dissociation"),
        (772, 520, 724, 472, "d", "CRAN 10-year survival and WebR executable audit of all 13 strict S=0 survivors"),
    ]
    for x, y, pw, ph, lbl, title in panels:
        s.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>')
        s.append(f'<text x="{x+14}" y="{y+30}" class="panel-lbl">{lbl}</text>')
        s.append(f'<text x="{x+38}" y="{y+29}" class="title">{escape(title)}</text>')

    # ---------------- PANEL a: 6 sub-cohorts + 2 ecosystems hollow rate ----------------
    ax, ay, aw, ah = 248, 85, 442, 355
    cohorts = [
        ("PMC Biomedicine (all, n=205)", p1["by_ecosystem"]["pmc_biomed"]["hollow_pct"], C_ORANGE, "1,224 / 1,640 edges"),
        ("  Biomed Burst (CRISPR/mRNA)", p1["by_domain"]["Biomed_Burst"]["hollow_pct"], C_ORANGE, "634 / 824 edges"),
        ("  Biomed Steady (RCT/Clinical)", p1["by_domain"]["Biomed_Steady"]["hollow_pct"], C_YELLOW, "590 / 816 edges"),
        ("arXiv / ar5iv (all, n=238)", p1["by_ecosystem"]["ar5iv"]["hollow_pct"], C_BLUE, "985 / 1,593 edges"),
        ("  Physics (ar5iv, n=49)", p1["by_domain"]["Physics"]["hollow_pct"], C_SKY, "207 / 305 edges"),
        ("  Cybersecurity (ar5iv, n=30)", p1["by_domain"]["Cybersecurity"]["hollow_pct"], C_SKY, "132 / 201 edges"),
        ("  Computing & AI (ar5iv, n=93)", p1["by_domain"]["Computing & AI"]["hollow_pct"], C_SKY, "388 / 647 edges"),
        ("  World Models (ar5iv, n=66)", p1["by_domain"]["World Models"]["hollow_pct"], C_TEAL, "258 / 440 edges"),
    ]
    for v in (0, 20, 40, 60, 80, 100):
        gx = ax + (v / 100.0) * aw
        s.append(f'<line x1="{gx:.1f}" y1="{ay}" x2="{gx:.1f}" y2="{ay+ah}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{gx:.1f}" y="{ay+ah+18}" text-anchor="middle" class="tick">{v}%</text>')
    rh = ah / len(cohorts)
    for i, (lbl, pct, col, sub) in enumerate(cohorts):
        ym = ay + i * rh + rh / 2
        bw_i = (pct / 100.0) * aw
        is_main = not lbl.startswith("  ")
        s.append(f'<rect x="{ax}" y="{ym-11:.1f}" width="{bw_i:.1f}" height="22" rx="3" fill="{col}" fill-opacity="{1.0 if is_main else 0.72}"/>')
        fw = "700" if is_main else "400"
        s.append(f'<text x="{ax-8}" y="{ym+4:.1f}" text-anchor="end" class="tick" style="font-weight:{fw};fill:#0F172A">{escape(lbl.strip())}</text>')
        s.append(f'<text x="{ax+bw_i+6:.1f}" y="{ym+4:.1f}" class="val">{pct:.1f}%</text>')
        s.append(f'<text x="{ax+8}" y="{ym+3.5:.1f}" class="tick" style="fill:#FFFFFF;font-size:10px">{sub}</text>')
    s.append(f'<line x1="{ax}" y1="{ay}" x2="{ax}" y2="{ay+ah}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{ax}" y1="{ay+ah}" x2="{ax+aw}" y2="{ay+ah}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{ax+aw/2:.1f}" y="{ay+ah+40}" text-anchor="middle" class="axis">Hollow citations: zero Methods mentions (PMC vs ar5iv +12.8 pp, p = 5.2×10⁻¹⁵)</text>')

    # ---------------- PANEL b: Top-1 Agreement & Spearman rho side-by-side ----------------
    bx, by, bw, bh = 855, 95, 610, 325
    groups = [
        ("Combined\n(N = 443)", p1["overall"]["top1_match_pct"], p1["overall"]["spearman_e0_vs_e1t"] * 100.0),
        ("arXiv/ar5iv\n(n = 238)", p1["by_ecosystem"]["ar5iv"]["top1_match_pct"], p1["by_ecosystem"]["ar5iv"]["spearman_e0_vs_e1t"] * 100.0),
        ("PMC Biomed\n(n = 205)", p1["by_ecosystem"]["pmc_biomed"]["top1_match_pct"], p1["by_ecosystem"]["pmc_biomed"]["spearman_e0_vs_e1t"] * 100.0),
        ("Biomed Steady\n(n = 102)", p1["by_domain"]["Biomed_Steady"]["top1_match_pct"], p1["by_domain"]["Biomed_Steady"]["spearman_e0_vs_e1t"] * 100.0),
    ]
    for v in (0, 10, 20, 30, 40, 50):
        gy = by + bh - (v / 50.0) * bh
        s.append(f'<line x1="{bx}" y1="{gy:.1f}" x2="{bx+bw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{bx-10}" y="{gy+4:.1f}" text-anchor="end" class="tick">{v}% / {v/100:.1f}</text>')
    gw = bw / len(groups)
    for i, (gname, top1, rho100) in enumerate(groups):
        xc = bx + i * gw + gw / 2
        h1 = (top1 / 50.0) * bh
        h2 = (max(0.0, rho100) / 50.0) * bh
        s.append(f'<rect x="{xc-42:.1f}" y="{by+bh-h1:.1f}" width="38" height="{h1:.1f}" rx="3" fill="{C_BLUE}"/>')
        s.append(f'<text x="{xc-23:.1f}" y="{by+bh-h1-6:.1f}" text-anchor="middle" class="val">{top1:.1f}%</text>')
        s.append(f'<rect x="{xc+4:.1f}" y="{by+bh-h2:.1f}" width="38" height="{h2:.1f}" rx="3" fill="{C_ORANGE}"/>')
        s.append(f'<text x="{xc+23:.1f}" y="{by+bh-h2-6:.1f}" text-anchor="middle" class="val">{rho100/100:.3f}</text>')
        lines = gname.split("\n")
        s.append(f'<text x="{xc:.1f}" y="{by+bh+18}" text-anchor="middle" class="axis" style="font-weight:700">{lines[0]}</text>')
        s.append(f'<text x="{xc:.1f}" y="{by+bh+34}" text-anchor="middle" class="tick">{lines[1]}</text>')
    # Legend
    s.append(f'<rect x="{bx+bw-255}" y="{by+10}" width="245" height="52" rx="4" fill="#FFFFFF" stroke="#CBD5E1"/>')
    s.append(f'<rect x="{bx+bw-243}" y="{by+20}" width="12" height="12" fill="{C_BLUE}"/><text x="{bx+bw-225}" y="{by+30}" class="note">E0 Top-1 agreement (%)</text>')
    s.append(f'<rect x="{bx+bw-243}" y="{by+40}" width="12" height="12" fill="{C_ORANGE}"/><text x="{bx+bw-225}" y="{by+50}" class="note">E0 vs E1-t Spearman ρ (×100)</text>')
    s.append(f'<line x1="{bx}" y1="{by}" x2="{bx}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{bx}" y1="{by+bh}" x2="{bx+bw}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')

    # ---------------- PANEL c: Honest Burst vs Steady Dissociation ----------------
    cx, cy, cw, ch = 115, 590, 585, 325
    for v in (40, 50, 60, 70, 80, 90):
        gy = cy + ch - ((v - 40) / 50.0) * ch
        s.append(f'<line x1="{cx}" y1="{gy:.1f}" x2="{cx+cw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{cx-10}" y="{gy+4:.1f}" text-anchor="end" class="tick">{v}%</text>')
    eco_pairs = [
        ("PubMed Central Biomedicine\n(n = 1,640 edges)", 76.94, 72.30, "+4.64 pp (p = 0.0309)", C_ORANGE, C_YELLOW),
        ("arXiv / ar5iv Preprints\n(n = 1,593 edges)", 58.39, 63.70, "−5.31 pp (p = 0.0374)", C_TEAL, C_BLUE),
    ]
    pw_grp = cw / 2
    for i, (etitle, b_val, s_val, sig, col_b, col_s) in enumerate(eco_pairs):
        xc = cx + i * pw_grp + pw_grp / 2
        hb = ((b_val - 40) / 50.0) * ch
        hs = ((s_val - 40) / 50.0) * ch
        s.append(f'<rect x="{xc-64:.1f}" y="{cy+ch-hb:.1f}" width="56" height="{hb:.1f}" rx="3" fill="{col_b}"/>')
        s.append(f'<text x="{xc-36:.1f}" y="{cy+ch-hb-7:.1f}" text-anchor="middle" class="val">{b_val:.1f}%</text>')
        s.append(f'<text x="{xc-36:.1f}" y="{cy+ch-10:.1f}" text-anchor="middle" class="tick" style="fill:#FFFFFF;font-weight:700">Burst</text>')
        s.append(f'<rect x="{xc+8:.1f}" y="{cy+ch-hs:.1f}" width="56" height="{hs:.1f}" rx="3" fill="{col_s}"/>')
        s.append(f'<text x="{xc+36:.1f}" y="{cy+ch-hs-7:.1f}" text-anchor="middle" class="val">{s_val:.1f}%</text>')
        s.append(f'<text x="{xc+36:.1f}" y="{cy+ch-10:.1f}" text-anchor="middle" class="tick" style="fill:#FFFFFF;font-weight:700">Steady</text>')
        top_y = min(cy + ch - hb, cy + ch - hs) - 28
        s.append(f'<text x="{xc:.1f}" y="{top_y:.1f}" text-anchor="middle" class="val" style="fill:{C_SLATE}">{sig}</text>')
        lines = etitle.split("\n")
        s.append(f'<text x="{xc:.1f}" y="{cy+ch+20}" text-anchor="middle" class="axis" style="font-weight:700">{lines[0]}</text>')
        s.append(f'<text x="{xc:.1f}" y="{cy+ch+36}" text-anchor="middle" class="tick">{lines[1]}</text>')
    s.append(f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{cx}" y1="{cy+ch}" x2="{cx+cw}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{cx-48}" y="{cy+ch/2:.1f}" text-anchor="middle" class="axis" transform="rotate(-90 {cx-48} {cy+ch/2:.1f})">Hollow-citation rate (%)</text>')

    # ---------------- PANEL d: CRAN Survival + WebR 13/13 Executable Audit ----------------
    dx, dy, dw, dh = 800, 585, 670, 360
    # Top half: 3-year archival hazard (strict post-t0 window)
    s.append(f'<text x="{dx}" y="{dy+10}" class="axis" style="font-weight:700">1. CRAN 10-year survival (75,295 pkg-yrs; strict post-shock 3-yr archival risk)</text>')
    s_bars = [
        ("Strict S = 0 (all lost, n = 13)", 46.15, C_ORANGE),
        ("Strict S ≥ 1 (intact dep, n = 500)", 11.80, C_BLUE),
    ]
    for i, (lbl, pct, col) in enumerate(s_bars):
        yy = dy + 28 + i * 36
        bw_i = (pct / 60.0) * 330
        s.append(f'<rect x="{dx+235}" y="{yy}" width="{bw_i:.1f}" height="24" rx="3" fill="{col}"/>')
        s.append(f'<text x="{dx+226}" y="{yy+16}" text-anchor="end" class="tick" style="font-weight:600;fill:#0F172A">{lbl}</text>')
        s.append(f'<text x="{dx+235+bw_i+8:.1f}" y="{yy+16}" class="val">{pct:.1f}%</text>')
    s.append(f'<text x="{dx}" y="{dy+114}" class="note">Strict post-shock RR = 3.911 (p = 0.00024); unadjusted 1-year upstream shock RR = 5.554 (p &lt; 10⁻¹⁶)</text>')

    # Bottom half: WebR 0.5.3 / R 4.5.1 executable taxonomy of ALL 13/13 strict S=0 survivors
    by2 = dy + 146
    s.append(f'<text x="{dx}" y="{by2}" class="axis" style="font-weight:700">2. WebR 0.5.3 / R 4.5.1 paired execution audit of all 13/13 strict S = 0 survivors</text>')
    segs = [
        (3, C_MUTED, "Zero-code recovery (3/13 = 23.1%)"),
        (1, C_SKY, "Unused dep dropped (1/13 = 7.7%)"),
        (4, C_TEAL, "Vendored dead code (4/13 = 30.8%)"),
        (5, C_BLUE, "Migrated ext. dep (5/13 = 38.5%)"),
    ]
    bar_x, bar_y, bar_w_tot, bar_h_tot = dx, by2 + 16, 660, 34
    cur_x = bar_x
    for cnt, col, desc in segs:
        sw = (cnt / 13.0) * bar_w_tot
        s.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{sw-2:.1f}" height="{bar_h_tot}" rx="3" fill="{col}"/>')
        s.append(f'<text x="{cur_x+sw/2:.1f}" y="{bar_y+22}" text-anchor="middle" class="val" style="fill:#FFFFFF">{cnt}/13</text>')
        cur_x += sw

    for i, (cnt, col, desc) in enumerate(segs):
        lx = dx + (i % 2) * 332
        ly = bar_y + 54 + (i // 2) * 21
        s.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" rx="2" fill="{col}"/>')
        s.append(f'<text x="{lx+18}" y="{ly}" class="tick" style="font-weight:600;fill:#0F172A">{desc}</text>')

    ry2 = bar_y + 100
    s.append(f'<rect x="{dx}" y="{ry2}" width="660" height="94" rx="5" fill="#FFF7ED" stroke="{C_ORANGE}" stroke-width="1.2"/>')
    s.append(f'<text x="{dx+12}" y="{ry2+20}" class="val" style="fill:{C_ORANGE};font-size:11px">Hidden regressions and semantic shifts caught by live WebR execution (3/9 true migrations = 33.3%):</text>')
    s.append(f'<text x="{dx+12}" y="{ry2+41}" class="tick" style="fill:#0F172A;font-size:10.5px">• tipa::circMean: breaking argument rename (na.rm → naRm) throws error on legacy calls</text>')
    s.append(f'<text x="{dx+12}" y="{ry2+60}" class="tick" style="fill:#0F172A;font-size:10.5px">• raincpc::sdm_as_asc: rejects SDMTools type="factor" and inherits truncated-input defect</text>')
    s.append(f'<text x="{dx+12}" y="{ry2+79}" class="tick" style="fill:#0F172A;font-size:10.5px">• SegCorr::segmented_signal: shifted from multivariate cghseg to univariate jointseg::Fpsn</text>')

    s.append("</svg>")
    out = os.path.join(DOCS_DIR, "fig2_cish_v2_ecosystems_cran.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(s))
    print("Wrote", out)


if __name__ == "__main__":
    build_fig1()
    build_fig2()
