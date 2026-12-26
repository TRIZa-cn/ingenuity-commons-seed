"""
CISH v2.2 Rigorous Justification & Ablation Study for F_damped
===============================================================
Addresses reviewer scrutiny of our closed-form causal 5-year baseline F_damped:
1. Head-to-head benchmark of 8 strictly causal 5-year forecasting models on N=3,484
   paper-origin observations (1,453 unique papers, 2016-2025):
   - Naive-1y: 5 * c(t0)
   - Naive-2y-Avg: 5 * 0.5*(c(t0) + c(t0-1))
   - Pure-Decay (0.85^(k-1), zero acceleration)
   - Unclamped-Linear-Trend (2y slope, no damping/clamping)
   - Holt-Undamped (classic Holt's double exponential smoothing, alpha=0.6, beta=0.3)
   - Holt-Damped (Gardner-McKenzie damped Holt, alpha=0.6, beta=0.3, phi=0.80)
   - Causal-WSB (Wang-Song-Barabasi Science 2013 fitted strictly pre-t0)
   - F_damped (our closed-form damped-acceleration baseline)
2. Evaluates accuracy (Spearman rho, MAE_log10, RMSLE, MdAPE, strict [0.5F, 2F]),
   calibration (median R/F -> ideal 1.00), runtime speed, and OOS 2020->2025 breakout AUC.
3. 27-point hyperparameter sensitivity grid around F_damped to prove non-fragility / zero cherry-picking.

Output:
  experiments/cish_p0_p1_p2/cish_v22_fdamped_ablation.json
"""

import json
import math
import sys
import time
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import erf
from scipy.stats import spearmanr

REPO = Path(__file__).resolve().parent.parent
EXP = REPO / "experiments" / "cish_p0_p1_p2"
sys.path.insert(0, str(REPO / "experiments"))
from cish_p0_wsb_and_cluster_audit import fit_wsb_causal_5y


def fit_logit_l2(X, y, l2=1.0):
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd < 1e-8] = 1.0
    Xs = (X - mu) / sd
    Xa = np.column_stack([np.ones(len(Xs)), Xs])

    def loss_grad(w):
        z = np.clip(Xa @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-z))
        nll = -np.mean(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))
        reg = 0.5 * l2 * np.sum(w[1:] ** 2) / len(y)
        g = (Xa.T @ (p - y)) / len(y)
        g[1:] += l2 * w[1:] / len(y)
        return nll + reg, g

    res = minimize(loss_grad, np.zeros(Xa.shape[1]), jac=True, method="BFGS")
    return res.x, mu, sd


def pred_logit(X, w, mu, sd):
    Xs = (X - mu) / sd
    Xa = np.column_stack([np.ones(len(Xs)), Xs])
    return 1.0 / (1.0 + np.exp(-np.clip(Xa @ w, -30, 30)))


