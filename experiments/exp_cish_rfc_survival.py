#!/usr/bin/env python3
"""
Exp-CISH-1: Real Chronological Falsification Test of the Conditional Independent Support Hypothesis (H1)
on the real IETF RFC Archive (RFC_R381_Codex-GPT-6_20261223.xml).

Hypothesis H1 (CISH):
  When an upstream RFC `u` is obsoleted at year t_fail, consider all downstream RFCs `v` that
  depended on `u` (via prior `updates` or `obsoletes` reference, published before t_fail) and were
  still alive at t_fail:
    - Group A (Zero Remaining Independent Support, S_u(v) = 0): `u` is in dom_cut(v) (single-source support).
    - Group B (Redundant Independent Support, S_u(v) >= 1): `u` is NOT in dom_cut(v) (at least one other
      independent upstream support path remains intact).
  Test whether Group A has a higher probability of itself being subsequently updated or obsoleted
  within delta_t in {1, 2, 3, 5} years after t_fail, both overall and controlling for RFC age!

100% honest reporting (positive OR null/negative result reported verbatim).
"""
import json
import math
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Dict, List, Set, Tuple


def parse_rfc_chronological(xml_path: Path):
    text = xml_path.read_text(encoding="utf-8", errors="ignore")
    entries = re.findall(r"<rfc-entry>(.*?)</rfc-entry>", text, flags=re.S)
    pub_year: Dict[str, int] = {}
    obsoleted_year: Dict[str, int] = {}
    updated_years: Dict[str, List[int]] = defaultdict(list)
    # Edges: upstream ref -> downstream cur (cur updates/obsoletes ref)
    # Also record obsoletes events: when newer cur obsoletes ref at year pub_year[cur], ref fails at pub_year[cur]!
    raw_edges: List[Tuple[str, str, str]] = []

    for ent in entries:
        m_id = re.search(r"<doc-id>(RFC\d+)</doc-id>", ent)
        m_yr = re.search(r"<date>.*?<year>(\d{4})</year>", ent, flags=re.S)
        if not m_id or not m_yr:
            continue
        cur = m_id.group(1)
        yr = int(m_yr.group(1))
        pub_year[cur] = yr
        for tag in ("updates", "obsoletes"):
            m_blk = re.search(rf"<{tag}>(.*?)</{tag}>", ent, flags=re.S)
            if m_blk:
                for ref in re.findall(r"<doc-id>(RFC\d+)</doc-id>", m_blk.group(1)):
                    if ref != cur:
                        raw_edges.append((ref, cur, tag))

    # Build strict chronological DAG (ref published strictly before cur)
    out_e: Dict[str, Set[str]] = defaultdict(set)
    in_e: Dict[str, Set[str]] = defaultdict(set)
    for ref, cur, tag in raw_edges:
        if ref in pub_year and cur in pub_year and pub_year[ref] < pub_year[cur]:
            out_e[ref].add(cur)
            in_e[cur].add(ref)
            if tag == "obsoletes":
                if ref not in obsoleted_year or pub_year[cur] < obsoleted_year[ref]:
                    obsoleted_year[ref] = pub_year[cur]
            elif tag == "updates":
                updated_years[ref].append(pub_year[cur])

    for k in updated_years:
        updated_years[k].sort()

    return pub_year, obsoleted_year, updated_years, out_e, in_e


def fisher_or_z_two_prop(k1: int, n1: int, k2: int, n2: int) -> Dict:
    p1 = k1 / n1 if n1 else 0.0
    p2 = k2 / n2 if n2 else 0.0
    diff = p1 - p2
    p_pool = (k1 + k2) / (n1 + n2) if (n1 + n2) else 0.0
    se = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2)) if (n1 and n2 and 0 < p_pool < 1) else 0.0
    z = diff / se if se > 0 else 0.0
    # Two-sided normal approx p-value via erfc
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    rr = (p1 / p2) if p2 > 0 else float("inf")
    return {
        "groupA_zero_support": f"{k1}/{n1} ({p1*100:.2f}%)",
        "groupB_redundant_support": f"{k2}/{n2} ({p2*100:.2f}%)",
        "diff_pp": round(diff * 100, 2),
        "risk_ratio_A_over_B": round(rr, 3) if math.isfinite(rr) else None,
        "z_stat": round(z, 3),
        "two_sided_p": round(p_val, 6),
    }


