#!/usr/bin/env python3
"""
Targeted Thin-Domain Closing Runner (8 Rounds -> ~800 P1 Papers + Machine-First Parquet Refresh)
=================================================================================================
Focuses specifically on closing structural domain gaps in P1:
  - Math & Stat (from 19 -> >=50 papers)
  - Physics (from 53 -> >=80 papers)
  - Cybersecurity (from 67 -> >=85 papers)
  - Plus balanced PMC biomed rounds on even iterations to keep ar5iv/PMC well balanced (~450 / ~350)
Also rotates TIC Atlas expansion across Math & GameTheory, Physics, Biology & Med,
re-exports Machine-First Parquet/CSR (`scripts/export_machine_first_parquet.py`),
and verifies `verify_pr.py PASS` before pushing.
Never touches the frozen v2.1 150-edge blind gold-standard kit!
"""

import argparse
import glob
import json
import re
import subprocess
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
sys.path.insert(0, str(REPO / "experiments"))
sys.path.insert(0, str(REPO / "scripts"))

from cish_p1_ar5iv_e1t_batch import SUBSTANTIVE_RE, fetch_ar5iv_html, parse_ar5iv
from cish_p1_cross_ecosystem_audit import (
    CROSS_OUT,
    OUT_DIR,
    compute_e0_shares,
    http_get_text,
    local_tag,
    save_state,
)

LOG_JSONL = REPO / "experiments" / "cish_p0_p1_p2" / "targeted_topup_20261226_log.jsonl"


def build_local_ref_index():
    shard_dir = REPO / "atlas" / "shards"
    nodes = {}
    for fp in sorted(glob.glob(str(shard_dir / "nodes_*.jsonl"))):
        with open(fp, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    n = json.loads(ln)
                    nodes[n["id"]] = n
    p0_path = Path(OUT_DIR) / "p0_longitudinal_works.json"
    if p0_path.exists():
        for w in json.loads(p0_path.read_text(encoding="utf-8")).get("works", []):
            wid = "OA_" + str(w.get("id", "")).split("/")[-1]
            if wid not in nodes and w.get("title"):
                nodes[wid] = {
                    "id": wid,
                    "title": w.get("title") or "",
                    "year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count") or 0,
                    "domain": w.get("_bucket") or "Physics",
                }
    stop_w = {
        "the", "and", "for", "with", "from", "that", "this", "using", "via", "towards", "based",
        "neural", "model", "models", "learning", "deep", "network", "networks", "analysis",
        "system", "systems", "study", "method", "approach", "data", "large", "high",
    }
    inv_idx = defaultdict(list)
    node_tokens = {}
    for nid, n in nodes.items():
        toks = [w for w in re.sub(r"[^a-z0-9\s]", " ", (n.get("title") or "").lower()).split() if len(w) >= 4]
        if len(toks) < 2:
            continue
        tset = set(toks)
        node_tokens[nid] = (tset, int(n.get("year") or 0), int(n.get("cited_by_count") or 0))
        rare = [w for w in tset if w not in stop_w][:5] or list(tset)[:3]
        for w in rare:
            inv_idx[w].append(nid)
    return nodes, inv_idx, node_tokens


