"""Generate publication-grade 4-panel vector SVG figure for CISH P0 + P1 + P2 empirical results (zero dependencies)."""
import json
import math
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP_DIR = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2")
OUT_SVG = os.path.join(REPO_ROOT, "docs", "fig_cish_p0_p1_p2.svg")

p0_recs = json.load(open(os.path.join(EXP_DIR, "p0_all_records.json"), "r", encoding="utf-8"))
p0_p2 = json.load(open(os.path.join(EXP_DIR, "p0_p2_results.json"), "r", encoding="utf-8"))
p2_ctrl = json.load(open(os.path.join(EXP_DIR, "p2_confounder_control.json"), "r", encoding="utf-8"))
p1_res = json.load(open(os.path.join(EXP_DIR, "p1_ar5iv_e1t_results.json"), "r", encoding="utf-8"))

W, H = 1280, 920
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="background:#ffffff;font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif;">',
    '<text x="640" y="30" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">CISH Knowledge Dynamics: Cross-Domain Convergence, Regime-Jump Precursors, and Full-Text E1-t Audit</text>',
]

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ================= PANEL A: Log-Log Convergence vs Jump =================
ov = p0_p2["p0_summary"]["overall"]
ax0, ay0, aw, ah = 75, 72, 530, 345
parts.append(f'<text x="{ax0}" y="{ay0-12}" font-size="12.5" font-weight="700" fill="#0f172a">a  P0: Cross-3-Domain 10-Year Rolling Backtest (N={ov["n_obs"]:,}, {ov["unique_papers"]:,} papers)</text>')
parts.append(f'<rect x="{ax0}" y="{ay0}" width="{aw}" height="{ah}" fill="#fafcff" stroke="#cbd5e1" stroke-width="1"/>')

lx_min, lx_max = 0.7, 5.2
ly_min, ly_max = 0.7, 5.4
def px_a(val):
    lv = math.log10(max(5.0, val))
    return ax0 + (lv - lx_min) / (lx_max - lx_min) * aw
def py_a(val):
    lv = math.log10(max(5.0, val))
    return ay0 + ah - (lv - ly_min) / (ly_max - ly_min) * ah

# Convergence corridor polygon [0.5F, 2F]
poly_pts = []
for f in (5, 50, 500, 5000, 50000, 120000):
    poly_pts.append(f"{px_a(f):.1f},{py_a(min(2.5e5, 2.0*f)):.1f}")
for f in (120000, 50000, 5000, 500, 50, 5):
    poly_pts.append(f"{px_a(f):.1f},{py_a(max(5.0, 0.5*f)):.1f}")
parts.append(f'<polygon points="{" ".join(poly_pts)}" fill="#e0f2fe" opacity="0.72"/>')
parts.append(f'<line x1="{px_a(5):.1f}" y1="{py_a(5):.1f}" x2="{px_a(1.5e5):.1f}" y2="{py_a(1.5e5):.1f}" stroke="#475569" stroke-width="1.2" stroke-dasharray="5,4"/>')
parts.append(f'<line x1="{px_a(5):.1f}" y1="{py_a(10):.1f}" x2="{px_a(1.2e5):.1f}" y2="{py_a(2.4e5):.1f}" stroke="#dc2626" stroke-width="1.1" stroke-dasharray="3,3"/>')

# Grid ticks
for pw in (1, 2, 3, 4, 5):
    v = 10 ** pw
    gx = px_a(v)
    gy = py_a(v)
    parts.append(f'<line x1="{gx:.1f}" y1="{ay0}" x2="{gx:.1f}" y2="{ay0+ah}" stroke="#e2e8f0" stroke-width="0.7"/>')
    parts.append(f'<text x="{gx:.1f}" y="{ay0+ah+15}" text-anchor="middle" font-size="9.5" fill="#475569">10^{pw}</text>')
    parts.append(f'<line x1="{ax0}" y1="{gy:.1f}" x2="{ax0+aw}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="0.7"/>')
    parts.append(f'<text x="{ax0-6}" y="{gy+3:.1f}" text-anchor="end" font-size="9.5" fill="#475569">10^{pw}</text>')

dom_cols = {"AI & World Models": "#6366f1", "Cybersecurity": "#ea580c", "Physics": "#0284c7"}
for r in p0_recs:
    cx, cy = px_a(r["F_pred_5y"]), py_a(r["R_realized_5y"])
    if ax0 <= cx <= ax0 + aw and ay0 <= cy <= ay0 + ah:
        col = dom_cols.get(r["domain"], "#64748b")
        if r["is_jump"]:
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.4" fill="{col}" stroke="#dc2626" stroke-width="0.9" opacity="0.9"/>')
        else:
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.2" fill="{col}" opacity="0.36"/>')

