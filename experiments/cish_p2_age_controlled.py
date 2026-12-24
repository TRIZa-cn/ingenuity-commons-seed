"""
CISH P2 Rigorous Confounder Control:
Tests whether pre-t0 Regime-Jump precursors survive strict control for:
  1. Paper Age strata: Young (age 2-3), Mid (age 4-6), Mature Sleeping Beauties (age >= 7)
  2. Within-domain strata: AI & World Models, Cybersecurity, Physics separately
  3. Out-of-sample Temporal Split: train logistic precursor model strictly on t0 in {2016, 2018},
     predict Regime Jumps on completely unseen future origin t0 = 2020 (H = 2025) — comparing
     Age+Domain+Cum baseline vs +Pre-Origin Dynamics (exact ROC-AUC, PR-AUC, Brier Score, Delta-AUC)!
"""

import json
import math
import os
import random
import statistics

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2")
RECS = json.load(open(os.path.join(OUT_DIR, "p0_all_records.json"), "r", encoding="utf-8"))


def roc_auc(y, s):
    pairs = sorted(zip(s, y), key=lambda x: x[0], reverse=True)
    pos, neg = sum(y), len(y) - sum(y)
    if pos == 0 or neg == 0:
        return None
    tp = fp = ptp = pfp = 0
    auc = 0.0
    i = 0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            if pairs[j][1] == 1:
                tp += 1
            else:
                fp += 1
            j += 1
        auc += (fp - pfp) * (tp + ptp) / 2.0
        pfp, ptp = fp, tp
        i = j
    return auc / (pos * neg)


def pr_auc(y, s):
    pairs = sorted(zip(s, y), key=lambda x: x[0], reverse=True)
    pos = sum(y)
    if pos == 0:
        return None
    tp = 0
    ap = 0.0
    for idx, (_sc, lbl) in enumerate(pairs, 1):
        if lbl == 1:
            tp += 1
            ap += tp / idx
    return ap / pos


def fit_logistic(X, y, lr=0.1, steps=600, l2=0.02):
    d = len(X[0])
    w = [0.0] * d
    b = 0.0
    n = len(X)
    for _ in range(steps):
        gw = [0.0] * d
        gb = 0.0
        for xi, yi in zip(X, y):
            z = max(-20.0, min(20.0, sum(wj * xj for wj, xj in zip(w, xi)) + b))
            p = 1.0 / (1.0 + math.exp(-z))
            err = p - yi
            gb += err
            for j in range(d):
                gw[j] += err * xi[j]
        b -= lr * gb / n
        for j in range(d):
            w[j] -= lr * (gw[j] / n + l2 * w[j])
    return w, b


def pred_logistic(X, w, b):
    out = []
    for xi in X:
        z = max(-20.0, min(20.0, sum(wj * xj for wj, xj in zip(w, xi)) + b))
        out.append(1.0 / (1.0 + math.exp(-z)))
    return out


def brier(y, p):
    return sum((pi - yi) ** 2 for yi, pi in zip(y, p)) / max(1, len(y))