def audit_thin_ar5iv_domains(state, target_n=18, iter_idx=1):
    papers, edges = state["papers"], state["edges"]
    seen_ids = set()
    for p in papers:
        seen_ids.add(p["paper_id"])
        if p.get("arxiv_id"):
            seen_ids.add(p["arxiv_id"])

    nodes, inv_idx, node_tokens = build_local_ref_index()
    off = ((iter_idx - 1) * 18) % 120

    # Weighted heavily toward Math & Stat (3 buckets), Physics (2 buckets), Cybersecurity (2 buckets)
    thin_queries = [
        ("Math & Stat", "cat:stat.ML+AND+(all:bayesian+OR+all:variational+OR+all:sampling+OR+all:gradient)", off),
        ("Math & Stat", "cat:math.ST+AND+(all:estimation+OR+all:concentration+OR+all:minimax+OR+all:bootstrap)", off),
        ("Math & Stat", "cat:math.OC+AND+(all:convex+OR+all:stochastic+OR+all:optimization+OR+all:convergence)", off),
        ("Physics", "cat:quant-ph+AND+(all:error+correction+OR+all:hamiltonian+OR+all:qubit+OR+all:bell)", off),
        ("Physics", "cat:cond-mat+AND+(all:topological+OR+all:superconductor+OR+all:spin+OR+all:quantum)", off),
        ("Cybersecurity", "cat:cs.CR+AND+(all:backdoor+OR+all:watermark+OR+all:privacy+OR+all:phishing)", off),
        ("Cybersecurity", "cat:cs.CR+AND+(all:intrusion+OR+all:ransomware+OR+all:authentication+OR+all:zero-knowledge)", off),
    ]

    by_dom = []
    for dom, q, start in thin_queries:
        url = f"https://export.arxiv.org/api/query?search_query={q}&start={start}&max_results=25&sortBy=relevance&sortOrder=descending"
        try:
            xml_txt = http_get_text(url, timeout=15, retries=0)
            root = ET.fromstring(xml_txt)
        except Exception:
            continue
        lst = []
        for entry in root.iter():
            if local_tag(entry.tag) != "entry":
                continue
            eid_el = entry.find("{http://www.w3.org/2005/Atom}id")
            eid = "".join(eid_el.itertext()).strip() if eid_el is not None else ""
            m = re.search(r"(\d{4}\.\d{4,5})", eid)
            if not m:
                continue
            aid = m.group(1)
            pid = f"ARXIV_{aid}"
            if aid in seen_ids or pid in seen_ids:
                continue
            t_el = entry.find("{http://www.w3.org/2005/Atom}title")
            p_el = entry.find("{http://www.w3.org/2005/Atom}published")
            title = " ".join("".join(t_el.itertext()).split()) if t_el is not None else aid
            pub_yr = int((p_el.text or "2022")[:4]) if p_el is not None else 2022
            lst.append((pid, aid, dom, title, pub_yr))
        by_dom.append(lst)
        time.sleep(0.35)

    cands = []
    max_len = max((len(x) for x in by_dom), default=0)
    for k in range(max_len):
        for dl in by_dom:
            if k < len(dl):
                cands.append(dl[k])

    def count_mentions(bib_map, sections):
        cc = defaultdict(lambda: {"total": 0, "core": 0, "substantive": 0})
        ref_re = re.compile(r'href="[^"]*#([^"]+)"')
        for _t, _w, stype, chunk in sections:
            for m in ref_re.finditer(chunk):
                bid = m.group(1)
                if bid not in bib_map:
                    continue
                cc[bid]["total"] += 1
                if stype == "core_method_or_exp":
                    cc[bid]["core"] += 1
                ctx = chunk[max(0, m.start() - 180) : min(len(chunk), m.end() + 180)]
                if SUBSTANTIVE_RE.search(ctx):
                    cc[bid]["substantive"] += 1
        return cc

    added = 0
    tried = 0
    for pid, aid, dom, title, pub_yr in cands:
        if added >= target_n or tried >= max(54, target_n * 4):
            break
        tried += 1
        try:
            res = fetch_ar5iv_html(aid)
            html_txt = res[0] if isinstance(res, tuple) else res
            if not html_txt or len(html_txt) < 4000:
                continue
            bib_map, sections = parse_ar5iv(html_txt)
        except Exception:
            continue
        if len(bib_map) < 8 or not any(stype == "core_method_or_exp" for _, _, stype, _ in sections):
            continue
        cc = count_mentions(bib_map, sections)
        matched = {}
        for bid, btxt in bib_map.items():
            if cc[bid]["total"] <= 0:
                continue
            btoks = set(w for w in re.sub(r"[^a-z0-9\s]", " ", btxt.lower()).split() if len(w) >= 4)
            if len(btoks) < 3:
                continue
            cand_nids = set()
            for w in btoks:
                if w in inv_idx:
                    cand_nids.update(inv_idx[w])
            best_nid, best_ov = None, 0.0
            for cid in cand_nids:
                tset, cyr, _ccnt = node_tokens[cid]
                if cyr and cyr > pub_yr + 1:
                    continue
                ov = len(tset & btoks) / max(1, len(tset))
                if ov > best_ov and ov >= 0.60 and len(tset & btoks) >= 3:
                    best_ov = ov
                    best_nid = cid
            if best_nid and best_nid not in matched:
                matched[best_nid] = (nodes[best_nid], cc[bid]["total"], cc[bid]["core"], cc[bid]["substantive"])
        if len(matched) < 4:
            continue
        chosen = sorted(matched.values(), key=lambda x: x[0].get("cited_by_count") or 0, reverse=True)[:8]
        e0_shares = compute_e0_shares(
            pub_yr,
            [{"cited_by_count": x[0].get("cited_by_count") or 0, "year": x[0].get("year")} for x in chosen],
        )
        recs = []
        for (pn, tot, meth, sub), e0_pct in zip(chosen, e0_shares):
            sc = 1.0 * tot + 3.0 * meth + 1.5 * sub
            recs.append((pn, tot, meth, sub, e0_pct, sc))
        e1_sum = sum(x[5] for x in recs) or 1.0
        regime = "burst" if pub_yr >= 2023 else "steady"
        paper_edges, e0_vec, e1_vec = [], [], []
        for pn, tot, meth, sub, e0_pct, sc in recs:
            e1_pct = round(100.0 * sc / e1_sum, 2)
            e0_vec.append(e0_pct)
            e1_vec.append(e1_pct)
            paper_edges.append({
                "ecosystem": "ar5iv", "domain": dom, "regime": regime,
                "target_id": pid, "target_arxiv_id": aid, "target_year": pub_yr,
                "source_id": pn["id"], "source_year": pn.get("year"),
                "source_title": (pn.get("title") or "")[:110],
                "source_cited_by": pn.get("cited_by_count") or 0, "located_in_bib": True,
                "total_mentions": tot, "method_mentions": meth, "substantive_mentions": sub,
                "e0_share_pct": e0_pct, "e1t_share_pct": e1_pct,
                "hollow_citation": (meth == 0 and tot > 0), "core_method_dependency": (meth >= 1),
            })
        e0_top = max(range(len(e0_vec)), key=lambda i: e0_vec[i])
        e1_top = max(range(len(e1_vec)), key=lambda i: e1_vec[i])
        paper_obj = {
            "paper_id": pid, "arxiv_id": aid, "ecosystem": "ar5iv", "domain": dom, "regime": regime,
            "title": title[:140], "year": pub_yr, "total_refs_in_paper": len(bib_map),
            "audited_edges": len(paper_edges), "located_edges": len(paper_edges),
            "hollow_edges": sum(1 for e in paper_edges if e["hollow_citation"]),
            "core_method_edges": sum(1 for e in paper_edges if e["core_method_dependency"]),
            "top1_match": (e0_top == e1_top),
        }
        seen_ids.update([pid, aid])
        papers.append(paper_obj)
        edges.extend(paper_edges)
        added += 1
        if added % 4 == 0:
            save_state(state)
    save_state(state)
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iter", type=int, required=True)
    args = ap.parse_args()

    state = json.loads(Path(CROSS_OUT).read_text(encoding="utf-8"))
    n_before = len(state["papers"])

    # Odd rounds (+ round 7): targeted thin ar5iv domains (Math/Physics/Cyber); Even rounds (2,4,6,8): balanced PMC + thin ar5iv
    added_thin = 0
    if n_before < 820:
        if args.iter % 2 == 1:
            added_thin = audit_thin_ar5iv_domains(state, target_n=18, iter_idx=args.iter)
        else:
            # 10 thin ar5iv + 8 PMC (4 burst + 4 steady)
            added_thin = audit_thin_ar5iv_domains(state, target_n=10, iter_idx=args.iter)
            try:
                subprocess.run(
                    [sys.executable, str(REPO / "experiments" / "cish_p1_cross_ecosystem_audit.py"),
                     "--pmc-burst", "4", "--pmc-steady", "4", "--ar5iv-extra", "0"],
                    cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                )
            except subprocess.TimeoutExpired:
                pass

    # Rotate TIC Atlas across Math & GameTheory, Physics, Biology & Med
    doms = ["Math & GameTheory", "Physics", "Biology & Med"]
    atlas_dom = doms[(args.iter - 1) % len(doms)]
    try:
        subprocess.run(
            [sys.executable, str(REPO / "scripts" / "crawl_round.py"),
             "--domain", atlas_dom, "--seeds-per-round", "2", "--top-k", "6"],
            cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
    except subprocess.TimeoutExpired:
        pass

    # Unify P1 closure + refresh Machine-First Parquet/CSR lakehouse!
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
        "math_papers": bd.get("Math & Stat", {}).get("papers", 0),
        "physics_papers": bd.get("Physics", {}).get("papers", 0),
        "cyber_papers": bd.get("Cybersecurity", {}).get("papers", 0),
        "pmc_papers": s["by_ecosystem"]["pmc_biomed"]["papers"],
        "ar5iv_papers": s["by_ecosystem"]["ar5iv"]["papers"],
        "top1_ar5iv_pct": s["by_ecosystem"]["ar5iv"]["top1_match_pct"],
        "top1_pmc_pct": s["by_ecosystem"]["pmc_biomed"]["top1_match_pct"],
        "pmc_minus_ar5iv_pp": pc.get("pmc_vs_ar5iv", {}).get("diff_pp"),
        "pmc_minus_ar5iv_p": pc.get("pmc_vs_ar5iv", {}).get("p_cluster"),
        "atlas_domain": atlas_dom,
        "atlas_nodes": idx_meta["stats"]["totalNodes"],
        "atlas_edges": idx_meta["stats"]["totalEdges"],
        "parquet_merkle_root": mf_meta["merkle_root_sha256"][:16],
    }
    with open(LOG_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    pushed = False
    if args.iter % 2 == 0 or args.iter == 8 or rec["p1_after"] >= 800:
        subprocess.run([sys.executable, "scripts/check_pages_pair.py", "--stage"], cwd=REPO, check=True)
        subprocess.run(
            ["git", "add", "atlas/",
             "experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json",
             "experiments/cish_p0_p1_p2/targeted_topup_20261226_log.jsonl"],
            cwd=str(REPO),
        )
        msg = f"data(topup-r{args.iter}): P1 {rec['p1_after']}p (Math={rec['math_papers']}, Phys={rec['physics_papers']}, Cyber={rec['cyber_papers']}) & Parquet refresh"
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
        f"TOPUP R{args.iter} OK | P1: {n_before}->{rec['p1_after']}p ({rec['ar5iv_papers']} ar5iv, {rec['pmc_papers']} PMC; {rec['p1_edges']}e) "
        f"| Thin: Math={rec['math_papers']} Phys={rec['physics_papers']} Cyber={rec['cyber_papers']} "
        f"| Top1 {rec['top1_ar5iv_pct']}%/{rec['top1_pmc_pct']}% | PMC-ar5iv +{rec['pmc_minus_ar5iv_pp']}pp (P={rec['pmc_minus_ar5iv_p']:.2e}) "
        f"| Atlas({atlas_dom}): {rec['atlas_nodes']}n/{rec['atlas_edges']}e | ParquetRoot={rec['parquet_merkle_root']} | pushed={pushed}"
    )


if __name__ == "__main__":
    main()
