"""
CISH Incremental P1 E1-t Expansion & Burst-Phase Hollow-Citation Inflation Test
===============================================================================
1. Audits up to 20 NEW arXiv-anchored Atlas papers (prioritizing newly crawled World Models
   2023-2026 papers not yet audited in atlas/amendments/) via legal public ar5iv HTML.
2. Appends newly audited edges strictly Append-Only to atlas/amendments/e1t_batch_audit_20261225.jsonl
   and merges into experiments/cish_p0_p1_p2/p1_ar5iv_e1t_results.json.
3. Tests the Burst-Phase Hollow-Citation Inflation Hypothesis across ALL audited E1-t papers:
   - Compares Burst-Phase (2023-2026 AI & World Models) vs Pre-2023 / Steady-State / Cybersecurity
     papers on (a) Hollow Citation Rate (Intro/Related-only, 0 Method mentions),
     (b) Core Method Dependency Rate, and (c) E0 vs E1-t Spearman rho & Top-1 Error Rate,
     computing exact two-proportion Z-test and 2-sided p-value.
"""

import json
import math
import os
import statistics
import sys
import time
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "experiments"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from cish_p1_ar5iv_e1t_batch import (
    ATLAS_JSON,
    AMEND_DIR,
    OUT_DIR,
    CORE_SEC_RE,
    SUBSTANTIVE_RE,
    extract_arxiv_id,
    fetch_ar5iv_html,
    http_get,
    match_predecessor_to_bib,
    parse_ar5iv,
    pearson_corr,
    spearman_corr,
    strip_tags,
)
from render_explorer import enrich_contribution_shares
import re


def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def two_prop_ztest(k1, n1, k2, n2):
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    p1, p2 = k1 / n1, k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1 - p_pool) * (1 / n1 + 1 / n2)))
    z = (p1 - p2) / se
    p = 2.0 * (1.0 - norm_cdf(abs(z)))
    return z, p


