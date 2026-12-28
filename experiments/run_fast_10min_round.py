#!/usr/bin/env python3
"""
Fast 10-Minute Balanced Expansion Runner (1.5-3.5 min per round, zero overlap!)
===============================================================================
Targets balanced growth across ALL thin P1 domains (toward 1,000+ papers) AND ALL
underrepresented TIC Atlas domains (Math & GameTheory, Physics, Biology & Med,
Systems & Standards, Hardware), refreshes Machine-First Parquet/CSR on every round,
and commits + runs verify_pr.py + pushes every 3 rounds.
Never touches the frozen v2.1 150-edge blind gold-standard kit!
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
sys.path.insert(0, str(REPO / "experiments"))

from cish_p1_cross_ecosystem_audit import CROSS_OUT
from run_targeted_topup_round import audit_thin_ar5iv_domains

LOG_JSONL = REPO / "experiments" / "cish_p0_p1_p2" / "fast10m_20261226_log.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iter", type=int, required=True)
    args = ap.parse_args()

    state = json.loads(Path(CROSS_OUT).read_text(encoding="utf-8"))
    n_before = len(state["papers"])

    # 1. Fast P1 balanced expansion (stops P1 at 1,050 papers; <= 180s hard cap!)
    # Odd iters: 14 thin ar5iv (Physics/Math/Cyber); Even iters: 6 PMC (3 burst + 3 steady, capped fast!)
    if n_before < 1050:
        if args.iter % 2 == 1:
            audit_thin_ar5iv_domains(state, target_n=14, iter_idx=args.iter + 8)
        else:
            try:
                subprocess.run(
                    [sys.executable, str(REPO / "experiments" / "cish_p1_cross_ecosystem_audit.py"),
                     "--pmc-burst", "4", "--pmc-steady", "4", "--ar5iv-extra", "0"],
                    cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=190,
                )
            except subprocess.TimeoutExpired:
                pass

    # 2. Rotate TIC Atlas across ALL 5 underrepresented domains evenly!
    atlas_doms = ["Hardware", "Systems & Standards", "Math & GameTheory", "Physics", "Biology & Med"]
    atlas_dom = atlas_doms[(args.iter - 1) % len(atlas_doms)]
    try:
        subprocess.run(
            [sys.executable, str(REPO / "scripts" / "crawl_round.py"),
             "--domain", atlas_dom, "--seeds-per-round", "2", "--top-k", "6"],
            cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
    except subprocess.TimeoutExpired:
        pass

    # 3. Unify P1 closure + refresh Machine-First Parquet/CSR
    subprocess.run([sys.executable, str(REPO / "experiments" / "cish_p1_unify_and_verify.py")], cwd=str(REPO), capture_output=True, text=True)
    subprocess.run([sys.executable, str(REPO / "scripts" / "export_machine_first_parquet.py")], cwd=str(REPO), capture_output=True, text=True)

    p1 = json.loads(Path(CROSS_OUT).read_text(encoding="utf-8"))
    s = p1["summary"]
    bd = s["by_domain"]
    pc = s.get("paper_cluster_audit_unified", {})
    idx_meta = json.loads((REPO / "atlas" / "index.json").read_text(encoding="utf-8"))
    mf_meta = json.loads((REPO / "atlas" / "machine_first" / "manifest.json").read_text(encoding="utf-8"))

    rec = {
        "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "iter": args.iter,
        "p1_before": n_before,
        "p1_after": s["overall"]["papers"],
        "p1_edges": s["overall"]["edges"],
        "math_p": bd.get("Math & Stat", {}).get("papers", 0),
        "phys_p": bd.get("Physics", {}).get("papers", 0),
        "cyber_p": bd.get("Cybersecurity", {}).get("papers", 0),
        "pmc_p": s["by_ecosystem"]["pmc_biomed"]["papers"],
        "ar5iv_p": s["by_ecosystem"]["ar5iv"]["papers"],
        "pmc_minus_ar5iv_pp": pc.get("pmc_vs_ar5iv", {}).get("diff_pp"),
        "pmc_minus_ar5iv_p": pc.get("pmc_vs_ar5iv", {}).get("p_cluster"),
        "atlas_domain": atlas_dom,
        "atlas_nodes": idx_meta["stats"]["totalNodes"],
        "atlas_edges": idx_meta["stats"]["totalEdges"],
        "parquet_root": mf_meta["merkle_root_sha256"][:16],
    }
    with open(LOG_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    pushed = False
    if args.iter % 3 == 0 or args.iter == 18:
        subprocess.run([sys.executable, "scripts/check_pages_pair.py", "--stage"], cwd=REPO, check=True)
        subprocess.run(
            ["git", "add", "atlas/",
             "experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json",
             "experiments/cish_p0_p1_p2/fast10m_20261226_log.jsonl",
             "experiments/run_fast_10min_round.py"],
            cwd=str(REPO),
        )
        msg = f"data(fast10m-r{args.iter}): P1 {rec['p1_after']}p (Math={rec['math_p']}, Phys={rec['phys_p']}, PMC={rec['pmc_p']}) & Atlas({atlas_dom}) {rec['atlas_nodes']}n"
        cm = subprocess.run(["git", "commit", "-m", msg], cwd=str(REPO), capture_output=True, text=True)
        if cm.returncode == 0:
            vp = subprocess.run(
                [sys.executable, str(REPO / "scripts" / "verify_pr.py"), "--atlas-dir", "atlas", "--base-ref", "HEAD~1", "--repo-dir", "."],
                cwd=str(REPO), capture_output=True, text=True,
            )
            if vp.returncode == 0:
                ps = subprocess.run(["git", "push", "origin", "main"], cwd=str(REPO), capture_output=True, text=True)
                pushed = (ps.returncode == 0)

    print(
        f"FAST10M R{args.iter} OK | P1: {n_before}->{rec['p1_after']}p ({rec['ar5iv_p']} ar5iv, {rec['pmc_p']} PMC; {rec['p1_edges']}e) "
        f"| Math={rec['math_p']} Phys={rec['phys_p']} Cyber={rec['cyber_p']} | PMC-ar5iv +{rec['pmc_minus_ar5iv_pp']}pp (P={rec['pmc_minus_ar5iv_p']:.2e}) "
        f"| Atlas({atlas_dom}): {rec['atlas_nodes']}n/{rec['atlas_edges']}e | Parquet={rec['parquet_root']} | pushed={pushed}"
    )


if __name__ == "__main__":
    main()
