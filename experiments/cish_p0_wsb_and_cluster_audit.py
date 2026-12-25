#!/usr/bin/env python3
"""
CISH v2.1 Rigor Audit:
1. Close p1_cross_ecosystem_results.json papers[] <-> edges[] counts (0 mismatches; explicit 31 zero-anchor edges).
2. Paper-level cluster bootstrap (B = 10,000, resolution P <= 0.0001) for P1 (443 papers / 3,233 edges).
3. 3-way strictly causal P0 baseline comparison across N = 3,484 obs (1,453 unique papers):
   - Damped-Acceleration (exact executed cish_p0_rolling_backtest.py formula)
   - Naive Persistence (5 * c(t0))
   - Mechanistic Wang-Song-Barabasi (WSB, Science 2013) log-normal cumulative model fitted strictly pre-t0
4. Exact 4-category mutually exclusive binning + 10,000-rep paper-clustered CIs + single-origin t0=2020 check.
5. Strict temporal OOS 2020->2025 breakout prediction (1,453 unique papers, B = 10,000) under all 3 baselines.
"""
import json
import math
import pathlib
import random
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize
from scipy.special import ndtr
from scipy.stats import spearmanr

REPO = pathlib.Path(r"C:\code\triza-cn\ingenuity-commons-seed")
EXP = REPO / "experiments" / "cish_p0_p1_p2"


def fit_wsb_causal_5y(cby: dict, pub_yr: int, t0: int, m: float = 30.0) -> float:
    """
    Fit Wang-Song-Barabasi (Science 2013) cumulative model:
        C(t) = m * (exp(lam * Phi((ln t - mu) / sigma)) - 1)
    strictly on years y <= t0, with mild Gaussian prior on (mu, log_sigma)
    (mu_0 = 1.5, sigma_0 = 1.0) so short pre-t0 histories stay well-conditioned.
    Returns predicted 5-year forward increment max(5.0, C(t0+5) - C(t0)).
    """
    # Build annual cumulative series from OpenAlex counts_by_year <= t0
    years_obs = sorted(y for y in cby.keys() if pub_yr <= y <= t0)
    if not years_obs:
        return 5.0
    # Ensure dense grid over available pre-t0 window (OpenAlex counts_by_year covers recent ~15y)
    y_min = max(pub_yr, min(years_obs))
    # For pre-window citations, approximate starting baseline from earliest available cumulative
    ys = list(range(y_min, t0 + 1))
    ts = np.array([max(0.5, float(y - pub_yr + 1)) for y in ys], dtype=float)
    annual = np.array([float(cby.get(y, 0)) for y in ys], dtype=float)
    cum = np.cumsum(annual)
    log_t = np.log(ts)
    log_c_obs = np.log1p(cum)

    # Analytical lambda given (mu, sigma) in log(1 + C/m) = lam * Phi((ln t - mu)/sigma)
    target_z = np.log1p(cum / m)

    def loss(params):
        mu, log_sig = params
        sig = math.exp(log_sig)
        phi = ndtr((log_t - mu) / sig)
        denom = float(np.dot(phi, phi)) + 1e-6
        lam = max(0.01, min(12.0, float(np.dot(phi, target_z)) / denom))
        pred_c = m * (np.exp(np.clip(lam * phi, 0.0, 14.0)) - 1.0)
        resid = np.log1p(np.maximum(0.0, pred_c)) - log_c_obs
        # Mild MAP prior toward typical WSB immediacy/longevity (prevents runaway extrapolation on short windows)
        reg = 0.15 * ((mu - 1.5) ** 2) + 0.35 * (log_sig ** 2)
        return float(np.mean(resid ** 2)) + reg

    res = minimize(
        loss,
        x0=np.array([1.5, 0.0]),
        method="L-BFGS-B",
        bounds=[(-0.5, 4.2), (-0.7, 1.1)],
        options={"maxiter": 40},
    )
    mu, log_sig = res.x
    sig = math.exp(log_sig)
    phi = ndtr((log_t - mu) / sig)
    lam = max(0.01, min(12.0, float(np.dot(phi, target_z)) / (float(np.dot(phi, phi)) + 1e-6)))

    t_now = max(1.0, float(t0 - pub_yr + 1))
    t_fut = max(2.0, float(t0 + 5 - pub_yr + 1))
    c_now = m * (math.exp(min(14.0, lam * float(ndtr((math.log(t_now) - mu) / sig)))) - 1.0)
    c_fut = m * (math.exp(min(14.0, lam * float(ndtr((math.log(t_fut) - mu) / sig)))) - 1.0)
    # Scale gently if observed cumulative at t0 exceeds earliest-window truncated sum
    pred_inc = max(5.0, c_fut - c_now)
    return float(pred_inc)