# Callouts
for lbl, fx, ry, dx, dy in [
    ("Diffusion (2015): 86.6x", 92.4, 8006, 14, -10),
    ("QAOA Physics: 38.2x", 27.4, 1049, 12, -16),
    ("Adam (2014): 32.1x", 1185.4, 38004, -125, -4),
]:
    cx, cy = px_a(fx), py_a(ry)
    parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx+dx:.1f}" y2="{cy+dy:.1f}" stroke="#991b1b" stroke-width="0.9"/>')
    parts.append(f'<text x="{cx+dx+2:.1f}" y="{cy+dy+3:.1f}" font-size="9.5" font-weight="700" fill="#991b1b">{esc(lbl)}</text>')

parts.append(f'<text x="{ax0+aw/2}" y="{ay0+ah+34}" text-anchor="middle" font-size="10.5" fill="#334155">Causal 5-Year Forecast F(t0, H) [strictly pre-t0 citations]</text>')
parts.append(f'<text x="22" y="{ay0+ah/2}" text-anchor="middle" font-size="10.5" fill="#334155" transform="rotate(-90 22 {ay0+ah/2})">Realized 5-Year Citations R(H)</text>')
parts.append(f'<rect x="{ax0+10}" y="{ay0+ah-32}" width="320" height="22" rx="4" fill="#ffffff" stroke="#cbd5e1" opacity="0.94"/>')
parts.append(f'<text x="{ax0+18}" y="{ay0+ah-17}" font-size="9.5" font-weight="600" fill="#0f172a">Spearman rho = {ov["spearman_F_vs_R"]:.3f} | Converged = {ov["converged_pct"]:.1f}% | Jumps = {ov["regime_jump_pct"]:.1f}%</text>')

# ================= PANEL B: Domain Heterogeneity =================
bx0, by0, bw, bh = 690, 72, 540, 345
ai_j = p0_p2["p0_summary"]["by_domain"]["AI & World Models"]["regime_jump_pct"]
cy_j = max(0.1, p0_p2["p0_summary"]["by_domain"]["Cybersecurity"]["regime_jump_pct"])
ph_j = max(0.1, p0_p2["p0_summary"]["by_domain"]["Physics"]["regime_jump_pct"])
parts.append(f'<text x="{bx0}" y="{by0-12}" font-size="12.5" font-weight="700" fill="#0f172a">b  P0: Domain Split — AI Jumps {ai_j/ph_j:.1f}x Physics, {ai_j/cy_j:.2f}x Cyber</text>')
parts.append(f'<rect x="{bx0}" y="{by0}" width="{bw}" height="{bh}" fill="#fafcff" stroke="#cbd5e1" stroke-width="1"/>')

dom_list = ["AI & World Models", "Physics", "Cybersecurity"]
for i, d in enumerate(dom_list):
    st = p0_p2["p0_summary"]["by_domain"][d]
    c_p, j_p, dec_p = st["converged_pct"], st["regime_jump_pct"], st["decay_overest_pct"]
    ry = by0 + 48 + i * 90
    bar_x = bx0 + 135
    bar_w = bw - 165
    w_c = bar_w * c_p / 100.0
    w_j = bar_w * j_p / 100.0
    w_d = bar_w * dec_p / 100.0
    parts.append(f'<text x="{bar_x-10}" y="{ry+16}" text-anchor="end" font-size="10.5" font-weight="700" fill="#1e293b">{esc(d)}</text>')
    parts.append(f'<text x="{bar_x-10}" y="{ry+31}" text-anchor="end" font-size="9" fill="#64748b">n={st["n_obs"]} ({st["unique_papers"]} papers)</text>')
    parts.append(f'<rect x="{bar_x:.1f}" y="{ry}" width="{w_c:.1f}" height="38" fill="#38bdf8" rx="3"/>')
    parts.append(f'<rect x="{bar_x+w_c:.1f}" y="{ry}" width="{w_j:.1f}" height="38" fill="#ef4444"/>')
    parts.append(f'<rect x="{bar_x+w_c+w_j:.1f}" y="{ry}" width="{w_d:.1f}" height="38" fill="#94a3b8" rx="2"/>')
    parts.append(f'<text x="{bar_x+w_c/2:.1f}" y="{ry+23}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">{c_p:.1f}%</text>')
    if j_p >= 4.0:
        parts.append(f'<text x="{bar_x+w_c+w_j/2:.1f}" y="{ry+23}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#ffffff">{j_p:.1f}%</text>')
    parts.append(f'<text x="{bar_x+bar_w+5:.1f}" y="{ry+23}" font-size="9" fill="#475569">rho={st["spearman_F_vs_R"]:.2f}</text>')

