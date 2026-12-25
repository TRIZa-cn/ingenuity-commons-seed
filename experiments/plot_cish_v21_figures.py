#!/usr/bin/env python3
"""
Generate CISH v2.1 publication-grade 4-panel SVG + 220-DPI PNG figures:
  - Fig. 1 (docs/fig1_cish_v21_ecosystems_cran.{svg,png}):
      Lead cross-ecosystem full-text audit (443 papers / 3,233 full-text-matched citations)
      with paper-level cluster CIs + CRAN 10-yr survival & 10-WebR + 3-static mechanistic case study.
  - Fig. 2 (docs/fig2_cish_v21_dynamics_baselines.{svg,png}):
      5-year rolling forecasts over 2016-2025 (4 exact mutually exclusive categories),
      3-way causal baseline comparison (Damped, Naive 5*c_t0, WSB Science 2013),
      strict OOS 2020->2025 breakout prediction (10,000 replicates, P <= 0.0001),
      and sealed 2027-2030 prospective registry (capture date & indexing lag noted).
"""
import json
import math
import os
from html import escape
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP_DIR = os.path.join(ROOT, "experiments", "cish_p0_p1_p2")
DOCS_DIR = os.path.join(ROOT, "docs")

C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_TEAL = "#009E73"
C_SKY = "#56B4E9"
C_YELLOW = "#E69F00"
C_PURPLE = "#CC79A7"
C_SLATE = "#1E293B"
C_MUTED = "#64748B"
C_GRID = "#E2E8F0"


def svg_header(w, h):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<style>",
        "text { font-family: Helvetica, Arial, 'Liberation Sans', sans-serif; fill: #0F172A; }",
        ".panel-lbl { font-size: 20px; font-weight: 700; fill: #0F172A; }",
        ".title { font-size: 13.5px; font-weight: 700; fill: #0F172A; }",
        ".axis { font-size: 11.5px; fill: #334155; }",
        ".tick { font-size: 10.5px; fill: #475569; }",
        ".val { font-size: 11px; font-weight: 700; fill: #0F172A; }",
        ".note { font-size: 10px; fill: #475569; }",
        "</style>",
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#FFFFFF"/>',
    ]