def main():
    atlas = json.load(open(ATLAS_JSON, "r", encoding="utf-8"))
    nodes = {n["id"]: n for n in atlas["nodes"]}
    incoming = defaultdict(list)
    for e in atlas["edges"]:
        incoming[e["target"]].append(e)

    # Pure E0 prior shares
    atlas_e0 = json.loads(json.dumps(atlas))
    enrich_contribution_shares(atlas_e0)
    e0_share_map = {(e["source"], e["target"]): e.get("contrib_share_pct", 0.0) for e in atlas_e0["edges"]}

    # Load existing P1 dataset & already-audited edges/targets
    p1_path = os.path.join(OUT_DIR, "p1_ar5iv_e1t_results.json")
    prev = json.load(open(p1_path, "r", encoding="utf-8")) if os.path.exists(p1_path) else {"papers": [], "edges": []}
    audited_targets = {p["target_id"] for p in prev.get("papers", [])}
    already_edges = set()
    if os.path.isdir(AMEND_DIR):
        for fn in sorted(os.listdir(AMEND_DIR)):
            if not fn.endswith(".jsonl"):
                continue
            with open(os.path.join(AMEND_DIR, fn), "r", encoding="utf-8") as f:
                for ln in f:
                    if not ln.strip():
                        continue
                    am = json.loads(ln)
                    if am.get("source") and am.get("target"):
                        already_edges.add((am["source"], am["target"]))

    # Find new unaudited candidates with >= 2 incoming edges, prioritizing World Models & 2023-2026!
    cands = [
        n for n in atlas["nodes"]
        if n["id"] not in audited_targets and len(incoming[n["id"]]) >= 2 and n.get("openalex_id")
    ]
    cands.sort(
        key=lambda x: (
            1 if x.get("domain") == "World Models" else 0,
            1 if (x.get("year") or 0) >= 2023 else 0,
            len(incoming[x["id"]]),
            x.get("cited_by_count") or 0,
        ),
        reverse=True,
    )

    cand_arxiv = {}
    need_oa = []
    for n in cands:
        aid = extract_arxiv_id(n)
        if aid:
            cand_arxiv[n["id"]] = aid
        elif len(need_oa) < 80:
            need_oa.append(n)

    for i in range(0, len(need_oa), 40):
        chunk = need_oa[i : i + 40]
        sids = [n["openalex_id"].split("/")[-1] for n in chunk]
        url = f"https://api.openalex.org/works?filter=openalex:{'|'.join(sids)}&per-page=40&select=id,ids,locations&mailto=liuwy@zgclab.edu.cn"
        try:
            res = json.loads(http_get(url)).get("results", [])
            by_oa = {w["id"]: w for w in res}
            for n in chunk:
                aid = extract_arxiv_id(n, by_oa.get(n["openalex_id"]))
                if aid:
                    cand_arxiv[n["id"]] = aid
        except Exception as e:
            print(f"  [WARN] OA lookup: {e}")
        time.sleep(0.2)

    targets = [n for n in cands if n["id"] in cand_arxiv]
    print(f"Found {len(targets)} NEW unaudited arXiv-anchored candidates (previously audited={len(audited_targets)}).")

    new_papers = []
    new_edges = []
    new_amendments = []
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    NEW_CAP = 18
    for n in targets:
        if len(new_papers) >= NEW_CAP:
            break
        nid = n["id"]
        aid = cand_arxiv[nid]
        inc_edges = incoming[nid]
        html_text, src_url = fetch_ar5iv_html(aid)
        if not html_text:
            continue
        bibitems, sections = parse_ar5iv(html_text)
        if len(bibitems) < 5 or len(sections) < 2:
            continue

        raw_scores = []
        edge_details = []
        matched_cnt = 0
        for e in inc_edges:
            sn = nodes.get(e["source"])
            if not sn:
                continue
            bid, mscore = match_predecessor_to_bib(sn, bibitems)
            if not bid:
                raw_scores.append(0.0)
                edge_details.append({
                    "source": e["source"], "source_title": sn.get("title", "")[:80], "target": nid,
                    "e0_pct": e0_share_map.get((e["source"], nid), 0.0), "located": False,
                    "mention_count": 0, "core_mentions": 0, "bg_mentions": 0, "intro_mentions": 0,
                    "weighted_score": 0.0, "role_class": "R1_unlocated_in_preprint", "sections_cited": [], "quote": "",
                })
                continue
            matched_cnt += 1
            pat = re.compile(r'href="[^"]*#' + re.escape(bid) + r'"', re.I)
            total_m = core_m = bg_m = intro_m = 0
            w_score = 0.0
            secs_hit = []
            best_quote = ""
            for stitle, sw, stype, schunk in sections:
                hits = list(pat.finditer(schunk))
                if not hits:
                    continue
                secs_hit.append(stitle)
                for h in hits:
                    total_m += 1
                    ctx = strip_tags(schunk[max(0, h.start() - 220) : min(len(schunk), h.end() + 220)])
                    w_score += sw + (1.0 if SUBSTANTIVE_RE.search(ctx) else 0.0)
                    if stype == "core_method_or_exp": core_m += 1
                    elif stype == "background": bg_m += 1
                    else: intro_m += 1
                    if not best_quote or (stype == "core_method_or_exp" and len(best_quote) < 40):
                        best_quote = f"[{stitle}] {ctx[:190]}"

            if total_m == 0:
                w_score, role = 0.25, "E1-t_bib_only_no_body_anchor"
            elif core_m >= 1:
                role = "E1-t_core_dependency"
            elif bg_m >= 1:
                role = "E1-t_background_dependency"
            else:
                role = "E1-t_hollow_intro_only"

            raw_scores.append(w_score)
            edge_details.append({
                "source": e["source"], "source_title": sn.get("title", "")[:80], "target": nid,
                "e0_pct": e0_share_map.get((e["source"], nid), 0.0), "located": True, "bib_id": bid,
                "match_score": mscore, "mention_count": total_m, "core_mentions": core_m,
                "bg_mentions": bg_m, "intro_mentions": intro_m, "weighted_score": round(w_score, 2),
                "role_class": role, "sections_cited": secs_hit[:6], "quote": best_quote,
            })

        if matched_cnt < 2:
            continue
        tot_w = sum(raw_scores) or 1.0
        for d, sc in zip(edge_details, raw_scores):
            d["e1t_pct"] = round(100.0 * sc / tot_w, 1) if d["located"] else 0.0
            d["abs_diff_pp"] = round(abs(d["e1t_pct"] - d["e0_pct"]), 1)
            new_edges.append(d)
            if (d["source"], nid) not in already_edges:
                am = {
                    "amendment_id": f"AM_E1T_INC_20261225_{nid}_{d['source']}",
                    "target_type": "edge", "target_id": f"{d['source']}->{nid}",
                    "source": d["source"], "target": nid, "action": "upgrade_e0_to_e1t",
                    "error_code": "E0_TO_E1T_FULLTEXT_AUDIT",
                    "evidence_tier": "E1-t_fulltext_audited" if d["located"] else "R1_unlocated_in_preprint",
                    "contrib_share_pct": d["e1t_pct"], "mention_count": d["mention_count"],
                    "role_class": d["role_class"], "sections_cited": d["sections_cited"],
                    "reason": f"Incremental ar5iv E1-t audit on arXiv:{aid}: {d['mention_count']} body mentions (core={d['core_mentions']}); E0 {d['e0_pct']}% -> E1-t {d['e1t_pct']}%.",
                    "evidence": {"source_url": src_url, "arxiv_id": aid, "quote": d["quote"] or f"Bib {d.get('bib_id','N/A')}"},
                    "proposer": "ingenuity-commons-e1t-ar5iv-auditor-v1", "timestamp": ts,
                }
                new_amendments.append(am)
                already_edges.add((d["source"], nid))

        loc_e = [d for d in edge_details if d["located"]]
        top_e0 = max(loc_e, key=lambda x: x["e0_pct"])["source"]
        top_e1 = max(loc_e, key=lambda x: x["e1t_pct"])["source"]
        new_papers.append({
            "target_id": nid, "title": n.get("title", "")[:90], "domain": n.get("domain"),
            "year": n.get("year"), "arxiv_id": aid, "source_url": src_url,
            "total_in_edges": len(edge_details), "located_edges": matched_cnt, "top1_match": top_e0 == top_e1,
        })
        print(f"  +NEW [{len(new_papers):02d}] ({n.get('year')}, {n.get('domain')}) arXiv:{aid} | {n.get('title','')[:46]:46s} | loc={matched_cnt}/{len(edge_details)}")
        time.sleep(0.25)

    # Merge into full P1 record and compute updated totals + Burst-Phase Hollowness Test!
    all_papers = prev.get("papers", []) + new_papers
    all_edges = prev.get("edges", []) + new_edges
    paper_meta = {p["target_id"]: p for p in all_papers}

    loc_all = [d for d in all_edges if d["located"]]
    hollow_roles = {"E1-t_hollow_intro_only", "E1-t_bib_only_no_body_anchor"}

    burst_edges = [d for d in loc_all if (paper_meta.get(d["target"], {}).get("year") or 0) >= 2023]
    mature_edges = [d for d in loc_all if (paper_meta.get(d["target"], {}).get("year") or 9999) <= 2022]

    b_hol = sum(1 for d in burst_edges if d["role_class"] in hollow_roles)
    m_hol = sum(1 for d in mature_edges if d["role_class"] in hollow_roles)
    z_stat, p_val = two_prop_ztest(b_hol, len(burst_edges), m_hol, len(mature_edges))

    # Also World Models specifically vs Non-World-Models
    wm_edges = [d for d in loc_all if paper_meta.get(d["target"], {}).get("domain") == "World Models"]
    nwm_edges = [d for d in loc_all if paper_meta.get(d["target"], {}).get("domain") != "World Models"]
    wm_hol = sum(1 for d in wm_edges if d["role_class"] in hollow_roles)
    nwm_hol = sum(1 for d in nwm_edges if d["role_class"] in hollow_roles)
    z_wm, p_wm = two_prop_ztest(wm_hol, len(wm_edges), nwm_hol, len(nwm_edges))

    e0_vals = [d["e0_pct"] for d in loc_all]
    e1_vals = [d["e1t_pct"] for d in loc_all]
    abs_errs = [d["abs_diff_pp"] for d in loc_all]
    core_cnt = sum(1 for d in loc_all if d["role_class"] == "E1-t_core_dependency")
    hollow_cnt = sum(1 for d in loc_all if d["role_class"] in hollow_roles)
    top1_ok = sum(1 for p in all_papers if p["top1_match"])

    burst_test = {
        "burst_2023_2026_edges": len(burst_edges),
        "burst_hollow_edges": b_hol,
        "burst_hollow_pct": round(100.0 * b_hol / max(1, len(burst_edges)), 1),
        "mature_pre2023_edges": len(mature_edges),
        "mature_hollow_edges": m_hol,
        "mature_hollow_pct": round(100.0 * m_hol / max(1, len(mature_edges)), 1),
        "diff_pp": round(100.0 * (b_hol / max(1, len(burst_edges)) - m_hol / max(1, len(mature_edges))), 1),
        "two_prop_z": round(z_stat, 3),
        "two_sided_p": round(p_val, 5),
        "wm_hollow_pct": round(100.0 * wm_hol / max(1, len(wm_edges)), 1),
        "wm_edges": len(wm_edges),
        "non_wm_hollow_pct": round(100.0 * nwm_hol / max(1, len(nwm_edges)), 1),
        "non_wm_edges": len(nwm_edges),
        "wm_vs_nonwm_p": round(p_wm, 5),
    }

    summary = {
        "audited_papers": len(all_papers),
        "new_papers_this_run": len(new_papers),
        "total_edges_inspected": len(all_edges),
        "located_e1t_edges": len(loc_all),
        "unlocated_r1_edges": len(all_edges) - len(loc_all),
        "spearman_e0_vs_e1t": round(spearman_corr(e0_vals, e1_vals), 4),
        "pearson_e0_vs_e1t": round(pearson_corr(e0_vals, e1_vals), 4),
        "mae_percentage_points": round(statistics.mean(abs_errs), 2) if abs_errs else 0.0,
        "top1_agreement_pct": round(100.0 * top1_ok / max(1, len(all_papers)), 1),
        "top1_agreement_frac": f"{top1_ok}/{len(all_papers)}",
        "core_method_dependency_pct": round(100.0 * core_cnt / max(1, len(loc_all)), 1),
        "hollow_citation_rate_pct": round(100.0 * hollow_cnt / max(1, len(loc_all)), 1),
        "burst_phase_hollowness_test": burst_test,
    }

    with open(p1_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "papers": all_papers, "edges": all_edges}, f, ensure_ascii=False, indent=2)

    if new_amendments:
        am_path = os.path.join(AMEND_DIR, "e1t_batch_audit_20261225.jsonl")
        with open(am_path, "a", encoding="utf-8") as f:
            for am in new_amendments:
                f.write(json.dumps(am, ensure_ascii=False) + "\n")
        print(f"Appended +{len(new_amendments)} E1-t amendments -> {am_path}")

    print("\n=== UPDATED P1 E1-t CORPUS & BURST-PHASE HOLLOWNESS TEST ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
