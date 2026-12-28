#!/usr/bin/env python3
"""
Reusable single-round overnight runner for CISH v2.2 P1 scale-up + TIC Atlas expansion.
Never touches the frozen v2.1 150-edge blind gold-standard validation kit.
"""
import argparse
import json
import math
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
P1_JSON = REPO / "experiments" / "cish_p0_p1_p2" / "p1_cross_ecosystem_results.json"
LOG_JSONL = REPO / "experiments" / "cish_p0_p1_p2" / "overnight_20261226_log.jsonl"
HIST_JSONL = REPO / "atlas" / "crawl_history.jsonl"


def quick_cluster_p(papers, edges, B=2000, seed=20261226):
    by_tid = defaultdict(list)
    for e in edges:
        by_tid[e["target_id"]].append(e)
    rows = []
    for p in papers:
        es = by_tid.get(p["paper_id"], [])
        if not es:
            continue
        rows.append((p["ecosystem"], p["regime"], sum(1 for e in es if e["hollow_citation"]), len(es)))

    rng = np.random.default_rng(seed)

    def test_pair(ga, gb):
        if len(ga) < 5 or len(gb) < 5:
            return {"diff_pp": 0.0, "p_clust": 1.0, "ci95": [0.0, 0.0]}
        ha = np.array([x[2] for x in ga], dtype=float)
        na = np.array([x[3] for x in ga], dtype=float)
        hb = np.array([x[2] for x in gb], dtype=float)
        nb = np.array([x[3] for x in gb], dtype=float)
        obs = ha.sum() / na.sum() - hb.sum() / nb.sum()
        ia = rng.integers(0, len(ga), size=(B, len(ga)))
        ib = rng.integers(0, len(gb), size=(B, len(gb)))
        diffs = ha[ia].sum(axis=1) / na[ia].sum(axis=1) - hb[ib].sum(axis=1) / nb[ib].sum(axis=1)
        se = float(np.std(diffs, ddof=1))
        z = float(obs / se) if se > 0 else 0.0
        p = float(math.erfc(abs(z) / math.sqrt(2.0)))
        return {
            "diff_pp": round(float(obs) * 100, 2),
            "p_clust": float(f"{p:.3e}") if p < 0.001 else round(p, 4),
            "ci95": [round(float(np.percentile(diffs, 2.5)) * 100, 2), round(float(np.percentile(diffs, 97.5)) * 100, 2)],
        }

    pmc = [r for r in rows if r[0] == "pmc_biomed"]
    arx = [r for r in rows if r[0] == "ar5iv"]
    return {
        "pmc_vs_ar5iv": test_pair(pmc, arx),
        "pmc_burst_vs_steady": test_pair([r for r in pmc if r[1] == "burst"], [r for r in pmc if r[1] == "steady"]),
        "ar5iv_burst_vs_steady": test_pair([r for r in arx if r[1] == "burst"], [r for r in arx if r[1] == "steady"]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iter", type=int, required=True)
    args = ap.parse_args()

    p1_before = json.loads(P1_JSON.read_text(encoding="utf-8"))
    n_before = len(p1_before["papers"])

    # 1. Expand P1 if < 1000 papers (alternate odd=ar5iv, even=PMC for balanced speed)
    if n_before < 1000:
        p1_args = (
            ["--pmc-burst", "0", "--pmc-steady", "0", "--ar5iv-extra", "16"]
            if (args.iter % 2 == 1)
            else ["--pmc-burst", "8", "--pmc-steady", "8", "--ar5iv-extra", "0"]
        )
        try:
            r1 = subprocess.run(
                [sys.executable, str(REPO / "experiments" / "cish_p1_cross_ecosystem_audit.py")] + p1_args,
                cwd=str(REPO),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=360,
            )
            if r1.returncode != 0:
                print("P1 WARN:", r1.stderr[-300:])
        except subprocess.TimeoutExpired:
            print("P1 TIMEOUT_360s (partial saved progress preserved)")

    # 2. Rotate Atlas expansion (odd -> Biology & Med, even -> Physics)
    hist_lines = [ln for ln in HIST_JSONL.read_text(encoding="utf-8").splitlines() if ln.strip()]
    next_round_idx = len(hist_lines) + 1
    dom = "Biology & Med" if (next_round_idx % 2 == 1) else "Physics"
    try:
        r2 = subprocess.run(
            [sys.executable, str(REPO / "scripts" / "crawl_round.py"),
             "--domain", dom, "--seeds-per-round", "2", "--top-k", "6"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        atlas_tail = (r2.stdout or "").strip().splitlines()[-3:]
        if r2.returncode != 0:
            atlas_tail.append("ERR: " + (r2.stderr or "").strip().splitlines()[-1][:160])
    except subprocess.TimeoutExpired:
        atlas_tail = ["ATLAS TIMEOUT_180s"]

    # 3. Verify P1 closure + cluster bootstrap
    p1 = json.loads(P1_JSON.read_text(encoding="utf-8"))
    papers, edges = p1["papers"], p1["edges"]
    p_hol = sum(p.get("hollow_edges", 0) for p in papers)
    e_hol = sum(1 for e in edges if e.get("hollow_citation"))
    closed = (p_hol == e_hol)
    clust = quick_cluster_p(papers, edges)

    s = p1["summary"]
    n_after = len(papers)
    e_after = len(edges)
    idx_data = json.loads((REPO / "atlas" / "index.json").read_text(encoding="utf-8"))
    idx_stats = idx_data.get("stats", idx_data)

    entry = {
        "iter": args.iter,
        "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "p1_papers": n_after,
        "p1_delta_papers": n_after - n_before,
        "p1_edges": e_after,
        "p1_closed": closed,
        "ar5iv_papers": s["by_ecosystem"]["ar5iv"]["papers"],
        "pmc_papers": s["by_ecosystem"]["pmc_biomed"]["papers"],
        "ar5iv_top1_pct": s["by_ecosystem"]["ar5iv"]["top1_match_pct"],
        "pmc_top1_pct": s["by_ecosystem"]["pmc_biomed"]["top1_match_pct"],
        "cluster_tests": clust,
        "atlas_domain": dom,
        "atlas_nodes": idx_stats.get("totalNodes", idx_stats.get("total_nodes")),
        "atlas_edges": idx_stats.get("totalEdges", idx_stats.get("total_edges")),
    }
    with open(LOG_JSONL, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # 4. Push every 3rd round or milestone crossing or final 24th round
    milestones = (550, 700, 850, 1000)
    crossed = any(n_before < m <= n_after for m in milestones)
    pushed = False
    if args.iter % 3 == 0 or crossed or args.iter == 24:
        subprocess.run([sys.executable, "scripts/check_pages_pair.py", "--stage"], cwd=REPO, check=True)
        add_cmd = [
            "git", "add", "atlas/",
            "experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json",
            "experiments/cish_p0_p1_p2/overnight_20261226_log.jsonl",
            "experiments/cish_p1_cross_ecosystem_audit.py",
            "experiments/run_overnight_round.py",
        ]
        subprocess.run(add_cmd, cwd=str(REPO), check=False)
        msg = f"data(overnight-iter{args.iter}): P1 {n_after} papers/{e_after} edges ({dom} Atlas -> {entry['atlas_nodes']} nodes)"
        c = subprocess.run(["git", "commit", "-m", msg], cwd=str(REPO), capture_output=True, text=True)
        if c.returncode == 0:
            v = subprocess.run(
                [sys.executable, str(REPO / "scripts" / "verify_pr.py"),
                 "--atlas-dir", "atlas", "--base-ref", "HEAD~1", "--repo-dir", "."],
                cwd=str(REPO), capture_output=True, text=True
            )
            if v.returncode == 0:
                p = subprocess.run(["git", "push", "origin", "main"], cwd=str(REPO), capture_output=True, text=True)
                pushed = (p.returncode == 0)
                if not pushed:
                    print("PUSH_WARN:", p.stderr[-300:])
            else:
                print("VERIFY_FAIL:", v.stdout[-300:], v.stderr[-300:])

    print(
        f"ITER {args.iter} OK | P1: {n_before}->{n_after} papers ({entry['ar5iv_papers']} ar5iv, {entry['pmc_papers']} PMC; {e_after} edges; closed={closed}) "
        f"| Top1 {entry['ar5iv_top1_pct']}%/{entry['pmc_top1_pct']}% | PMC-ar5iv {clust['pmc_vs_ar5iv']['diff_pp']:+.2f}pp (P={clust['pmc_vs_ar5iv']['p_clust']}) "
        f"| PMC BvS P={clust['pmc_burst_vs_steady']['p_clust']} | ar5iv BvS P={clust['ar5iv_burst_vs_steady']['p_clust']} "
        f"| Atlas({dom}): {entry['atlas_nodes']}n/{entry['atlas_edges']}e | pushed={pushed}"
    )
    if atlas_tail:
        print("ATLAS:", " | ".join(atlas_tail))


if __name__ == "__main__":
    main()
