#!/usr/bin/env python3
"""
TIC v2.2 (r6) Strict Paper-Disjoint (n = 302 unseen papers) vs Temporal Hold-Out (n = 1,453)
Breakout Evaluation across all 3 Zero-Leakage (pre-t0) 5-Year Baselines (B = 10,000 bootstraps).
"""
import json
import math
import sys
import time
from pathlib import Path
import numpy as np

REPO = Path(r"c:\code\triza-cn\ingenuity-commons-seed")
EXP = REPO / "experiments" / "cish_p0_p1_p2"
sys.path.insert(0, str(REPO / "experiments"))
import cish_p0_wsb_and_cluster_audit as mod


def main():
    t_start = time.time()
    p0_recs = json.loads((EXP / "p0_all_records.json").read_text(encoding="utf-8"))
    long_raw = json.loads((EXP / "p0_longitudinal_works.json").read_text(encoding="utf-8"))
    works_map = {}
    for w in long_raw.get("works", []):
        wid = str(w.get("id", "")).split("/")[-1]
        cby = {int(x["year"]): int(x["cited_by_count"]) for x in (w.get("counts_by_year") or []) if "year" in x}
        works_map[wid] = {"pub_year": int(w.get("publication_year") or 2010), "cby": cby}

    for r in p0_recs:
        wid = r["openalex_id"]
        t0 = int(r["t0"])
        pub_yr = int(r["pub_year"])
        r["F_damped"] = float(r["F_pred_5y"])
        r["F_naive"] = max(5.0, 5.0 * float(r["c_t0"]))
        wi = works_map.get(wid)
        r["F_wsb"] = round(mod.fit_wsb_causal_5y(wi["cby"], pub_yr, t0), 2) if wi else r["F_naive"]
    print(f"[INFO] Fitted baselines in {time.time()-t_start:.1f}s", flush=True)

    train_idx = [i for i, r in enumerate(p0_recs) if r["t0"] in (2016, 2018)]
    train_ids = set(p0_recs[i]["openalex_id"] for i in train_idx)
    test_all_idx = [i for i, r in enumerate(p0_recs) if r["t0"] == 2020]
    test_unseen_idx = [i for i in test_all_idx if p0_recs[i]["openalex_id"] not in train_ids]
    test_overlap_idx = [i for i in test_all_idx if p0_recs[i]["openalex_id"] in train_ids]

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

    out = {
        "schema": "triza.tic.v22_paper_disjoint_302_oos.v1",
        "bootstrap_replicates": 10000,
        "train_obs_2016_2018": len(train_idx),
        "train_unique_papers": len(train_ids),
        "test_temporal_all_2020": len(test_all_idx),
        "test_overlapping_papers": len(test_overlap_idx),
        "test_paper_disjoint_unseen": len(test_unseen_idx),
        "baselines": {},
    }
    rng = np.random.default_rng(20261225)
    for name, key in [("damped_acceleration", "F_damped"), ("naive_5x_ct0", "F_naive"), ("wsb_science_2013", "F_wsb")]:
        F = np.array([r[key] for r in p0_recs], dtype=float)
        R = np.array([r["R_realized_5y"] for r in p0_recs], dtype=float)
        is_jump = ((R / F) > 2.0) & (R >= 100)
        y_tr = is_jump[train_idx].astype(int)
        wb, mb, sb = mod.fit_logistic_l2([feat_base(p0_recs[i]) for i in train_idx], y_tr, l2=1.0)
        wf, mf, sf = mod.fit_logistic_l2([feat_full(p0_recs[i]) for i in train_idx], y_tr, l2=1.0)
        res_b = {}
        for sub_name, idxs in [("all_1453", test_all_idx), ("unseen_302", test_unseen_idx), ("overlap_1151", test_overlap_idx)]:
            y_te = is_jump[idxs].astype(int)
            pb = mod.predict_logistic([feat_base(p0_recs[i]) for i in idxs], wb, mb, sb)
            pf = mod.predict_logistic([feat_full(p0_recs[i]) for i in idxs], wf, mf, sf)
            ab, af = mod.roc_auc_fast(y_te, pb), mod.roc_auc_fast(y_te, pf)
            prb, prf = mod.pr_auc_fast(y_te, pb), mod.pr_auc_fast(y_te, pf)
            brb, brf = float(np.mean((pb - y_te) ** 2)), float(np.mean((pf - y_te) ** 2))
            deltas = []
            nt = len(y_te)
            B = 10000
            for _ in range(B):
                bi = rng.integers(0, nt, size=nt)
                yb = y_te[bi]
                if yb.sum() == 0 or yb.sum() == nt:
                    continue
                deltas.append(mod.roc_auc_fast(yb, pf[bi]) - mod.roc_auc_fast(yb, pb[bi]))
            deltas = np.array(deltas)
            p_imp = float((np.sum(deltas <= 0.0) + 1) / (len(deltas) + 1))
            ci = [round(float(np.percentile(deltas, 2.5)), 4), round(float(np.percentile(deltas, 97.5)), 4)]
            res_b[sub_name] = {
                "n": nt,
                "jumps": int(y_te.sum()),
                "base_roc_auc": round(ab, 4),
                "full_roc_auc": round(af, 4),
                "delta_roc_auc": round(af - ab, 4),
                "delta_95ci": ci,
                "p_upper": round(p_imp, 6),
                "base_pr_auc": round(prb, 4),
                "full_pr_auc": round(prf, 4),
                "base_brier": round(brb, 4),
                "full_brier": round(brf, 4),
            }
            print(f"{name:20s} | {sub_name:12s} | n={nt:4d} jumps={int(y_te.sum()):3d} | AUC {ab:.4f}->{af:.4f} (d={af-ab:+.4f}, CI={ci}, P<={p_imp:.4f}) | PR {prb:.3f}->{prf:.3f}", flush=True)
        out["baselines"][name] = res_b

    out_path = Path(r"C:\Users\liu_w\.gemini\antigravity\brain\749f64d2-0267-4ddb-b5b4-900d37023467\scratch\cish_v22_paper_disjoint_302_oos.json")
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"DONE in {time.time()-t_start:.1f}s -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