def build_fig1_ecosystems_cran():
    p1 = json.load(open(os.path.join(EXP_DIR, "p1_cross_ecosystem_results.json"), "r", encoding="utf-8"))["summary"]
    rig = json.load(open(os.path.join(EXP_DIR, "cish_v21_rigor_audit.json"), "r", encoding="utf-8"))
    cl = rig["p1_cluster_and_closure"]["cluster_tests"]

    W, H = 1520, 1020
    s = svg_header(W, H)

    panels = [
        (24, 24, 724, 472, "a", "Background-only citations in 443 papers (3,233 full-text-matched links)"),
        (772, 24, 724, 472, "b", "Invariant Top-1 mismatch (~71%) and rank-correlation drop in biomedicine"),
        (24, 520, 724, 472, "c", "Paper-clustered burst vs steady check (null within ecosystems)"),
        (772, 520, 724, 472, "d", "CRAN 10-year survival and 13-package mechanistic case study (10 WebR + 3 static)"),
    ]
    for x, y, pw, ph, lbl, title in panels:
        s.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>')
        s.append(f'<text x="{x+14}" y="{y+30}" class="panel-lbl">{lbl}</text>')
        s.append(f'<text x="{x+38}" y="{y+29}" class="title">{escape(title)}</text>')

    # ---------------- PANEL a: 6 sub-cohorts + 2 ecosystems ----------------
    ax, ay, aw, ah = 248, 82, 442, 355
    cohorts = [
        ("PMC Biomedicine (all, n=205)", p1["by_ecosystem"]["pmc_biomed"]["hollow_pct"], C_ORANGE, "1,224 / 1,640 links"),
        ("  Biomed Burst (CRISPR/mRNA)", p1["by_domain"]["Biomed_Burst"]["hollow_pct"], C_ORANGE, "634 / 824 links"),
        ("  Biomed Steady (RCT/Clinical)", p1["by_domain"]["Biomed_Steady"]["hollow_pct"], C_YELLOW, "590 / 816 links"),
        ("arXiv / ar5iv (all, n=238)", p1["by_ecosystem"]["ar5iv"]["hollow_pct"], C_BLUE, "985 / 1,593 links"),
        ("  Physics (ar5iv, n=49)", p1["by_domain"]["Physics"]["hollow_pct"], C_SKY, "207 / 305 links"),
        ("  Cybersecurity (ar5iv, n=30)", p1["by_domain"]["Cybersecurity"]["hollow_pct"], C_SKY, "132 / 201 links"),
        ("  Computing & AI (ar5iv, n=93)", p1["by_domain"]["Computing & AI"]["hollow_pct"], C_SKY, "388 / 647 links"),
        ("  World Models (ar5iv, n=66)", p1["by_domain"]["World Models"]["hollow_pct"], C_TEAL, "258 / 440 links"),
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
    s.append(f'<text x="{ax+aw/2-36:.1f}" y="{ay+ah+39}" text-anchor="middle" class="axis" style="font-size:10.5px">PMC vs arXiv +12.8 pp (paper-clustered 95% CI [+7.9, +17.7], P = 2.96×10⁻⁷; 31 bib-only)</text>')

    # ---------------- PANEL b: Top-1 Agreement (with Wilson 95% CI) & Spearman rho ----------------
    bx, by, bw, bh = 855, 95, 610, 325
    t1 = rig["p1_cluster_and_closure"]["top1_wilson_95ci"]
    sp = rig["p1_cluster_and_closure"]["spearman_cluster_ci"]
    groups = [
        ("Combined\n(N = 443)", t1["overall"]["pct"], t1["overall"]["ci95"], sp["overall"]["spearman_rho"] * 100.0),
        ("arXiv/ar5iv\n(n = 238)", t1["ar5iv"]["pct"], t1["ar5iv"]["ci95"], sp["ar5iv"]["spearman_rho"] * 100.0),
        ("PMC Biomed\n(n = 205)", t1["pmc_biomed"]["pct"], t1["pmc_biomed"]["ci95"], sp["pmc_biomed"]["spearman_rho"] * 100.0),
        ("Biomed Steady\n(n = 102)", t1["biomed_steady"]["pct"], t1["biomed_steady"]["ci95"], sp["biomed_steady"]["spearman_rho"] * 100.0),
    ]
    for v in (0, 10, 20, 30, 40, 50):
        gy = by + bh - (v / 50.0) * bh
        s.append(f'<line x1="{bx}" y1="{gy:.1f}" x2="{bx+bw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{bx-10}" y="{gy+4:.1f}" text-anchor="end" class="tick">{v}% / {v/100:.1f}</text>')
    gw = bw / len(groups)
    for i, (gname, top1, ci, rho100) in enumerate(groups):
        xc = bx + i * gw + gw / 2
        h1 = (top1 / 50.0) * bh
        h2 = (max(0.0, rho100) / 50.0) * bh
        s.append(f'<rect x="{xc-42:.1f}" y="{by+bh-h1:.1f}" width="38" height="{h1:.1f}" rx="3" fill="{C_BLUE}"/>')
        # Wilson 95% CI error bar on Top-1
        ylo = by + bh - (ci[0] / 50.0) * bh
        yhi = by + bh - (ci[1] / 50.0) * bh
        s.append(f'<line x1="{xc-23:.1f}" y1="{ylo:.1f}" x2="{xc-23:.1f}" y2="{yhi:.1f}" stroke="{C_SLATE}" stroke-width="1.4"/>')
        s.append(f'<line x1="{xc-28:.1f}" y1="{ylo:.1f}" x2="{xc-18:.1f}" y2="{ylo:.1f}" stroke="{C_SLATE}" stroke-width="1.4"/>')
        s.append(f'<line x1="{xc-28:.1f}" y1="{yhi:.1f}" x2="{xc-18:.1f}" y2="{yhi:.1f}" stroke="{C_SLATE}" stroke-width="1.4"/>')
        s.append(f'<text x="{xc-23:.1f}" y="{yhi-6:.1f}" text-anchor="middle" class="val">{top1:.1f}%</text>')

        s.append(f'<rect x="{xc+4:.1f}" y="{by+bh-h2:.1f}" width="38" height="{h2:.1f}" rx="3" fill="{C_ORANGE}"/>')
        s.append(f'<text x="{xc+23:.1f}" y="{by+bh-h2-6:.1f}" text-anchor="middle" class="val">{rho100/100:.3f}</text>')
        lines = gname.split("\n")
        s.append(f'<text x="{xc:.1f}" y="{by+bh+18}" text-anchor="middle" class="axis" style="font-weight:700">{lines[0]}</text>')
        s.append(f'<text x="{xc:.1f}" y="{by+bh+34}" text-anchor="middle" class="tick">{lines[1]}</text>')
    s.append(f'<rect x="{bx+bw-292}" y="{by+10}" width="282" height="52" rx="4" fill="#FFFFFF" stroke="#CBD5E1"/>')
    s.append(f'<rect x="{bx+bw-280}" y="{by+20}" width="12" height="12" fill="{C_BLUE}"/><text x="{bx+bw-262}" y="{by+30}" class="note">E0 Top-1 agreement % (Wilson 95% CI)</text>')
    s.append(f'<rect x="{bx+bw-280}" y="{by+40}" width="12" height="12" fill="{C_ORANGE}"/><text x="{bx+bw-262}" y="{by+50}" class="note">E0 vs E1-t Spearman ρ (×100)</text>')
    s.append(f'<line x1="{bx}" y1="{by}" x2="{bx}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{bx}" y1="{by+bh}" x2="{bx+bw}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')

    # ---------------- PANEL c: Paper-level clustered burst vs steady (honest null!) ----------------
    cx, cy, cw, ch = 110, 588, 595, 315
    for v in (40, 50, 60, 70, 80, 90):
        gy = cy + ch - ((v - 40) / 50.0) * ch
        s.append(f'<line x1="{cx}" y1="{gy:.1f}" x2="{cx+cw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{cx-10}" y="{gy+4:.1f}" text-anchor="end" class="tick">{v}%</text>')

    pairs = [
        ("PubMed Central Biomedicine\n(n = 205 papers; 1,640 links)", 76.94, 72.30,
         f"+4.64 pp (cluster P = {cl['pmc_burst_vs_steady']['p_cluster_normal']:.2f}, n.s.)",
         "95% CI [-2.0, +11.4] pp", C_ORANGE, C_YELLOW),
        ("arXiv / ar5iv Preprints\n(n = 238 papers; 1,593 links)", 58.39, 63.70,
         f"−5.31 pp (cluster P = {cl['ar5iv_burst_vs_steady']['p_cluster_normal']:.2f}, n.s.)",
         "95% CI [-12.8, +1.9] pp", C_TEAL, C_BLUE),
    ]
    pw_grp = cw / 2
    for i, (gname, v_burst, v_steady, stat_txt, ci_txt, col_b, col_s) in enumerate(pairs):
        xc = cx + i * pw_grp + pw_grp / 2
        hb = ((v_burst - 40) / 50.0) * ch
        hs = ((v_steady - 40) / 50.0) * ch
        s.append(f'<rect x="{xc-62:.1f}" y="{cy+ch-hb:.1f}" width="52" height="{hb:.1f}" rx="3" fill="{col_b}"/>')
        s.append(f'<text x="{xc-36:.1f}" y="{cy+ch-hb-7:.1f}" text-anchor="middle" class="val">{v_burst:.1f}%</text>')
        s.append(f'<text x="{xc-36:.1f}" y="{cy+ch-12:.1f}" text-anchor="middle" class="tick" style="fill:#FFFFFF;font-weight:700">Burst</text>')

        s.append(f'<rect x="{xc+10:.1f}" y="{cy+ch-hs:.1f}" width="52" height="{hs:.1f}" rx="3" fill="{col_s}"/>')
        s.append(f'<text x="{xc+36:.1f}" y="{cy+ch-hs-7:.1f}" text-anchor="middle" class="val">{v_steady:.1f}%</text>')
        s.append(f'<text x="{xc+36:.1f}" y="{cy+ch-12:.1f}" text-anchor="middle" class="tick" style="fill:#FFFFFF;font-weight:700">Steady</text>')

        top_y = min(cy + ch - hb, cy + ch - hs) - 24
        s.append(f'<line x1="{xc-36:.1f}" y1="{top_y:.1f}" x2="{xc+36:.1f}" y2="{top_y:.1f}" stroke="{C_SLATE}" stroke-width="1.2"/>')
        s.append(f'<text x="{xc:.1f}" y="{top_y-22:.1f}" text-anchor="middle" class="val" style="font-size:10px">{escape(stat_txt)}</text>')
        s.append(f'<text x="{xc:.1f}" y="{top_y-7:.1f}" text-anchor="middle" class="note" style="font-size:9.6px">{escape(ci_txt)}</text>')

        lines = gname.split("\n")
        s.append(f'<text x="{xc:.1f}" y="{cy+ch+20}" text-anchor="middle" class="axis" style="font-weight:700">{lines[0]}</text>')
        s.append(f'<text x="{xc:.1f}" y="{cy+ch+36}" text-anchor="middle" class="tick">{lines[1]}</text>')

    s.append(f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{cx}" y1="{cy+ch}" x2="{cx+cw}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{cx-50}" y="{cy+ch/2:.1f}" text-anchor="middle" class="axis" transform="rotate(-90 {cx-50} {cy+ch/2:.1f})">Background-only rate (%)</text>')

    # ---------------- PANEL d: CRAN survival + 10 WebR + 3 static case study ----------------
    dx, dy = 805, 580
    s.append(f'<text x="{dx}" y="{dy+14}" class="val" style="font-size:12px">1. CRAN 10-year survival (75,295 pkg-yrs; post-shock 3-yr archival)</text>')
    s1_bars = [
        ("Strict S = 0 (all lost, n = 13)", 46.15, C_ORANGE),
        ("Strict S ≥ 1 (intact dep, n = 500)", 11.80, C_BLUE),
    ]
    for i, (lbl, pct, col) in enumerate(s1_bars):
        yy = dy + 28 + i * 32
        bw_i = (pct / 60.0) * 410
        s.append(f'<text x="{dx+215}" y="{yy+14}" text-anchor="end" class="tick" style="font-weight:700;fill:#0F172A">{lbl}</text>')
        s.append(f'<rect x="{dx+225}" y="{yy}" width="{bw_i:.1f}" height="20" rx="3" fill="{col}"/>')
        s.append(f'<text x="{dx+232+bw_i:.1f}" y="{yy+14}" class="val">{pct:.1f}%</text>')
    s.append(f'<text x="{dx}" y="{dy+106}" class="note">Strict post-shock RR = 3.911 (P = 0.00024); unadjusted 1-yr upstream shock RR = 5.554 (P &lt; 10⁻¹⁶)</text>')

    s.append(f'<text x="{dx}" y="{dy+138}" class="val" style="font-size:12px">2. Mechanistic case study of all 13 strict S=0 survivors (10 WebR + 3 static)</text>')
    segs = [
        ("Static recovery", 3, C_MUTED, "3/13 (23.1%) — byte-identical, no code edit"),
        ("Unused dep", 1, C_SKY, "1/13 (7.7%) — WebR exact (kpodclustr)"),
        ("Vendored code", 4, C_TEAL, "4/13 (30.8%) — WebR executed; copied archived code"),
        ("Migrated dep", 5, C_BLUE, "5/13 (38.5%) — WebR executed (4 pure-R WASM scope)"),
    ]
    bx0, by0, total_w = dx, dy + 152, 650
    cur_x = bx0
    for name, cnt, col, desc in segs:
        sw = (cnt / 13.0) * total_w
        s.append(f'<rect x="{cur_x:.1f}" y="{by0}" width="{sw-2:.1f}" height="28" rx="3" fill="{col}"/>')
        s.append(f'<text x="{cur_x + sw/2:.1f}" y="{by0+18}" text-anchor="middle" class="tick" style="fill:#FFFFFF;font-weight:700">{cnt}/13</text>')
        cur_x += sw
    for i, (name, cnt, col, desc) in enumerate(segs):
        ly = by0 + 44 + (i // 2) * 20
        lx = bx0 + (i % 2) * 332
        s.append(f'<rect x="{lx}" y="{ly-10}" width="11" height="11" rx="2" fill="{col}"/>')
        s.append(f'<text x="{lx+16}" y="{ly}" class="note" style="fill:#0F172A;font-size:9.8px">{escape(desc)}</text>')

    s.append(f'<rect x="{dx}" y="{by0+82}" width="650" height="106" rx="5" fill="#FFF7ED" stroke="#FDBA74" stroke-width="1"/>')
    s.append(f'<text x="{dx+12}" y="{by0+102}" class="val" style="fill:#9A3412;font-size:11px">Silent regressions caught by live WebR 0.5.3 / R 4.5.1 execution (3/9 true migrations = 33.3%):</text>')
    s.append(f'<text x="{dx+12}" y="{by0+123}" class="note" style="fill:#7C2D12">• tipa::circMean: breaking argument rename (na.rm → naRm) fails legacy calls</text>')
    s.append(f'<text x="{dx+12}" y="{by0+143}" class="note" style="fill:#7C2D12">• raincpc::sdm_as_asc: drops SDMTools type="factor" support + inherits truncated-input bug</text>')
    s.append(f'<text x="{dx+12}" y="{by0+163}" class="note" style="fill:#7C2D12">• SegCorr::segmented_signal: shifts multivariate cghseg to univariate jointseg::Fpsn</text>')
    s.append(f'<text x="{dx+12}" y="{by0+180}" class="note" style="fill:#9A3412;font-style:italic;font-size:9.3px">Scope: n = 13 case study illustrates failure mechanisms; not extrapolated to all software.</text>')

    s.append("</svg>")
    out = os.path.join(DOCS_DIR, "fig1_cish_v21_ecosystems_cran.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(s))
    pymupdf.open(out).load_page(0).get_pixmap(dpi=220).save(out.replace(".svg", ".png"))
    print("Wrote", out)


def build_fig2_dynamics_baselines():
    p0_recs = json.load(open(os.path.join(EXP_DIR, "p0_all_records.json"), "r", encoding="utf-8"))
    rig = json.load(open(os.path.join(EXP_DIR, "cish_v21_rigor_audit.json"), "r", encoding="utf-8"))
    fc = json.load(open(os.path.join(ROOT, "atlas", "forecasts", "world_models_forecast_20261225.json"), "r", encoding="utf-8"))
    bs = rig["p0_p2_three_baseline_comparison"]["baselines"]

    W, H = 1520, 1020
    s = svg_header(W, H)

    panels = [
        (24, 24, 724, 472, "a", "5-year rolling forecasts over 2016–2025 (N = 3,484 obs; 1,453 papers)"),
        (772, 24, 724, 472, "b", "Disciplinary breakout tails across 3 causal baselines (Damped, 5×c(t₀), WSB)"),
        (24, 520, 724, 472, "c", "Out-of-sample 2020→2025 breakout prediction (1,453 unique papers, B = 10,000)"),
        (772, 520, 724, 472, "d", "Sealed 2027–2030 World Models benchmark (captured 2026-12-24)"),
    ]
    for x, y, pw, ph, lbl, title in panels:
        s.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>')
        s.append(f'<text x="{x+14}" y="{y+30}" class="panel-lbl">{lbl}</text>')
        s.append(f'<text x="{x+38}" y="{y+29}" class="title">{escape(title)}</text>')

    # ---------------- PANEL a: 4 mutually exclusive categories ----------------
    ax, ay, aw, ah = 105, 82, 600, 340
    min_log, max_log = 0.7, 5.2

    def px(v):
        lv = max(min_log, min(max_log, math.log10(max(1.0, v))))
        return ax + (lv - min_log) / (max_log - min_log) * aw

    def py(v):
        lv = max(min_log, min(max_log, math.log10(max(1.0, v))))
        return ay + ah - (lv - min_log) / (max_log - min_log) * ah

    for exp in (1, 2, 3, 4, 5):
        v = 10 ** exp
        gx, gy = px(v), py(v)
        s.append(f'<line x1="{gx:.1f}" y1="{ay}" x2="{gx:.1f}" y2="{ay+ah}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<line x1="{ax}" y1="{gy:.1f}" x2="{ax+aw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        lbl = f"10^{exp}" if exp >= 4 else f"{v:,}"
        s.append(f'<text x="{gx:.1f}" y="{ay+ah+18}" text-anchor="middle" class="tick">{lbl}</text>')
        s.append(f'<text x="{ax-8}" y="{gy+4:.1f}" text-anchor="end" class="tick">{lbl}</text>')

    pts_up = [(px(10 ** t), py(2.0 * (10 ** t))) for t in [0.7, 2.0, 3.5, 4.9]]
    pts_dn = [(px(10 ** t), py(0.5 * (10 ** t))) for t in [4.9, 3.5, 2.0, 0.7]]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pts_up + pts_dn))
    s.append(f'<polygon points="{poly}" fill="{C_SKY}" fill-opacity="0.16"/>')
    s.append(f'<line x1="{px(5):.1f}" y1="{py(5):.1f}" x2="{px(10**5):.1f}" y2="{py(10**5):.1f}" stroke="{C_SLATE}" stroke-width="1.2" stroke-dasharray="5,4"/>')

    # Classify strictly into 4 mutually exclusive bins
    corridor, decays, small_gt2, jumps = [], [], [], []
    for r in p0_recs:
        fx, ry = float(r["F_pred_5y"]), float(r["R_realized_5y"])
        rat = ry / fx
        if rat > 2.0 and ry >= 100:
            jumps.append((fx, ry))
        elif rat > 2.0:
            small_gt2.append((fx, ry))
        elif rat < 0.5:
            decays.append((fx, ry))
        else:
            corridor.append((fx, ry))

    for i, (fx, ry) in enumerate(corridor):
        if i % 2 != 0:
            continue
        if fx >= 5 and ry >= 5:
            s.append(f'<circle cx="{px(fx):.1f}" cy="{py(ry):.1f}" r="2.1" fill="{C_BLUE}" fill-opacity="0.30"/>')
    for fx, ry in decays:
        if fx >= 5 and ry >= 5:
            s.append(f'<circle cx="{px(fx):.1f}" cy="{py(ry):.1f}" r="2.3" fill="{C_MUTED}" fill-opacity="0.50"/>')
    for fx, ry in small_gt2:
        if fx >= 5 and ry >= 5:
            s.append(f'<circle cx="{px(fx):.1f}" cy="{py(ry):.1f}" r="2.6" fill="{C_YELLOW}" fill-opacity="0.78"/>')
    for fx, ry in jumps:
        if fx >= 5 and ry >= 5:
            s.append(f'<circle cx="{px(fx):.1f}" cy="{py(ry):.1f}" r="3.1" fill="{C_ORANGE}" fill-opacity="0.82" stroke="#FFFFFF" stroke-width="0.4"/>')

    s.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="none" stroke="{C_SLATE}" stroke-width="1.2"/>')
    s.append(f'<text x="{ax+aw/2:.1f}" y="{ay+ah+40}" text-anchor="middle" class="axis">Causal 5-year forecast F(t₀, t₀+5) (citations, log scale)</text>')
    s.append(f'<text x="{ax-58}" y="{ay+ah/2:.1f}" text-anchor="middle" class="axis" transform="rotate(-90 {ax-58} {ay+ah/2:.1f})">Realized 5-year increment R(t₀+5)</text>')

    s.append(f'<rect x="{ax+10}" y="{ay+10}" width="290" height="90" rx="4" fill="#FFFFFF" fill-opacity="0.94" stroke="#CBD5E1"/>')
    s.append(f'<circle cx="{ax+24}" cy="{ay+26}" r="3.5" fill="{C_BLUE}"/><text x="{ax+35}" y="{ay+30}" class="note">Strict [0.5F, 2F] (79.4%; ρ = 0.957)</text>')
    s.append(f'<circle cx="{ax+24}" cy="{ay+46}" r="3.5" fill="{C_ORANGE}"/><text x="{ax+35}" y="{ay+50}" class="note">Structural jump R &gt; 2F, R ≥ 100 (7.8%, n=271)</text>')
    s.append(f'<circle cx="{ax+24}" cy="{ay+66}" r="3.5" fill="{C_YELLOW}"/><text x="{ax+35}" y="{ay+70}" class="note">Small-scale R &gt; 2F, R &lt; 100 (2.8%, n=98)</text>')
    s.append(f'<circle cx="{ax+24}" cy="{ay+86}" r="3.5" fill="{C_MUTED}"/><text x="{ax+35}" y="{ay+90}" class="note">Decay R &lt; 0.5F (10.0%, n=348)</text>')

    # ---------------- PANEL b: 3-Way Baseline Comparison by Discipline ----------------
    bx, by, bw, bh = 855, 95, 610, 320
    doms = ["AI & World Models", "Cybersecurity", "Physics"]
    models = [
        ("Damped accel (ρ=0.957)", "damped_acceleration", C_ORANGE),
        ("Naive 5×c(t₀) (ρ=0.953)", "naive_5x_ct0", C_BLUE),
        ("WSB Science 2013 (ρ=0.853)", "wsb_science_2013_causal", C_TEAL),
    ]
    max_pct = 30.0
    for pct in (0, 5, 10, 15, 20, 25, 30):
        gy = by + bh - (pct / max_pct) * bh
        s.append(f'<line x1="{bx}" y1="{gy:.1f}" x2="{bx+bw}" y2="{gy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{bx-10}" y="{gy+4:.1f}" text-anchor="end" class="tick">{pct}%</text>')
    gw = bw / 3.0
    bar_w = 46
    for di, dom in enumerate(doms):
        xc = bx + di * gw + gw / 2
        for mi, (mlbl, mkey, col) in enumerate(models):
            val = bs[mkey]["by_domain"][dom]["jump_pct"]
            x0 = xc + (mi - 1.5) * (bar_w + 6) + 3
            h0 = (val / max_pct) * bh
            y0 = by + bh - h0
            s.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bar_w}" height="{h0:.1f}" rx="3" fill="{col}"/>')
            s.append(f'<text x="{x0+bar_w/2:.1f}" y="{y0-6:.1f}" text-anchor="middle" class="val" style="font-size:10px">{val:.1f}%</text>')
        n_d = bs["damped_acceleration"]["by_domain"][dom]["n_obs"]
        s.append(f'<text x="{xc:.1f}" y="{by+bh+20}" text-anchor="middle" class="axis" style="font-weight:700">{escape(dom)}</text>')
        s.append(f'<text x="{xc:.1f}" y="{by+bh+36}" text-anchor="middle" class="tick">n = {n_d:,} obs</text>')
    # Legend
    s.append(f'<rect x="{bx+bw-235}" y="{by+8}" width="225" height="68" rx="4" fill="#FFFFFF" stroke="#CBD5E1"/>')
    for mi, (mlbl, mkey, col) in enumerate(models):
        s.append(f'<rect x="{bx+bw-224}" y="{by+18+mi*20}" width="11" height="11" rx="2" fill="{col}"/>')
        s.append(f'<text x="{bx+bw-208}" y="{by+28+mi*20}" class="note">{escape(mlbl)}</text>')
    s.append(f'<line x1="{bx}" y1="{by+bh}" x2="{bx+bw}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{bx}" y1="{by}" x2="{bx}" y2="{by+bh}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{bx-46}" y="{by+bh/2:.1f}" text-anchor="middle" class="axis" transform="rotate(-90 {bx-46} {by+bh/2:.1f})">5-year breakout rate (%)</text>')

    # ---------------- PANEL c: OOS 2020->2025 across all 3 baselines + Mature (>=7yr) ----------------
    cx, cy, cw, ch = 265, 585, 430, 340
    o_d = bs["damped_acceleration"]["oos_2020_breakout_prediction"]
    o_n = bs["naive_5x_ct0"]["oos_2020_breakout_prediction"]
    o_w = bs["wsb_science_2013_causal"]["oos_2020_breakout_prediction"]
    metrics = [
        ("Damped: Age/Dom/Cum only", o_d["baseline_roc_auc"], C_MUTED, f"PR {o_d['baseline_pr_auc']:.3f} | Brier {o_d['baseline_brier']:.4f}"),
        ("Damped: +Pre-t₀ precursors", o_d["full_roc_auc"], C_ORANGE, f"Δ={o_d['delta_roc_auc']:+.3f} (P≤0.0001) | PR {o_d['full_pr_auc']:.3f}"),
        ("Naive 5×c(t₀): Baseline", o_n["baseline_roc_auc"], C_MUTED, f"PR {o_n['baseline_pr_auc']:.3f} | n=115 jumps"),
        ("Naive 5×c(t₀): +Precursors", o_n["full_roc_auc"], C_BLUE, f"Δ={o_n['delta_roc_auc']:+.3f} (P≤0.0001) | PR {o_n['full_pr_auc']:.3f}"),
        ("WSB 2013: Baseline → +Prec", o_w["full_roc_auc"], C_TEAL, f"0.850→0.863 (Δ=+0.014, P≤0.0028)"),
        ("Mature papers (age ≥ 7 yr)", 0.8507, C_PURPLE, "n = 1,763 obs | momentum freshness"),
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
        s.append(f'<text x="{cx+8}" y="{y_mid+3:.1f}" class="tick" style="fill:#FFFFFF;font-size:9.8px">{escape(note)}</text>')
    s.append(f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<line x1="{cx}" y1="{cy+ch}" x2="{cx+cw}" y2="{cy+ch}" stroke="{C_SLATE}" stroke-width="1.3"/>')
    s.append(f'<text x="{cx+cw/2:.1f}" y="{cy+ch+40}" text-anchor="middle" class="axis">Out-of-sample ROC-AUC (2020→2025 unique 1,453 papers; 10,000 bootstraps)</text>')

    # ---------------- PANEL d: Sealed 2027-2030 World Models Registry ----------------
    dx, dy, dw, dh = 1030, 585, 395, 340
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
    s.append(f'<text x="{dx+dw/2-20:.1f}" y="{dy+dh+40}" text-anchor="middle" class="axis">Prior p₀ (2026 partial-year lag noted; SHA-256 in Data Availability)</text>')

    s.append("</svg>")
    out = os.path.join(DOCS_DIR, "fig2_cish_v21_dynamics_baselines.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(s))
    pymupdf.open(out).load_page(0).get_pixmap(dpi=220).save(out.replace(".svg", ".png"))
    print("Wrote", out)


if __name__ == "__main__":
    build_fig1_ecosystems_cran()
    build_fig2_dynamics_baselines()