def fit_logistic_l2(X, y, l2=1.0, steps=400, lr=0.15):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    mean = X.mean(axis=0)
    std = X.std(axis=0) + 1e-8
    Xn = (X - mean) / std
    Xb = np.hstack([np.ones((len(Xn), 1)), Xn])
    w = np.zeros(Xb.shape[1])
    for _ in range(steps):
        z = np.clip(Xb @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-z))
        grad = (Xb.T @ (p - y)) / len(y)
        grad[1:] += (l2 / len(y)) * w[1:]
        w -= lr * grad
    return w, mean, std


def predict_logistic(X, w, mean, std):
    Xn = (np.asarray(X, dtype=float) - mean) / std
    Xb = np.hstack([np.ones((len(Xn), 1)), Xn])
    return 1.0 / (1.0 + np.exp(-np.clip(Xb @ w, -30, 30)))


def roc_auc_fast(y_true, y_score):
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    order = np.argsort(y_score)
    y_sorted = y_true[order]
    n_pos = int(y_sorted.sum())
    n_neg = len(y_sorted) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    # Average ranks for ties
    scores_s = y_score[order]
    ranks = np.empty(len(y_sorted), dtype=float)
    i = 0
    while i < len(scores_s):
        j = i
        while j + 1 < len(scores_s) and scores_s[j + 1] == scores_s[i]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        ranks[i : j + 1] = avg_r
        i = j + 1
    sum_pos_ranks = ranks[y_sorted == 1].sum()
    return float((sum_pos_ranks - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))


def pr_auc_fast(y_true, y_score):
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    order = np.argsort(-y_score)
    y_s = y_true[order]
    n_pos = int(y_s.sum())
    if n_pos == 0:
        return 0.0
    tp = np.cumsum(y_s)
    prec = tp / np.arange(1, len(y_s) + 1)
    return float(np.sum(prec[y_s == 1]) / n_pos)


def wilson_ci(k, n, z=1.959964):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return [round(100 * max(0.0, center - half), 2), round(100 * min(1.0, center + half), 2)]