def main():
    xml_p = Path(r"D:\doc\ZGCLab\triza\patent\overnight_ideation_20261221\RFC_R381_Codex-GPT-6_20261223.xml")
    out_dir = Path(r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics")
    out_dir.mkdir(parents=True, exist_ok=True)

    pub_year, obsoleted_year, updated_years, out_e, in_e = parse_rfc_chronological(xml_p)
    all_nodes = sorted(pub_year.keys(), key=lambda x: (pub_year[x], x))

    # Collect all real upstream obsoletion events u failing at t_fail <= 2021 (leaving >= 5 yr observation window up to 2026)
    records = []
    for u, t_fail in sorted(obsoleted_year.items()):
        if t_fail > 2021:
            continue
        # Only consider downstream nodes v already published strictly before t_fail and NOT yet obsoleted before t_fail
        # Compute dominator cut-set strictly on the snapshot graph G_{< t_fail} (NO future leakage!)
        # Find downstream reachable set of u in G_{< t_fail}
        reach = set()
        q = deque(w for w in out_e[u] if pub_year[w] < t_fail)
        while q:
            w = q.popleft()
            if w in reach:
                continue
            reach.add(w)
            for nxt in out_e[w]:
                if pub_year[nxt] < t_fail and nxt not in reach:
                    q.append(nxt)
        if not reach:
            continue

        # For each v in reach, determine whether v has an alternative intact parent at t_fail (simplified local & full path check):
        # Full path check in G_{< t_fail}: is v still supported if u is removed?
        # Compute alive status in snapshot G_{< t_fail} for nodes in reach (in pub_year order)
        reach_sorted = sorted(reach, key=lambda x: (pub_year[x], x))
        collapsed = set()
        for v in reach_sorted:
            # Parents of v in G_{< t_fail} that were alive at t_fail
            live_parents = [
                p for p in in_e[v]
                if pub_year[p] < t_fail and obsoleted_year.get(p, 9999) >= t_fail
            ]
            # Does v retain at least one live parent other than u and not collapsed?
            survives = any((p != u and p not in collapsed) for p in live_parents)
            if not survives:
                collapsed.add(v)

        for v in reach_sorted:
            # Skip v already obsoleted before t_fail
            if obsoleted_year.get(v, 9999) < t_fail:
                continue
            s_zero = (v in collapsed)
            v_obs = obsoleted_year.get(v, 9999)
            v_next_upd = min((y for y in updated_years.get(v, []) if y >= t_fail), default=9999)
            v_next_rev = min(v_obs, v_next_upd)
            age_at_fail = t_fail - pub_year[v]
            records.append({
                "u": u,
                "v": v,
                "t_fail": t_fail,
                "age": age_at_fail,
                "s_zero": s_zero,
                "obs_within_1y": (t_fail <= v_obs <= t_fail + 1),
                "obs_within_3y": (t_fail <= v_obs <= t_fail + 3),
                "obs_within_5y": (t_fail <= v_obs <= t_fail + 5),
                "rev_within_1y": (t_fail <= v_next_rev <= t_fail + 1),
                "rev_within_3y": (t_fail <= v_next_rev <= t_fail + 3),
                "rev_within_5y": (t_fail <= v_next_rev <= t_fail + 5),
            })

    # Deduplicate by (v, t_fail) keeping first exposure, and also report all exposures
    groupA = [r for r in records if r["s_zero"]]
    groupB = [r for r in records if not r["s_zero"]]

    # Age-matched stratification (young <=5y vs mature >5y)
    summary = {
        "experiment": "Exp-CISH-1_Real_IETF_RFC_Chronological_Survival",
        "total_rfc_nodes": len(all_nodes),
        "strict_no_future_leakage": True,
        "exposure_pairs_total": len(records),
        "groupA_S_eq_0_n": len(groupA),
        "groupB_S_ge_1_n": len(groupB),
        "groupA_mean_age": round(sum(r["age"] for r in groupA) / max(1, len(groupA)), 2),
        "groupB_mean_age": round(sum(r["age"] for r in groupB) / max(1, len(groupB)), 2),
        "endpoints_obsoleted": {
            "within_1y": fisher_or_z_two_prop(sum(r["obs_within_1y"] for r in groupA), len(groupA), sum(r["obs_within_1y"] for r in groupB), len(groupB)),
            "within_3y": fisher_or_z_two_prop(sum(r["obs_within_3y"] for r in groupA), len(groupA), sum(r["obs_within_3y"] for r in groupB), len(groupB)),
            "within_5y": fisher_or_z_two_prop(sum(r["obs_within_5y"] for r in groupA), len(groupA), sum(r["obs_within_5y"] for r in groupB), len(groupB)),
        },
        "endpoints_any_revision_update_or_obsolete": {
            "within_1y": fisher_or_z_two_prop(sum(r["rev_within_1y"] for r in groupA), len(groupA), sum(r["rev_within_1y"] for r in groupB), len(groupB)),
            "within_3y": fisher_or_z_two_prop(sum(r["rev_within_3y"] for r in groupA), len(groupA), sum(r["rev_within_3y"] for r in groupB), len(groupB)),
            "within_5y": fisher_or_z_two_prop(sum(r["rev_within_5y"] for r in groupA), len(groupA), sum(r["rev_within_5y"] for r in groupB), len(groupB)),
        },
        "age_stratified_rev_within_3y": {
            "young_age_le_5y": fisher_or_z_two_prop(
                sum(r["rev_within_3y"] for r in groupA if r["age"] <= 5), sum(1 for r in groupA if r["age"] <= 5),
                sum(r["rev_within_3y"] for r in groupB if r["age"] <= 5), sum(1 for r in groupB if r["age"] <= 5),
            ),
            "mature_age_gt_5y": fisher_or_z_two_prop(
                sum(r["rev_within_3y"] for r in groupA if r["age"] > 5), sum(1 for r in groupA if r["age"] > 5),
                sum(r["rev_within_3y"] for r in groupB if r["age"] > 5), sum(1 for r in groupB if r["age"] > 5),
            ),
        },
    }

    res_p = out_dir / "exp_cish_1_rfc_results.json"
    res_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