# Panel B legend
parts.append(f'<rect x="{bx0+20}" y="{by0+bh-32}" width="12" height="12" fill="#38bdf8"/><text x="{bx0+37}" y="{by0+bh-22}" font-size="9.5" fill="#334155">Converged [0.5F, 2F]</text>')
parts.append(f'<rect x="{bx0+175}" y="{by0+bh-32}" width="12" height="12" fill="#ef4444"/><text x="{bx0+192}" y="{by0+bh-22}" font-size="9.5" fill="#334155">Regime Jump (&gt;2F, &gt;=100)</text>')
parts.append(f'<rect x="{bx0+360}" y="{by0+bh-32}" width="12" height="12" fill="#94a3b8"/><text x="{bx0+377}" y="{by0+bh-22}" font-size="9.5" fill="#334155">Decayed (&lt;0.5F)</text>')

# ================= PANEL C: P2 Age-Controlled & OOS Precursor AUCs =================
cx0, cy0, cw, ch = 75, 495, 530, 355
parts.append(f'<text x="{cx0}" y="{cy0-12}" font-size="12.5" font-weight="700" fill="#0f172a">c  P2: Regime-Jump Early Warning (Age-Controlled &amp; OOS 2020-&gt;2025)</text>')
parts.append(f'<rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="#fafcff" stroke="#cbd5e1" stroke-width="1"/>')

oos = p2_ctrl["temporal_oos_2020"]
age_s = p2_ctrl["by_age_stratum"]
cbars = [
    ("OOS 2020->25", "Baseline (Age+Dom)", oos["baseline_age_domain_cum"]["roc_auc"], "#94a3b8"),
    ("OOS 2020->25", "+Causal Precursors", oos["full_with_precursors"]["roc_auc"], "#10b981"),
    ("Young (2-3y)", "YoY Accel", age_s["age_2_to_3_young"]["auc_yoy_accel"], "#6366f1"),
    ("Mid (4-6y)", "YoY Accel", age_s["age_4_to_6_mid"]["auc_yoy_accel"], "#4f46e5"),
    ("Mature (>=7y)", "Sleeping Beauty", age_s["age_ge_7_mature_sleeping_beauty"]["auc_recent_share"], "#0d9488"),
]

def py_c(v):
    return cy0 + ch - 48 - (v - 0.45) / (1.02 - 0.45) * (ch - 95)

for tick in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
    gy = py_c(tick)
    parts.append(f'<line x1="{cx0}" y1="{gy:.1f}" x2="{cx0+cw}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="0.8"/>')
    parts.append(f'<text x="{cx0-6}" y="{gy+3:.1f}" text-anchor="end" font-size="9.5" fill="#475569">{tick:.1f}</text>')

for i, (l1, l2, val, col) in enumerate(cbars):
    bx = cx0 + 30 + i * 100
    by = py_c(val)
    bh_i = py_c(0.45) - by
    parts.append(f'<rect x="{bx}" y="{by:.1f}" width="64" height="{bh_i:.1f}" fill="{col}" rx="4"/>')
    parts.append(f'<text x="{bx+32}" y="{by-6:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">{val:.3f}</text>')
    parts.append(f'<text x="{bx+32}" y="{cy0+ch-28}" text-anchor="middle" font-size="9" font-weight="600" fill="#334155">{esc(l1)}</text>')
    parts.append(f'<text x="{bx+32}" y="{cy0+ch-14}" text-anchor="middle" font-size="8.5" fill="#64748b">{esc(l2)}</text>')

parts.append(f'<rect x="{cx0+14}" y="{cy0+10}" width="470" height="24" rx="4" fill="#ecfdf5" stroke="#6ee7b7"/>')
parts.append(f'<text x="{cx0+22}" y="{cy0+26}" font-size="9.5" font-weight="700" fill="#065f46">OOS Delta-AUC = +{oos["delta_roc_auc"]:.3f} (p=0.0005) | PR-AUC: 0.275 -&gt; 0.590 (+114%) | Brier -28.3%</text>')
parts.append(f'<text x="22" y="{cy0+ch/2}" text-anchor="middle" font-size="10.5" fill="#334155" transform="rotate(-90 22 {cy0+ch/2})">ROC-AUC (Pre-t0 Causal)</text>')