def roc_auc_fast(y, s):
    y = np.asarray(y, dtype=int)
    s = np.asarray(s, dtype=float)
    pos = s[y == 1]
    neg = s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    order = np.argsort(s)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    if np.any(cnt > 1):
        for val_idx in np.where(cnt > 1)[0]:
            m = inv == val_idx
            ranks[m] = ranks[m].mean()
    sum_pos = ranks[y == 1].sum()
    n1, n0 = len(pos), len(neg)
    return float((sum_pos - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def f_damped_param(c0, c1, c2, w_cur=0.6, damp_k=0.45, decay=0.75, clip_lo=-0.25, clip_hi=0.35):
    v0 = max(1.0, w_cur * c0 + (1.0 - w_cur) * c1)
    raw_accel = (c0 - c2) / max(4.0, 0.5 * (c1 + c2))
    damped_g = max(clip_lo, min(clip_hi, damp_k * raw_accel))
    f = sum(v0 * ((1.0 + damped_g * (decay ** k)) ** k) for k in range(1, 6))
    return max(5.0, float(f))


def holt_forecast(series_upto_t0, alpha=0.6, beta=0.3, phi=1.0):
    if not series_upto_t0:
        return 5.0
    if len(series_upto_t0) == 1:
        return max(5.0, 5.0 * float(series_upto_t0[0]))
    L = float(series_upto_t0[0])
    T = float(series_upto_t0[1] - series_upto_t0[0])
    for y in series_upto_t0[1:]:
        L_prev = L
        L = alpha * float(y) + (1.0 - alpha) * (L_prev + phi * T)
        T = beta * (L - L_prev) + (1.0 - beta) * phi * T
    tot = 0.0
    phi_pow = 0.0
    for k in range(1, 6):
        phi_pow += phi ** k
        tot += max(0.0, L + phi_pow * T)
    return max(5.0, float(tot))


def main():
    recs = json.loads((EXP / "p0_all_records.json").read_text(encoding="utf-8"))
    long_raw = json.loads((EXP / "p0_longitudinal_works.json").read_text(encoding="utf-8"))
    v21_rigor = json.loads((EXP / "cish_v21_rigor_audit.json").read_text(encoding="utf-8"))

    # Map openalex_id -> annual citation dict {year: count}
    works_by_id = {}
    for w in long_raw.get("works", []):
        wid = str(w.get("id", "")).split("/")[-1]
        cby = {int(x["year"]): int(x["cited_by_count"]) for x in (w.get("counts_by_year") or [])}
        works_by_id[wid] = {"pub_year": int(w.get("publication_year") or 2010), "cby": cby}

    # Also build causal WSB lookup from v21_rigor if needed, or recompute exact fast WSB
    # Let's check if per-record WSB is cached or recompute cleanly (takes ~3.5s)
    def norm_cdf(x):
        return 0.5 * (1.0 + erf(x / math.sqrt(2.0)))

    def fit_wsb_causal(t_arr, c_cum):
        t_arr = np.asarray(t_arr, dtype=float)
        c_cum = np.asarray(c_cum, dtype=float)
        log_obs = np.log1p(c_cum)
        m = 30.0
        log_t = np.log(np.maximum(t_arr, 0.5))

        def obj(theta):
            lam, mu, log_sig = theta
            sig = math.exp(log_sig)
            phi = 0.5 * (1.0 + erf((log_t - mu) / (sig * math.sqrt(2.0))))
            pred = m * (np.exp(np.clip(lam * phi, 0.0, 20.0)) - 1.0)
            mse = np.mean((np.log1p(np.maximum(pred, 0.0)) - log_obs) ** 2)
            reg = 0.02 * ((mu - 1.5) ** 2 + (log_sig - 0.0) ** 2) + 0.002 * (lam ** 2)
            return float(mse + reg)

        res = minimize(
            obj,
            x0=np.array([1.2, 1.5, 0.0]),
            bounds=[(0.01, 12.0), (-2.0, 6.0), (-2.0, 2.5)],
            method="L-BFGS-B",
        )
        return res.x

    # Prepare model predictions + timing
    R = np.array([float(r["R_realized_5y"]) for r in recs])
    t0_arr = np.array([int(r["t0"]) for r in recs])
    c0 = np.array([float(r["c_t0"]) for r in recs])
    c1 = np.array([float(r["c_t0_1"]) for r in recs])
    c2 = np.array([float(r["c_t0_2"]) for r in recs])
    age = np.array([float(r["age"]) for r in recs])
    cum_t0 = np.array([float(r["cum_t0"]) for r in recs])

    # Pre-extract annual histories strictly <= t0
    histories = []
    wsb_inputs = []
    for r in recs:
        wid = str(r["openalex_id"]).split("/")[-1]
        w = works_by_id.get(wid)
        t0 = int(r["t0"])
        py = int(r["pub_year"])
        if w:
            cby = w["cby"]
            start_y = max(py, 2012)
            seq = [cby.get(y, 0) for y in range(start_y, t0 + 1)]
            # Cumulative trajectory for WSB
            yrs = list(range(start_y, t0 + 1))
            ts = [max(1, y - py + 1) for y in yrs]
            # Anchor pre-2012 cum citations if any
            c_post = sum(cby.get(y, 0) for y in yrs)
            base_pre = max(0.0, float(r["cum_t0"]) - c_post)
            cums = []
            run = base_pre
            for y in yrs:
                run += cby.get(y, 0)
                cums.append(run)
        else:
            seq = [r["c_t0_2"], r["c_t0_1"], r["c_t0"]]
            ts = [max(1, int(r["age"]) - 2), max(1, int(r["age"]) - 1), max(1, int(r["age"]))]
            cums = [max(1.0, r["cum_t0"] - r["c_t0"] - r["c_t0_1"]), max(1.0, r["cum_t0"] - r["c_t0"]), float(r["cum_t0"])]
        histories.append(seq)
        wsb_inputs.append((ts, cums, max(1, t0 - py + 1)))

    models = {}
    timings_ms = {}

    # 1. Naive-1y
    t_s = time.perf_counter()
    models["Naive-1y (5*c_t0)"] = np.maximum(5.0, 5.0 * c0)
    timings_ms["Naive-1y (5*c_t0)"] = round((time.perf_counter() - t_s) * 1000, 3)

    # 2. Naive-2y-Avg
    t_s = time.perf_counter()
    models["Naive-2y-Avg"] = np.maximum(5.0, 5.0 * 0.5 * (c0 + c1))
    timings_ms["Naive-2y-Avg"] = round((time.perf_counter() - t_s) * 1000, 3)

    # 3. Pure-Decay (0.85^(k-1), zero accel)
    t_s = time.perf_counter()
    decay_sum = sum(0.85 ** (k - 1) for k in range(1, 6))
    models["Pure-Decay (0.85^k, no accel)"] = np.maximum(5.0, np.maximum(1.0, 0.5 * (c0 + c1)) * decay_sum)
    timings_ms["Pure-Decay (0.85^k, no accel)"] = round((time.perf_counter() - t_s) * 1000, 3)

    # 4. Unclamped Linear Trend
    t_s = time.perf_counter()
    slope = (c0 - c2) / 2.0
    lin = np.zeros(len(recs))
    for k in range(1, 6):
        lin += np.maximum(0.0, c0 + k * slope)
    models["Unclamped-Linear-Trend"] = np.maximum(5.0, lin)
    timings_ms["Unclamped-Linear-Trend"] = round((time.perf_counter() - t_s) * 1000, 3)

    # 5. Holt Undamped (alpha=0.6, beta=0.3, phi=1.0)
    t_s = time.perf_counter()
    models["Holt-Linear (undamped)"] = np.array([holt_forecast(seq, 0.6, 0.3, 1.0) for seq in histories])
    timings_ms["Holt-Linear (undamped)"] = round((time.perf_counter() - t_s) * 1000, 3)

    # 6. Holt Damped (Gardner-McKenzie, alpha=0.6, beta=0.3, phi=0.80)
    t_s = time.perf_counter()
    models["Holt-Damped (phi=0.80)"] = np.array([holt_forecast(seq, 0.6, 0.3, 0.80) for seq in histories])
    timings_ms["Holt-Damped (phi=0.80)"] = round((time.perf_counter() - t_s) * 1000, 3)

    # 7. F_damped (exact archived 1-decimal F_pred_5y from main manuscript + unrounded verification)
    t_s = time.perf_counter()
    f_damped_unrounded = np.array([f_damped_param(a, b, c) for a, b, c in zip(c0, c1, c2)])
    timings_ms["F_damped (ours, closed-form)"] = round((time.perf_counter() - t_s) * 1000, 3)
    stored_F = np.array([float(r["F_pred_5y"]) for r in recs])
    models["F_damped (ours, closed-form)"] = stored_F
    max_diff_stored = float(np.max(np.abs(f_damped_unrounded - stored_F)))

    # 8. Causal WSB (exact main-manuscript fit_wsb_causal_5y — unified with Table 2!)
    t_s = time.perf_counter()
    wsb_preds = []
    for r in recs:
        wid = str(r["openalex_id"]).split("/")[-1]
        w = works_by_id.get(wid)
        cby = w["cby"] if w else {int(r["t0"]): int(r["c_t0"]), int(r["t0"]) - 1: int(r["c_t0_1"]), int(r["t0"]) - 2: int(r["c_t0_2"])}
        wsb_preds.append(fit_wsb_causal_5y(cby, int(r["pub_year"]), int(r["t0"])))
    models["Causal-WSB (Science 2013, main)"] = np.array(wsb_preds)
    timings_ms["Causal-WSB (Science 2013, main)"] = round((time.perf_counter() - t_s) * 1000, 3)

    # Features for OOS 2020->2025 breakout test
    doms = sorted({r["domain"] for r in recs})
    X_ctrl = np.column_stack([
        age,
        np.log1p(cum_t0),
        np.array([1.0 if r["domain"] == doms[0] else 0.0 for r in recs]),
        np.array([1.0 if r["domain"] == doms[1] else 0.0 for r in recs]),
    ])
    X_prec = np.column_stack([
        X_ctrl,
        np.log1p((c0 + 1.0) / (c2 + 1.0)),
        np.log1p((c0 + 1.0) / (c1 + 1.0)),
        (c0 + c1) / np.maximum(cum_t0, 1.0),
        np.array([float(r.get("pre_cross_domain_ratio") or 0.0) for r in recs]),
    ])
    tr_mask = t0_arr < 2020
    te_mask = t0_arr == 2020

    def evaluate_model(F_vec):
        ratio = R / np.maximum(F_vec, 1e-6)
        log10_err = np.abs(np.log10(np.maximum(R, 1.0) / np.maximum(F_vec, 1.0)))
        rmsle = float(np.sqrt(np.mean((np.log1p(R) - np.log1p(F_vec)) ** 2)))
        mdape = float(np.median(np.abs(R - F_vec) / np.maximum(R, 1.0)) * 100.0)
        rho = float(spearmanr(F_vec, R).statistic)
        strict_band = float(np.mean((ratio >= 0.5) & (ratio <= 2.0)) * 100.0)
        jump_mask = (R > 2.0 * F_vec) & (R >= 100.0)
        small_mask = (R > 2.0 * F_vec) & (R < 100.0)
        decay_mask = R < 0.5 * F_vec
        # OOS breakout AUC
        y = jump_mask.astype(int)
        if y[tr_mask].sum() >= 5 and y[te_mask].sum() >= 5:
            w0, m0, s0 = fit_logit_l2(X_ctrl[tr_mask], y[tr_mask])
            w1, m1, s1 = fit_logit_l2(X_prec[tr_mask], y[tr_mask])
            auc0 = roc_auc_fast(y[te_mask], pred_logit(X_ctrl[te_mask], w0, m0, s0))
            auc1 = roc_auc_fast(y[te_mask], pred_logit(X_prec[te_mask], w1, m1, s1))
        else:
            auc0, auc1 = float("nan"), float("nan")
        return {
            "spearman_rho": round(rho, 4),
            "mae_log10": round(float(np.mean(log10_err)), 4),
            "rmsle": round(rmsle, 4),
            "mdape_pct": round(mdape, 2),
            "median_R_over_F": round(float(np.median(ratio)), 4),
            "strict_2x_corridor_pct": round(strict_band, 2),
            "jump_pct": round(float(np.mean(jump_mask) * 100.0), 2),
            "jump_n": int(jump_mask.sum()),
            "small_exceed_pct": round(float(np.mean(small_mask) * 100.0), 2),
            "decay_pct": round(float(np.mean(decay_mask) * 100.0), 2),
            "oos_2020_base_auc": round(auc0, 4),
            "oos_2020_prec_auc": round(auc1, 4),
            "oos_delta_auc": round(auc1 - auc0, 4),
        }

    benchmark = {}
    for name, F_vec in models.items():
        m = evaluate_model(F_vec)
        m["runtime_ms_3484_obs"] = timings_ms[name]
        benchmark[name] = m

    # 27-point hyperparameter sensitivity grid around F_damped
    grid_rows = []
    for w_cur in (0.5, 0.6, 0.7):
        for damp_k in (0.35, 0.45, 0.55):
            for decay in (0.65, 0.75, 0.85):
                Fv = np.array([f_damped_param(a, b, c, w_cur=w_cur, damp_k=damp_k, decay=decay) for a, b, c in zip(c0, c1, c2)])
                ev = evaluate_model(Fv)
                ev["params"] = {"w_cur": w_cur, "damp_k": damp_k, "decay": decay}
                grid_rows.append(ev)

    rhos = [g["spearman_rho"] for g in grid_rows]
    maes = [g["mae_log10"] for g in grid_rows]
    corrs = [g["strict_2x_corridor_pct"] for g in grid_rows]
    aucs = [g["oos_2020_prec_auc"] for g in grid_rows]
    meds = [g["median_R_over_F"] for g in grid_rows]

    out = {
        "schema": "triza.cish.v22_fdamped_ablation.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_observations": len(recs),
        "n_unique_papers": len({r["openalex_id"] for r in recs}),
        "max_abs_diff_vs_stored_F_pred_5y": round(max_diff_stored, 6),
        "eight_model_causal_benchmark": benchmark,
        "sensitivity_grid_27_summary": {
            "n_configs": len(grid_rows),
            "spearman_rho_range": [min(rhos), max(rhos)],
            "mae_log10_range": [min(maes), max(maes)],
            "strict_2x_corridor_pct_range": [min(corrs), max(corrs)],
            "median_R_over_F_range": [min(meds), max(meds)],
            "oos_2020_prec_auc_range": [min(aucs), max(aucs)],
        },
        "sensitivity_grid_27_configs": grid_rows,
    }
    out_path = EXP / "cish_v22_fdamped_ablation.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== 8-MODEL STRICTLY CAUSAL 5-YEAR FORECASTING BENCHMARK (N=3,484) ===")
    print(f"{'Model':32s} | {'rho':6s} | {'MAE_lg':6s} | {'MdAPE':6s} | {'MedR/F':6s} | {'[0.5,2]':7s} | {'Jump%':6s} | {'OOS AUC':15s} | {'ms':7s}")
    print("-" * 116)
    for name, m in benchmark.items():
        print(
            f"{name:32s} | {m['spearman_rho']:.4f} | {m['mae_log10']:.4f} | {m['mdape_pct']:5.1f}% | "
            f"{m['median_R_over_F']:.4f} | {m['strict_2x_corridor_pct']:6.2f}% | {m['jump_pct']:5.2f}% | "
            f"{m['oos_2020_base_auc']:.3f}->{m['oos_2020_prec_auc']:.3f} ({m['oos_delta_auc']:+.3f}) | {m['runtime_ms_3484_obs']:7.2f}"
        )
    print("\n=== 27-POINT HYPERPARAMETER SENSITIVITY AROUND F_damped ===")
    print(json.dumps(out["sensitivity_grid_27_summary"], indent=2))
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