def main():
    res = {"by_age_stratum": {}, "by_domain": {}, "temporal_oos_2020": {}}

    # 1. Age-stratified test
    strata = [
        ("age_2_to_3_young", [r for r in RECS if 2 <= r["age"] <= 3]),
        ("age_4_to_6_mid", [r for r in RECS if 4 <= r["age"] <= 6]),
        ("age_ge_7_mature_sleeping_beauty", [r for r in RECS if r["age"] >= 7]),
    ]
    print("=== P2 AGE-STRATIFIED CONFOUNDER CONTROL ===")
    for name, sub in strata:
        y = [r["is_jump"] for r in sub]
        auc_yoy = roc_auc(y, [r["pre_yoy_accel"] for r in sub])
        auc_2y = roc_auc(y, [r["pre_accel_2y"] for r in sub])
        auc_shr = roc_auc(y, [r["pre_recent_share"] for r in sub])
        auc_br = roc_auc(y, [r["pre_cross_domain_ratio"] for r in sub])
        res["by_age_stratum"][name] = {
            "n": len(sub),
            "jumps": sum(y),
            "jump_rate_pct": round(100.0 * sum(y) / max(1, len(sub)), 1),
            "auc_yoy_accel": round(auc_yoy, 4) if auc_yoy is not None else None,
            "auc_2y_accel": round(auc_2y, 4) if auc_2y is not None else None,
            "auc_recent_share": round(auc_shr, 4) if auc_shr is not None else None,
            "auc_cross_bridge": round(auc_br, 4) if auc_br is not None else None,
        }
        print(f"  {name:32s}: n={len(sub):4d}, jumps={sum(y):3d} ({res['by_age_stratum'][name]['jump_rate_pct']:4.1f}%) | YoY_AUC={res['by_age_stratum'][name]['auc_yoy_accel']} | 2Y_AUC={res['by_age_stratum'][name]['auc_2y_accel']} | Share_AUC={res['by_age_stratum'][name]['auc_recent_share']} | Bridge_AUC={res['by_age_stratum'][name]['auc_cross_bridge']}")

    # 2. Within-domain control
    print("\n=== P2 WITHIN-DOMAIN PRECURSOR STABILITY ===")
    for d in ("AI & World Models", "Cybersecurity", "Physics"):
        sub = [r for r in RECS if r["domain"] == d]
        y = [r["is_jump"] for r in sub]
        auc_yoy = roc_auc(y, [r["pre_yoy_accel"] for r in sub])
        auc_2y = roc_auc(y, [r["pre_accel_2y"] for r in sub])
        auc_shr = roc_auc(y, [r["pre_recent_share"] for r in sub])
        res["by_domain"][d] = {
            "n": len(sub),
            "jumps": sum(y),
            "auc_yoy_accel": round(auc_yoy, 4) if auc_yoy is not None else None,
            "auc_2y_accel": round(auc_2y, 4) if auc_2y is not None else None,
            "auc_recent_share": round(auc_shr, 4) if auc_shr is not None else None,
        }
        print(f"  {d:20s}: n={len(sub):4d}, jumps={sum(y):3d} | YoY_AUC={res['by_domain'][d]['auc_yoy_accel']} | 2Y_AUC={res['by_domain'][d]['auc_2y_accel']} | Share_AUC={res['by_domain'][d]['auc_recent_share']}")

    # 3. Strict Temporal Out-of-Sample (Train t0 in {2016, 2018} -> Test on UNSEEN t0 = 2020 -> H=2025)
    train = [r for r in RECS if r["t0"] in (2016, 2018)]
    test = [r for r in RECS if r["t0"] == 2020]

    def feat_base(r):
        return [
            math.log(1.0 + r["age"]),
            math.log10(1.0 + r["cum_t0"]),
            1.0 if r["domain"] == "AI & World Models" else 0.0,
            1.0 if r["domain"] == "Cybersecurity" else 0.0,
        ]

    def feat_full(r):
        return feat_base(r) + [
            math.log(max(0.1, r["pre_yoy_accel"])),
            math.log(max(0.1, r["pre_accel_2y"])),
            r["pre_recent_share"],
            r["pre_cross_domain_ratio"],
        ]

    def standardize(X_tr, X_te):
        d = len(X_tr[0])
        mus = [statistics.mean(row[j] for row in X_tr) for j in range(d)]
        sds = [statistics.pstdev(row[j] for row in X_tr) or 1.0 for j in range(d)]
        tr_s = [[(row[j] - mus[j]) / sds[j] for j in range(d)] for row in X_tr]
        te_s = [[(row[j] - mus[j]) / sds[j] for j in range(d)] for row in X_te]
        return tr_s, te_s

    y_tr = [r["is_jump"] for r in train]
    y_te = [r["is_jump"] for r in test]

    Xb_tr, Xb_te = standardize([feat_base(r) for r in train], [feat_base(r) for r in test])
    Xf_tr, Xf_te = standardize([feat_full(r) for r in train], [feat_full(r) for r in test])

    wb, bb = fit_logistic(Xb_tr, y_tr)
    wf, bf = fit_logistic(Xf_tr, y_tr)
    pb = pred_logistic(Xb_te, wb, bb)
    pf = pred_logistic(Xf_te, wf, bf)

    auc_b, pr_b, br_b = roc_auc(y_te, pb), pr_auc(y_te, pb), brier(y_te, pb)
    auc_f, pr_f, br_f = roc_auc(y_te, pf), pr_auc(y_te, pf), brier(y_te, pf)

    # Bootstrap 95% CI on Delta-AUC (Full - Base) on unseen t0=2020 test set
    rng = random.Random(20261225)
    deltas = []
    nt = len(y_te)
    for _ in range(2000):
        idx = [rng.randrange(nt) for _ in range(nt)]
        ys = [y_te[i] for i in idx]
        if sum(ys) == 0 or sum(ys) == nt:
            continue
        ab = roc_auc(ys, [pb[i] for i in idx])
        af = roc_auc(ys, [pf[i] for i in idx])
        if ab is not None and af is not None:
            deltas.append(af - ab)
    deltas.sort()
    ci_lo, ci_hi = deltas[int(0.025 * len(deltas))], deltas[int(0.975 * len(deltas))]
    p_improve = (sum(1 for d in deltas if d <= 0) + 1) / (len(deltas) + 1)

    res["temporal_oos_2020"] = {
        "train_n": len(train),
        "test_n": len(test),
        "test_jumps": sum(y_te),
        "baseline_age_domain_cum": {"roc_auc": round(auc_b, 4), "pr_auc": round(pr_b, 4), "brier": round(br_b, 4)},
        "full_with_precursors": {"roc_auc": round(auc_f, 4), "pr_auc": round(pr_f, 4), "brier": round(br_f, 4)},
        "delta_roc_auc": round(auc_f - auc_b, 4),
        "delta_roc_auc_95ci": [round(ci_lo, 4), round(ci_hi, 4)],
        "bootstrap_p_improve": round(p_improve, 4),
        "delta_brier": round(br_f - br_b, 4),
    }

    print("\n=== P2 STRICT TEMPORAL OUT-OF-SAMPLE TEST (Train 2016+2018 -> Unseen Test 2020->2025) ===")
    print("  Baseline (Age + Domain + Cum) :", res["temporal_oos_2020"]["baseline_age_domain_cum"])
    print("  Full (+Pre-t0 Dynamics+Bridge):", res["temporal_oos_2020"]["full_with_precursors"])
    print(f"  Delta ROC-AUC = {res['temporal_oos_2020']['delta_roc_auc']:+.4f} (95% CI [{ci_lo:+.4f}, {ci_hi:+.4f}], p={p_improve:.4f}) | Delta Brier = {res['temporal_oos_2020']['delta_brier']:+.4f}")

    with open(os.path.join(OUT_DIR, "p2_confounder_control.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
