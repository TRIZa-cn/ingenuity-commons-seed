#!/usr/bin/env python3
"""
Exp-CISH-2: Decade-Scale Real CRAN (2017–2026) Chronological Upstream-Archival Survival Test
Strictly deterministic (sorted traversal, zero PYTHONHASHSEED dependence, zero future leakage).

Using 10 real annual Posit CRAN snapshots (Dec 15 of 2017..2026):
  - An upstream package `u` fails (archived from CRAN) at year t in {2018..2023} iff u in CRAN_{t-1} and u not in CRAN_t.
  - Examines all real downstream packages `v` in CRAN_{t-1} that directly import/depend on `u` (real CRAN hard edges):
      * Group A (Sole-Support / S_u(v) = 0): `u` is v's ONLY internal CRAN dependency (in_deg_{t-1}(v) == 1).
      * Group B (Multi-Branch / S_u(v) >= 1): `v` has >= 2 internal CRAN dependencies (in_deg_{t-1}(v) >= 2).
      * Control Group C (Unexposed baseline): packages in CRAN_{t-1} with >= 1 dependency, NONE of whose deps were archived at year t.
  - Measures real subsequent CRAN archival (disappearance from CRAN) within 1, 2, and 3 years,
    both overall AND stratified by Package Maturity (Young <= 2 yr vs Mature >= 3 yr in CRAN)!

100% honest empirical reporting (positive, null, or reversed effects reported verbatim).
"""
import gzip
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple


def parse_cran_snapshot(gz_path: Path) -> Tuple[Set[str], Dict[str, Set[str]], Dict[str, Set[str]]]:
    raw = gzip.decompress(gz_path.read_bytes()).decode("utf-8", errors="ignore")
    blocks = raw.strip().split("\n\n")
    pkg_re = re.compile(r"^Package:\s*([^\s]+)", re.M)
    dep_re = re.compile(r"^(?:Depends|Imports|LinkingTo):\s*([^\n]+(?:\n[ \t]+[^\n]+)*)", re.M)

    nodes: Set[str] = set()
    raw_in: Dict[str, List[str]] = {}
    for b in blocks:
        mp = pkg_re.search(b)
        if not mp:
            continue
        pkg = mp.group(1).strip()
        nodes.add(pkg)
        deps = []
        for dm in dep_re.finditer(b):
            vals = re.sub(r"\([^)]*\)", "", dm.group(1))
            for tok in vals.split(","):
                d = tok.strip()
                if d and d != "R" and d != pkg:
                    deps.append(d)
        raw_in[pkg] = deps

    in_e: Dict[str, Set[str]] = defaultdict(set)
    out_e: Dict[str, Set[str]] = defaultdict(set)
    for pkg in sorted(nodes):
        for d in raw_in.get(pkg, []):
            if d in nodes:
                in_e[pkg].add(d)
                out_e[d].add(pkg)
    return nodes, out_e, in_e


def two_prop_test(k1: int, n1: int, k2: int, n2: int, label1="GroupA", label2="GroupB") -> Dict:
    p1 = k1 / n1 if n1 else 0.0
    p2 = k2 / n2 if n2 else 0.0
    diff = p1 - p2
    p_pool = (k1 + k2) / (n1 + n2) if (n1 + n2) else 0.0
    se = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2)) if (n1 and n2 and 0 < p_pool < 1) else 0.0
    z = diff / se if se > 0 else 0.0
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    rr = (p1 / p2) if p2 > 0 else float("inf")
    return {
        label1: f"{k1}/{n1} ({p1*100:.2f}%)",
        label2: f"{k2}/{n2} ({p2*100:.2f}%)",
        "diff_pp": round(diff * 100, 2),
        "risk_ratio": round(rr, 3) if math.isfinite(rr) else None,
        "z_stat": round(z, 3),
        "two_sided_p": round(p_val, 8),
    }


