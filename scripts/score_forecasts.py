"""
Ingenuity Commons — Prospective World Models Forecast Scorer (CISH Empirical Tracker)
=====================================================================================
Evaluates the sealed 2026-12-25 World Models forecast registry
(atlas/forecasts/world_models_forecast_20261225.json) against live OpenAlex data:
  1. Measures exact surgical empirical R(t) for WM-P01..WM-P08
  2. Tracks CISH Convergence Residual Delta(t) = |R(t) - F(t0, H)| and Jump Flag
  3. Computes exact Brier Score & Log Score once each horizon year H closes (or early-met)
  4. Appends an immutable timestamped snapshot to atlas/forecasts/scoring_log.jsonl
"""

import hashlib
import json
import math
import os
import time
import urllib.parse
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY_PATH = os.path.join(REPO_ROOT, "atlas", "forecasts", "world_models_forecast_20261225.json")
LOG_PATH = os.path.join(REPO_ROOT, "atlas", "forecasts", "scoring_log.jsonl")
HEADERS = {"User-Agent": "IngenuityCommonsAtlas/0.4 (https://triza.cn; mailto:liuwy@zgclab.edu.cn)"}


def oa_get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def count_by_filter(flt):
    url = "https://api.openalex.org/works?filter=" + urllib.parse.quote(flt, safe=":,|>-") + "&per-page=1&select=id"
    return int((oa_get(url).get("meta") or {}).get("count", 0))


def sum_citations(oa_short_ids):
    url = f"https://api.openalex.org/works?filter=openalex:{'|'.join(oa_short_ids)}&per-page=25&select=id,cited_by_count"
    data = oa_get(url)
    per_id = {w["id"].split("/")[-1]: int(w.get("cited_by_count") or 0) for w in data.get("results", [])}
    return sum(per_id.values()), per_id


def main():
    raw_bytes = open(REGISTRY_PATH, "rb").read()
    registry_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    reg = json.loads(raw_bytes.decode("utf-8"))

    now_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    cur_year = int(time.strftime("%Y", time.gmtime()))

    print(f"=== World Models Prospective Forecast Scorer | Eval UTC: {now_utc} ===")
    print(f"Sealed Registry SHA-256: {registry_sha256}\n")

    prop_results = []
    brier_terms = []
    log_terms = []

    for p in reg["propositions"]:
        pid = p["id"]
        mtype = p["metric_type"]
        H = p["horizon_year"]
        p0 = float(p["p0_probability"])
        f_pt = p["cish_predicted_F_t0_H"]["point_estimate"]
        f_hi = p["cish_predicted_F_t0_H"]["interval_80"][1]

        rec = {
            "id": pid,
            "trajectory": p["trajectory"],
            "horizon_year": H,
            "p0_probability": p0,
            "target_threshold": p["target_threshold"],
            "F_t0_H_point": f_pt,
            "status": "resolved" if cur_year > H else "tracking",
        }

        try:
            if mtype == "openalex_filter_count":
                val = count_by_filter(p["openalex_filter"])
                rec["R_t_value"] = val
                rec["baseline_2026"] = p["baseline_2026"]
                rec["met_now"] = val >= p["target_threshold"]
                rec["progress_pct"] = round(100.0 * val / max(1, p["target_threshold"]), 2)
                print(f"  {pid} (H={H}, P0={p0:.2f}): R(t)={val:,} / target {p['target_threshold']:,} ({rec['progress_pct']}%) | 2026_base={p['baseline_2026']} | F_pt={f_pt}")

            elif mtype == "openalex_citation_crossover":
                sum_a, det_a = sum_citations(p["group_a_ids"])
                sum_b, det_b = sum_citations(p["group_b_ids"])
                ratio = round(sum_a / max(1, sum_b), 4)
                rec["group_a_citations"] = sum_a
                rec["group_b_citations"] = sum_b
                rec["R_t_value"] = ratio
                rec["met_now"] = ratio > p["target_threshold"]
                rec["progress_pct"] = round(100.0 * ratio / p["target_threshold"], 2)
                print(f"  {pid} (H={H}, P0={p0:.2f}): JEPA={sum_a:,} vs DreamerV2/V3={sum_b:,} -> R(t)={ratio} vs >{p['target_threshold']} | F_pt={f_pt}")

            elif mtype == "openalex_seed_group_citations":
                tot, det = sum_citations(p["seed_ids"])
                rec["R_t_value"] = tot
                rec["breakdown"] = det
                rec["baseline_2026"] = p["baseline_2026"]
                rec["met_now"] = tot >= p["target_threshold"]
                rec["progress_pct"] = round(100.0 * tot / max(1, p["target_threshold"]), 2)
                print(f"  {pid} (H={H}, P0={p0:.2f}): R(t)={tot:,} / target {p['target_threshold']:,} ({rec['progress_pct']}%) | F_pt={f_pt:,}")

            # CISH convergence residual & jump detector
            r_val = rec.get("R_t_value")
            if isinstance(r_val, (int, float)):
                rec["cish_delta_abs"] = round(abs(r_val - f_pt), 4)
                rec["cish_jump_flag"] = bool(r_val > 1.5 * f_hi)

            # Exact Brier & Log Score once horizon has elapsed
            if cur_year > H:
                y = 1.0 if rec.get("met_now") else 0.0
                brier = round((p0 - y) ** 2, 4)
                log_s = round(-(y * math.log(max(1e-6, p0)) + (1 - y) * math.log(max(1e-6, 1 - p0))), 4)
                rec["outcome_y"] = y
                rec["brier_score"] = brier
                rec["log_loss"] = log_s
                brier_terms.append(brier)
                log_terms.append(log_s)

        except Exception as e:
            rec["error"] = str(e)
            print(f"  {pid}: [WARN] {e}")

        prop_results.append(rec)
        time.sleep(0.15)

    snapshot = {
        "eval_timestamp_utc": now_utc,
        "eval_year": cur_year,
        "registry_file": "atlas/forecasts/world_models_forecast_20261225.json",
        "registry_sha256": registry_sha256,
        "resolved_count": len(brier_terms),
        "mean_brier_score": round(sum(brier_terms) / len(brier_terms), 4) if brier_terms else None,
        "mean_log_loss": round(sum(log_terms) / len(log_terms), 4) if log_terms else None,
        "propositions": prop_results,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(snapshot, ensure_ascii=False) + "\n")
    print(f"\nAppended immutable scoring snapshot -> {LOG_PATH}")


if __name__ == "__main__":
    main()