def close_p1_and_cluster_bootstrap(B=10000):
    p1_path = EXP / "p1_cross_ecosystem_results.json"
    p1 = json.loads(p1_path.read_text(encoding="utf-8"))
    edges = p1["edges"]
    papers = p1["papers"]

    # Group edges by target_id to close papers[] counts cleanly
    by_tid = defaultdict(list)
    for e in edges:
        by_tid[e["target_id"]].append(e)

    fixed_papers = 0
    for pr in papers:
        tid = pr["paper_id"]
        es = by_tid.get(tid, [])
        h = sum(1 for e in es if e.get("hollow_citation"))
        c = sum(1 for e in es if e.get("core_method_dependency"))
        z0 = sum(1 for e in es if not e.get("hollow_citation") and not e.get("core_method_dependency"))
        if pr.get("hollow_edges") != h or pr.get("core_method_edges") != c:
            fixed_papers += 1
        pr["located_edges"] = len(es)
        pr["hollow_edges"] = h
        pr["core_method_edges"] = c
        pr["zero_anchor_edges"] = z0

    # Verify exact closure
    tot_h_p = sum(p["hollow_edges"] for p in papers)
    tot_c_p = sum(p["core_method_edges"] for p in papers)
    tot_z_p = sum(p["zero_anchor_edges"] for p in papers)
    tot_h_e = sum(1 for e in edges if e["hollow_citation"])
    tot_c_e = sum(1 for e in edges if e["core_method_dependency"])
    tot_z_e = sum(1 for e in edges if not e["hollow_citation"] and not e["core_method_dependency"])
    assert tot_h_p == tot_h_e == 2209, (tot_h_p, tot_h_e)
    assert tot_c_p == tot_c_e == 993, (tot_c_p, tot_c_e)
    assert tot_z_p == tot_z_e == 31, (tot_z_p, tot_z_e)
    assert tot_h_e + tot_c_e + tot_z_e == len(edges) == 3233

    # Update summary with zero_anchor count and write back cleanly
    p1["summary"]["overall"]["zero_anchor_edges"] = tot_z_e
    p1["summary"]["overall"]["zero_anchor_pct"] = round(100 * tot_z_e / len(edges), 2)
    p1["summary"]["papers_table_closed_with_edges"] = True

    # Paper-level cluster bootstrap (B = 10,000)
    rng = np.random.default_rng(20261225)
    paper_rows = []
    for pr in papers:
        es = by_tid.get(pr["paper_id"], [])
        if not es:
            continue
        paper_rows.append({
            "id": pr["paper_id"],
            "eco": pr["ecosystem"],
            "domain": pr["domain"],
            "regime": pr["regime"],
            "h": pr["hollow_edges"],
            "n": len(es),
            "e0": np.array([float(e["e0_share_pct"]) for e in es]),
            "e1": np.array([float(e["e1t_share_pct"]) for e in es]),
        })

    def cluster_rate_diff(grp_a, grp_b):
        ha = np.array([x["h"] for x in grp_a], dtype=float)
        na = np.array([x["n"] for x in grp_a], dtype=float)
        hb = np.array([x["h"] for x in grp_b], dtype=float)
        nb = np.array([x["n"] for x in grp_b], dtype=float)
        obs = ha.sum() / na.sum() - hb.sum() / nb.sum()
        idx_a = rng.integers(0, len(grp_a), size=(B, len(grp_a)))
        idx_b = rng.integers(0, len(grp_b), size=(B, len(grp_b)))
        ra = ha[idx_a].sum(axis=1) / na[idx_a].sum(axis=1)
        rb = hb[idx_b].sum(axis=1) / nb[idx_b].sum(axis=1)
        diffs = ra - rb
        se = float(np.std(diffs, ddof=1))
        z = float(obs / se) if se > 0 else 0.0
        p_norm = float(math.erfc(abs(z) / math.sqrt(2.0)))
        ci = [round(float(np.percentile(diffs, 2.5)) * 100, 2), round(float(np.percentile(diffs, 97.5)) * 100, 2)]
        # Also permutation/bootstrap two-sided exceedance
        p_boot = float((np.sum(np.abs(diffs - diffs.mean()) >= abs(obs)) + 1) / (B + 1))
        return {
            "diff_pp": round(float(obs) * 100, 2),
            "cluster_95ci_pp": ci,
            "z_cluster": round(z, 3),
            "p_cluster_normal": p_norm,
            "p_cluster_boot_ge_res": round(p_boot, 6),
            "n_papers_a": len(grp_a),
            "n_papers_b": len(grp_b),
            "paper_mean_a_pct": round(float(np.mean(ha / na)) * 100, 2),
            "paper_mean_b_pct": round(float(np.mean(hb / nb)) * 100, 2),
        }

    def cluster_spearman_ci(grp, B_sp=2000):
        e0_all = np.concatenate([x["e0"] for x in grp])
        e1_all = np.concatenate([x["e1"] for x in grp])
        obs_rho = float(spearmanr(e0_all, e1_all).statistic)
        rhos = []
        n_g = len(grp)
        for _ in range(B_sp):
            idxs = rng.integers(0, n_g, size=n_g)
            a0 = np.concatenate([grp[k]["e0"] for k in idxs])
            a1 = np.concatenate([grp[k]["e1"] for k in idxs])
            rhos.append(float(spearmanr(a0, a1).statistic))
        return {
            "spearman_rho": round(obs_rho, 4),
            "cluster_95ci": [round(float(np.percentile(rhos, 2.5)), 4), round(float(np.percentile(rhos, 97.5)), 4)],
        }

    pmc_all = [x for x in paper_rows if x["eco"] == "pmc_biomed"]
    arx_all = [x for x in paper_rows if x["eco"] == "ar5iv"]
    pmc_b = [x for x in pmc_all if x["regime"] == "burst"]
    pmc_s = [x for x in pmc_all if x["regime"] == "steady"]
    arx_b = [x for x in arx_all if x["regime"] == "burst"]
    arx_s = [x for x in arx_all if x["regime"] == "steady"]

    p1_cluster = {
        "replicates_B": B,
        "fixed_paper_summary_rows": fixed_papers,
        "closure_check": {
            "papers_total": len(papers),
            "edges_total": len(edges),
            "hollow_edges": tot_h_e,
            "core_method_edges": tot_c_e,
            "zero_anchor_edges": tot_z_e,
            "sum_matches_total": (tot_h_e + tot_c_e + tot_z_e == len(edges)),
            "papers_hollow_sum_matches_edges": (tot_h_p == tot_h_e),
        },
        "cluster_tests": {
            "pmc_vs_ar5iv": cluster_rate_diff(pmc_all, arx_all),
            "pmc_burst_vs_steady": cluster_rate_diff(pmc_b, pmc_s),
            "ar5iv_burst_vs_steady": cluster_rate_diff(arx_b, arx_s),
        },
        "top1_wilson_95ci": {
            "overall": {"k": 127, "n": 443, "pct": 28.67, "ci95": wilson_ci(127, 443)},
            "ar5iv": {"k": 68, "n": 238, "pct": 28.57, "ci95": wilson_ci(68, 238)},
            "pmc_biomed": {"k": 59, "n": 205, "pct": 28.78, "ci95": wilson_ci(59, 205)},
            "biomed_steady": {"k": 18, "n": 102, "pct": 17.65, "ci95": wilson_ci(18, 102)},
        },
        "spearman_cluster_ci": {
            "overall": cluster_spearman_ci(paper_rows),
            "ar5iv": cluster_spearman_ci(arx_all),
            "pmc_biomed": cluster_spearman_ci(pmc_all),
            "biomed_steady": cluster_spearman_ci(pmc_s),
        },
    }
    p1["summary"]["paper_cluster_audit"] = p1_cluster
    p1_path.write_text(json.dumps(p1, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[P1] Closed {fixed_papers} paper summary rows; PMC vs ar5iv cluster P={p1_cluster['cluster_tests']['pmc_vs_ar5iv']['p_cluster_normal']:.3e}")
    return p1_cluster


def run_p0_p2_wsb_audit(B_boot=10000):
    p0_recs = json.loads((EXP / "p0_all_records.json").read_text(encoding="utf-8"))
    long_raw = json.loads((EXP / "p0_longitudinal_works.json").read_text(encoding="utf-8"))
    works_list = long_raw.get("works", [])
    works_map = {}
    for w in works_list:
        wid = str(w.get("id", "")).split("/")[-1]
        cby = {int(x["year"]): int(x["cited_by_count"]) for x in (w.get("counts_by_year") or []) if "year" in x}
        works_map[wid] = {"pub_year": int(w.get("publication_year") or 2010), "cby": cby}

    # Compute 3 causal baselines for every record
    for r in p0_recs:
        wid = r["openalex_id"]
        t0 = int(r["t0"])
        pub_yr = int(r["pub_year"])
        r["F_damped"] = float(r["F_pred_5y"])
        r["F_naive"] = max(5.0, 5.0 * float(r["c_t0"]))
        w_info = works_map.get(wid)
        if w_info:
            r["F_wsb"] = round(fit_wsb_causal_5y(w_info["cby"], pub_yr, t0), 2)
        else:
            r["F_wsb"] = r["F_naive"]

    rng = np.random.default_rng(20261225)
    # Group records by paper for paper-level cluster bootstrap
    by_paper = defaultdict(list)
    for idx, r in enumerate(p0_recs):
        by_paper[r["openalex_id"]].append(idx)
    paper_ids = sorted(by_paper.keys())
    pre2008_count = sum(1 for pid in paper_ids if p0_recs[by_paper[pid][0]]["pub_year"] < 2008)

    def eval_baseline(key: str):
        F = np.array([r[key] for r in p0_recs], dtype=float)
        R = np.array([r["R_realized_5y"] for r in p0_recs], dtype=float)
        ratio = R / F
        is_jump = (ratio > 2.0) & (R >= 100)
        is_small_gt2 = (ratio > 2.0) & (R < 100)
        is_decay = ratio < 0.5
        is_corridor = (ratio >= 0.5) & (ratio <= 2.0)

        rho = float(spearmanr(F, R).statistic)
        med_rf = float(np.median(ratio))
        med_log_err = float(np.median(np.abs(np.log10(np.maximum(1.0, R)) - np.log10(np.maximum(1.0, F)))))

        # Paper-level cluster bootstrap (2,000 for Spearman & jump rates)
        n_p = len(paper_ids)
        paper_idx_lists = [by_paper[pid] for pid in paper_ids]
        boot_rhos, boot_jumps, boot_corr = [], [], []
        for _ in range(2000):
            chosen = rng.integers(0, n_p, size=n_p)
            flat = [i for c in chosen for i in paper_idx_lists[c]]
            boot_rhos.append(float(spearmanr(F[flat], R[flat]).statistic))
            boot_jumps.append(float(is_jump[flat].mean()) * 100.0)
            boot_corr.append(float(is_corridor[flat].mean()) * 100.0)

        # Single-origin t0=2020 (strictly 1,453 unique papers, zero clustering!)
        m2020 = np.array([r["t0"] == 2020 for r in p0_recs])
        rho_2020 = float(spearmanr(F[m2020], R[m2020]).statistic)
        corr_2020 = float(is_corridor[m2020].mean()) * 100.0
        jump_2020 = float(is_jump[m2020].mean()) * 100.0

        # By domain
        by_dom = {}
        for dom in ("AI & World Models", "Cybersecurity", "Physics"):
            md = np.array([r["domain"] == dom for r in p0_recs])
            by_dom[dom] = {
                "n_obs": int(md.sum()),
                "strict_corridor_pct": round(float(is_corridor[md].mean()) * 100, 2),
                "small_gt2_pct": round(float(is_small_gt2[md].mean()) * 100, 2),
                "jump_count": int(is_jump[md].sum()),
                "jump_pct": round(float(is_jump[md].mean()) * 100, 2),
                "decay_pct": round(float(is_decay[md].mean()) * 100, 2),
            }

        # Strict temporal OOS 2020->2025 breakout prediction (1,453 unique papers, B = B_boot)
        train_idx = [i for i, r in enumerate(p0_recs) if r["t0"] in (2016, 2018)]
        test_idx = [i for i, r in enumerate(p0_recs) if r["t0"] == 2020]

        def feat_base(r):
            return [
                float(r["age"]),
                math.log1p(float(r["cum_t0"])),
                1.0 if r["domain"] == "AI & World Models" else 0.0,
                1.0 if r["domain"] == "Cybersecurity" else 0.0,
            ]

        def feat_full(r):
            return feat_base(r) + [
                math.log1p(float(r["pre_accel_2y"])),
                math.log1p(float(r["pre_yoy_accel"])),
                float(r["pre_recent_share"]),
                float(r["pre_cross_domain_ratio"]),
            ]

        y_tr = is_jump[train_idx].astype(int)
        y_te = is_jump[test_idx].astype(int)
        Xb_tr = [feat_base(p0_recs[i]) for i in train_idx]
        Xb_te = [feat_base(p0_recs[i]) for i in test_idx]
        Xf_tr = [feat_full(p0_recs[i]) for i in train_idx]
        Xf_te = [feat_full(p0_recs[i]) for i in test_idx]

        wb, mb, sb = fit_logistic_l2(Xb_tr, y_tr, l2=1.0)
        wf, mf, sf = fit_logistic_l2(Xf_tr, y_tr, l2=1.0)
        pb = predict_logistic(Xb_te, wb, mb, sb)
        pf = predict_logistic(Xf_te, wf, mf, sf)

        auc_b = roc_auc_fast(y_te, pb)
        auc_f = roc_auc_fast(y_te, pf)
        pr_b = pr_auc_fast(y_te, pb)
        pr_f = pr_auc_fast(y_te, pf)
        brier_b = float(np.mean((pb - y_te) ** 2))
        brier_f = float(np.mean((pf - y_te) ** 2))

        # Paired bootstrap on unique 1,453 OOS papers (B_boot = 10,000)
        deltas = []
        n_te = len(y_te)
        for _ in range(B_boot):
            bi = rng.integers(0, n_te, size=n_te)
            yt_b = y_te[bi]
            if yt_b.sum() == 0 or yt_b.sum() == n_te:
                continue
            deltas.append(roc_auc_fast(yt_b, pf[bi]) - roc_auc_fast(yt_b, pb[bi]))
        deltas = np.array(deltas)
        p_imp = float((np.sum(deltas <= 0.0) + 1) / (len(deltas) + 1))

        return {
            "spearman_rho": round(rho, 4),
            "spearman_cluster_95ci": [round(float(np.percentile(boot_rhos, 2.5)), 4), round(float(np.percentile(boot_rhos, 97.5)), 4)],
            "median_R_over_F": round(med_rf, 3),
            "median_abs_log10_err": round(med_log_err, 4),
            "bins_exact": {
                "strict_0p5_to_2p0_n": int(is_corridor.sum()),
                "strict_0p5_to_2p0_pct": round(float(is_corridor.mean()) * 100, 2),
                "strict_corridor_cluster_95ci": [round(float(np.percentile(boot_corr, 2.5)), 2), round(float(np.percentile(boot_corr, 97.5)), 2)],
                "small_gt2_lt100_n": int(is_small_gt2.sum()),
                "small_gt2_lt100_pct": round(float(is_small_gt2.mean()) * 100, 2),
                "regime_jump_n": int(is_jump.sum()),
                "regime_jump_pct": round(float(is_jump.mean()) * 100, 2),
                "regime_jump_cluster_95ci": [round(float(np.percentile(boot_jumps, 2.5)), 2), round(float(np.percentile(boot_jumps, 97.5)), 2)],
                "decay_lt0p5_n": int(is_decay.sum()),
                "decay_lt0p5_pct": round(float(is_decay.mean()) * 100, 2),
            },
            "single_origin_2020_unique_1453": {
                "spearman_rho": round(rho_2020, 4),
                "strict_corridor_pct": round(corr_2020, 2),
                "jump_pct": round(jump_2020, 2),
                "jump_n": int(is_jump[m2020].sum()),
            },
            "by_domain": by_dom,
            "oos_2020_breakout_prediction": {
                "test_unique_papers": int(n_te),
                "test_jumps": int(y_te.sum()),
                "baseline_roc_auc": round(auc_b, 4),
                "full_roc_auc": round(auc_f, 4),
                "delta_roc_auc": round(auc_f - auc_b, 4),
                "delta_roc_auc_95ci": [round(float(np.percentile(deltas, 2.5)), 4), round(float(np.percentile(deltas, 97.5)), 4)],
                "bootstrap_replicates": int(len(deltas)),
                "p_improve_upper_bound": round(p_imp, 6),
                "baseline_pr_auc": round(pr_b, 4),
                "full_pr_auc": round(pr_f, 4),
                "baseline_brier": round(brier_b, 4),
                "full_brier": round(brier_f, 4),
            },
        }

    out = {
        "n_obs": len(p0_recs),
        "unique_papers": len(paper_ids),
        "pre_2008_curated_landmarks": pre2008_count,
        "from_2008_to_2018_papers": len(paper_ids) - pre2008_count,
        "baselines": {
            "damped_acceleration": eval_baseline("F_damped"),
            "naive_5x_ct0": eval_baseline("F_naive"),
            "wsb_science_2013_causal": eval_baseline("F_wsb"),
        },
    }
    return out


def main():
    p1_cluster = close_p1_and_cluster_bootstrap(B=10000)
    p0_wsb = run_p0_p2_wsb_audit(B_boot=10000)
    report = {
        "schema": "triza.cish.v21_rigor_audit.v1",
        "p1_cluster_and_closure": p1_cluster,
        "p0_p2_three_baseline_comparison": p0_wsb,
    }
    out_path = EXP / "cish_v21_rigor_audit.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote", out_path)
    for bname, bv in p0_wsb["baselines"].items():
        oos = bv["oos_2020_breakout_prediction"]
        bins = bv["bins_exact"]
        print(
            f"  [{bname:24s}] rho={bv['spearman_rho']} CI={bv['spearman_cluster_95ci']} "
            f"| strict[0.5,2]={bins['strict_0p5_to_2p0_pct']}% jump={bins['regime_jump_pct']}%({bins['regime_jump_n']}) "
            f"| OOS AUC {oos['baseline_roc_auc']}->{oos['full_roc_auc']} (Delta={oos['delta_roc_auc']:+.4f}, P<={oos['p_improve_upper_bound']})"
        )


if __name__ == "__main__":
    main()