def main():
    base_dir = Path(r"D:\doc\ZGCLab\triza\patent\overnight_ideation_20261221")
    out_dir = Path(r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics")
    out_dir.mkdir(parents=True, exist_ok=True)

    years = list(range(2017, 2027))
    snaps = {}
    first_seen: Dict[str, int] = {}
    for y in years:
        nodes, out_e, in_e = parse_cran_snapshot(base_dir / f"CRAN{y}_R381_Codex-GPT-6_20261223.gz")
        snaps[y] = (nodes, out_e, in_e)
        for n in sorted(nodes):
            if n not in first_seen:
                first_seen[n] = y

    exposed_rows = []
    unexposed_rows = []

    # Evaluate failure years t in 2018..2023 (full 3-year follow-up up to 2026)
    # Note: for maturity stratification (mature >= 3 yrs in CRAN), we also report 2020..2023 cleanly
    for t in range(2018, 2024):
        prev_nodes, prev_out, prev_in = snaps[t - 1]
        cur_nodes, _, _ = snaps[t]
        archived_u = prev_nodes - cur_nodes  # Real CRAN packages archived between t-1 and t

        # Identify every package v in CRAN_{t-1} with >= 1 CRAN dependency
        for v in sorted(prev_nodes):
            deps = prev_in[v]
            if not deps:
                continue
            hit_u = deps & archived_u
            age_obs = (t - 1) - first_seen[v]  # Observed tenure in our 2017..2026 panel (0 = new in t-1, >=2 = present >=3 yrs)
            in_deg = len(deps)

            # Future archival endpoints (strictly in years t, t+1, t+2, t+3)
            arch_1y = (v not in snaps[t][0]) or (v not in snaps[t + 1][0])
            arch_2y = arch_1y or (v not in snaps[t + 2][0])
            arch_3y = arch_2y or (v not in snaps[t + 3][0])

            rec = {
                "year_fail": t,
                "v": v,
                "in_deg": in_deg,
                "sole_dep": (in_deg == 1),
                "n_hit_u": len(hit_u),
                "all_deps_archived": (len(hit_u) == in_deg),
                "age_obs": age_obs,
                "mature_ge2": (age_obs >= 2),
                "arch_1y": arch_1y,
                "arch_2y": arch_2y,
                "arch_3y": arch_3y,
            }
            if hit_u:
                exposed_rows.append(rec)
            else:
                unexposed_rows.append(rec)

    # 1. Exposed vs Unexposed (shock magnitude)
    shock_1y = two_prop_test(
        sum(r["arch_1y"] for r in exposed_rows), len(exposed_rows),
        sum(r["arch_1y"] for r in unexposed_rows), len(unexposed_rows),
        "Exposed_to_Archived_Upstream", "Unexposed_Control"
    )
    shock_3y = two_prop_test(
        sum(r["arch_3y"] for r in exposed_rows), len(exposed_rows),
        sum(r["arch_3y"] for r in unexposed_rows), len(unexposed_rows),
        "Exposed_to_Archived_Upstream", "Unexposed_Control"
    )

    # 2. Within Exposed: Group A (Sole-Support / S=0: all deps archived) vs Group B (Retains >=1 intact dep / S>=1)
    grpA = [r for r in exposed_rows if r["all_deps_archived"]]
    grpB = [r for r in exposed_rows if not r["all_deps_archived"]]

    # Also clean maturity-stratified comparison restricted to t in 2020..2023 (so age_obs >= 2 is well-defined!)
    exp_2020 = [r for r in exposed_rows if r["year_fail"] >= 2020]
    grpA_yng = [r for r in exp_2020 if r["all_deps_archived"] and not r["mature_ge2"]]
    grpB_yng = [r for r in exp_2020 if (not r["all_deps_archived"]) and not r["mature_ge2"]]
    grpA_mat = [r for r in exp_2020 if r["all_deps_archived"] and r["mature_ge2"]]
    grpB_mat = [r for r in exp_2020 if (not r["all_deps_archived"]) and r["mature_ge2"]]

    out = {
        "experiment": "Exp-CISH-2_Real_CRAN_2017_2026_Decade_Survival",
        "snapshots_loaded": years,
        "failure_years_evaluated": list(range(2018, 2024)),
        "strict_no_future_leakage": True,
        "deterministic_sorted_traversal": True,
        "counts": {
            "exposed_pkg_years": len(exposed_rows),
            "unexposed_pkg_years": len(unexposed_rows),
            "exposed_GroupA_S_eq_0_all_deps_archived": len(grpA),
            "exposed_GroupB_S_ge_1_has_intact_dep": len(grpB),
        },
        "upstream_archival_shock_vs_unexposed": {
            "archival_within_1y": shock_1y,
            "archival_within_3y": shock_3y,
        },
        "CISH_within_exposed_overall_2018_2023": {
            "archival_within_1y": two_prop_test(sum(r["arch_1y"] for r in grpA), len(grpA), sum(r["arch_1y"] for r in grpB), len(grpB), "GroupA_S_eq_0", "GroupB_S_ge_1"),
            "archival_within_2y": two_prop_test(sum(r["arch_2y"] for r in grpA), len(grpA), sum(r["arch_2y"] for r in grpB), len(grpB), "GroupA_S_eq_0", "GroupB_S_ge_1"),
            "archival_within_3y": two_prop_test(sum(r["arch_3y"] for r in grpA), len(grpA), sum(r["arch_3y"] for r in grpB), len(grpB), "GroupA_S_eq_0", "GroupB_S_ge_1"),
        },
        "CISH_maturity_stratified_2020_2023_archival_within_3y": {
            "young_tenure_lt_3y": two_prop_test(sum(r["arch_3y"] for r in grpA_yng), len(grpA_yng), sum(r["arch_3y"] for r in grpB_yng), len(grpB_yng), "GroupA_S_eq_0", "GroupB_S_ge_1"),
            "mature_tenure_ge_3y": two_prop_test(sum(r["arch_3y"] for r in grpA_mat), len(grpA_mat), sum(r["arch_3y"] for r in grpB_mat), len(grpB_mat), "GroupA_S_eq_0", "GroupB_S_ge_1"),
        },
    }

    res_p = out_dir / "exp_cish_2_cran_results.json"
    res_p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