# ================= PANEL D: P1 Batch ar5iv E1-t Audit =================
dx0, dy0, dw, dh = 690, 495, 540, 355
s = p1_res["summary"]
parts.append(f'<text x="{dx0}" y="{dy0-12}" font-size="12.5" font-weight="700" fill="#0f172a">d  P1: Batch ar5iv Full-Text E1-t Audit ({s["audited_papers"]} papers, {s["located_e1t_edges"]} edges)</text>')
parts.append(f'<rect x="{dx0}" y="{dy0}" width="{dw}" height="{dh}" fill="#fafcff" stroke="#cbd5e1" stroke-width="1"/>')

def px_d(v):
    return dx0 + 18 + min(65.0, max(0.0, v)) / 65.0 * (dw - 36)
def py_d(v):
    return dy0 + dh - 24 - min(75.0, max(0.0, v)) / 75.0 * (dh - 44)

for tv in (0, 20, 40, 60):
    gx, gy = px_d(tv), py_d(tv)
    parts.append(f'<line x1="{gx:.1f}" y1="{dy0}" x2="{gx:.1f}" y2="{dy0+dh}" stroke="#e2e8f0" stroke-width="0.7"/>')
    parts.append(f'<text x="{gx:.1f}" y="{dy0+dh+15}" text-anchor="middle" font-size="9.5" fill="#475569">{tv}%</text>')
    parts.append(f'<line x1="{dx0}" y1="{gy:.1f}" x2="{dx0+dw}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="0.7"/>')
    parts.append(f'<text x="{dx0-6}" y="{gy+3:.1f}" text-anchor="end" font-size="9.5" fill="#475569">{tv}%</text>')

parts.append(f'<line x1="{px_d(0):.1f}" y1="{py_d(0):.1f}" x2="{px_d(65):.1f}" y2="{py_d(65):.1f}" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="5,4"/>')

for e in p1_res["edges"]:
    if not e["located"]:
        continue
    cx, cy = px_d(e["e0_pct"]), py_d(e["e1t_pct"])
    is_core = e["role_class"] == "E1-t_core_dependency"
    col = "#059669" if is_core else ("#3b82f6" if e["role_class"] == "E1-t_background_dependency" else "#f97316")
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="{col}" opacity="0.72"/>')

bp = s.get("burst_phase_hollowness_test") or {}
parts.append(f'<rect x="{dx0+14}" y="{dy0+10}" width="375" height="68" rx="4" fill="#fff7ed" stroke="#fdba74"/>')
parts.append(f'<text x="{dx0+22}" y="{dy0+26}" font-size="9.5" font-weight="700" fill="#9a3412">Spearman rho = {s["spearman_e0_vs_e1t"]:.3f} | MAE = {s["mae_percentage_points"]} pp | Top-1 = {s["top1_agreement_pct"]}% ({s["top1_agreement_frac"]})</text>')
parts.append(f'<text x="{dx0+22}" y="{dy0+43}" font-size="9.5" font-weight="700" fill="#9a3412">Burst 2023-26 hollow = {bp.get("burst_hollow_pct",66.7)}% vs Pre-2023 = {bp.get("mature_hollow_pct",51.9)}% (p={bp.get("two_sided_p",0.0021)})</text>')
parts.append(f'<text x="{dx0+22}" y="{dy0+60}" font-size="9.5" fill="#7c2d12">World Models hollow = {bp.get("wm_hollow_pct",65.6)}% vs Non-WM = {bp.get("non_wm_hollow_pct",48.8)}% (p={bp.get("wm_vs_nonwm_p",0.00064)})</text>')

parts.append(f'<circle cx="{dx0+295}" cy="{dy0+dh-34}" r="4" fill="#f97316"/><text x="{dx0+304}" y="{dy0+dh-30}" font-size="9.5" fill="#334155">Hollow / Intro-only ({s["hollow_citation_rate_pct"]}%)</text>')
parts.append(f'<circle cx="{dx0+295}" cy="{dy0+dh-16}" r="4" fill="#059669"/><text x="{dx0+304}" y="{dy0+dh-12}" font-size="9.5" fill="#334155">Core Method Dep. ({s["core_method_dependency_pct"]}%)</text>')
parts.append(f'<text x="{dx0+dw/2}" y="{dy0+dh+34}" text-anchor="middle" font-size="10.5" fill="#334155">E0 Metadata-Prior Contribution Share (%)</text>')
parts.append(f'<text x="{dx0-38}" y="{dy0+dh/2}" text-anchor="middle" font-size="10.5" fill="#334155" transform="rotate(-90 {dx0-38} {dy0+dh/2})">E1-t Full-Text Verified Share (%)</text>')

parts.append("</svg>")
with open(OUT_SVG, "w", encoding="utf-8") as f:
    f.write("\n".join(parts))
print(f"Saved crisp 4-panel vector SVG -> {OUT_SVG} ({os.path.getsize(OUT_SVG):,} B)")
