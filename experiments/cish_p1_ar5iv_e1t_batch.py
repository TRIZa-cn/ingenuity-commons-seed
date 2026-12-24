"""
CISH P1 Empirical Experiment:
Batch Legal Open-Access Full-Text E1-t Citation Audit via ar5iv / arXiv HTML
============================================================================
Audits 30-50 Atlas papers (target: >=150-300 directed edges) using strictly legal,
open-access ar5iv/arXiv HTML full text:
  1. Finds Atlas target papers with >= 2 incoming edges that have an arXiv ID
     (either directly from DOI `10.48550/arxiv.*` or via OpenAlex `locations`).
  2. Downloads public HTML from `https://ar5iv.labs.arxiv.org/html/<id>` (fallback `arxiv.org/html/<id>`).
  3. Parses LaTeXML bibliography items (`ltx_bibitem`) and section structure (`ltx_section`),
     matching every incoming Atlas predecessor by title-token overlap + author surname + year.
  4. Computes section-weighted E1-t contribution shares:
       - Method / Model / Architecture / Algorithm / Experiment / Attack / Evaluation -> 3x
       - Background / Preliminaries / Formulation -> 2x
       - Introduction / Related Work / Conclusion / Discussion -> 1x
       - Substantive dependency verb bonus (+1x per mention with build on / adopt / extend / based on / follow / etc.)
  5. Compares E0 auto-prior shares vs E1-t full-text verified shares:
       - Spearman rho, Pearson r, MAE (pp), Top-1 agreement, and Hollow-Citation Rate
         (% of high-impact predecessors cited ONLY in Intro/Related Work, zero Method mentions).
  6. Appends verified E1-t amendments (Append-Only) to atlas/amendments/e1t_batch_audit_20261225.jsonl.
"""

import html as html_lib
import json
import math
import os
import re
import statistics
import sys
import time
import urllib.request
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_JSON = os.path.join(REPO_ROOT, "atlas", "human_thought_atlas.json")
AMEND_DIR = os.path.join(REPO_ROOT, "atlas", "amendments")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2")
os.makedirs(OUT_DIR, exist_ok=True)
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))
from render_explorer import enrich_contribution_shares

HEADERS = {"User-Agent": "IngenuityCommonsAtlas/0.5 (https://triza.cn; mailto:liuwy@zgclab.edu.cn)"}

CORE_SEC_RE = re.compile(r"(method|model|architect|algorithm|approach|framework|design|attack|system|experiment|evaluat|implement|train|dynamic|formul|techni|propos|world model|agent|policy|optim|proof|analys)", re.I)
BG_SEC_RE = re.compile(r"(background|preliminar|setup|problem|overview|notat|foundat)", re.I)
SUBSTANTIVE_RE = re.compile(r"\b(build|builds|built|extend|extends|extended|adopt|adopts|adopted|follow|follows|following|based on|inspired by|using|use|used|replace|modify|modified|baseline|outperform|compare|compared|exploit|architecture|framework|algorithm|objective|loss|latent|encoder|decoder|equation|sampler|scheduler|benchmark)\b", re.I)
STOP = {"the", "and", "for", "with", "from", "that", "this", "using", "based", "via", "into", "over", "towards", "toward", "learning", "deep", "neural", "network", "networks", "model", "models", "large", "system", "systems", "analysis", "study", "paper", "approach", "method", "methods"}


def http_get(url, timeout=18):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def strip_tags(s):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def title_tokens(title):
    toks = re.findall(r"[a-z0-9]{3,}", (title or "").lower())
    return {t for t in toks if t not in STOP}


def extract_surnames(authors_str):
    surnames = []
    for part in re.split(r"[;,]", authors_str or ""):
        p = part.replace("et al.", "").strip()
        toks = [t for t in re.findall(r"[A-Za-z]{3,}", p)]
        if toks:
            surnames.append(toks[-1].lower())
    return surnames[:4]


def extract_arxiv_id(node, oa_work=None):
    doi = (node.get("doi") or "").lower()
    m = re.search(r"arxiv\.(\d{4}\.\d{4,5})", doi)
    if m:
        return m.group(1)
    if oa_work:
        for loc in (oa_work.get("locations") or []):
            for k in ("landing_page_url", "pdf_url"):
                u = (loc.get(k) or "")
                m2 = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", u)
                if m2:
                    return m2.group(1)
        aid = ((oa_work.get("ids") or {}).get("arxiv") or "")
        m3 = re.search(r"(\d{4}\.\d{4,5})", aid)
        if m3:
            return m3.group(1)
    return None


def fetch_ar5iv_html(arxiv_id):
    for url in (
        f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}",
        f"https://arxiv.org/html/{arxiv_id}",
    ):
        try:
            body = http_get(url, timeout=20)
            if len(body) > 12000 and ("ltx_bibitem" in body or "ltx_cite" in body or "bib." in body):
                return body, url
        except Exception:
            continue
    return None, None


def parse_ar5iv(html_text):
    """Extract bibitems {bib_id: text} and sections [(sec_title, weight, stype, sec_html)]."""
    bibitems = {}
    for m in re.finditer(r'(<li[^>]*ltx_bibitem[^>]*>)([\s\S]*?)</li>', html_text, re.I):
        open_tag, inner = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', open_tag)
        if not idm:
            continue
        bid = idm.group(1)
        btxt = strip_tags(inner)
        bibitems[bid] = btxt

    # Split document into sections via ltx_section headings
    sec_splits = list(re.finditer(r'<h[1-4][^>]*class="[^"]*ltx_title[^"]*"[^>]*>([\s\S]*?)</h[1-4]>', html_text, re.I))
    sections = []
    for idx, m in enumerate(sec_splits):
        title = strip_tags(m.group(1))
        start = m.end()
        end = sec_splits[idx + 1].start() if idx + 1 < len(sec_splits) else len(html_text)
        # Stop before References/Bibliography section so bib self-entries aren't counted as body mentions
        if re.search(r"\b(references|bibliography)\b", title, re.I):
            break
        chunk = html_text[start:end]
        if CORE_SEC_RE.search(title):
            w, stype = 3.0, "core_method_or_exp"
        elif BG_SEC_RE.search(title):
            w, stype = 2.0, "background"
        else:
            w, stype = 1.0, "intro_or_related"
        sections.append((title[:70], w, stype, chunk))
    return bibitems, sections


def match_predecessor_to_bib(pred_node, bibitems):
    p_toks = title_tokens(pred_node.get("title", ""))
    p_surnames = extract_surnames(pred_node.get("authors", ""))
    p_year = str(pred_node.get("year") or "")
    best_bid, best_score = None, 0.0
    for bid, btxt in bibitems.items():
        bl = btxt.lower()
        b_toks = title_tokens(btxt)
        overlap = len(p_toks & b_toks) / max(1, min(len(p_toks), 6)) if p_toks else 0.0
        surname_hit = sum(1 for sn in p_surnames if sn in bl) / max(1, len(p_surnames)) if p_surnames else 0.0
        year_hit = 1.0 if (p_year and p_year in btxt) else 0.0
        score = 0.65 * overlap + 0.25 * surname_hit + 0.10 * year_hit
        # Require strong match (either >=50% key title tokens OR >=35% title + author + year)
        if (overlap >= 0.50 or (overlap >= 0.33 and surname_hit >= 0.5 and year_hit >= 1.0)) and score > best_score:
            best_score = score
            best_bid = bid
    return best_bid, round(best_score, 3)


def spearman_corr(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    def rank(vals):
        order = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 0 else 0.0


def pearson_corr(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    return num / den if den > 0 else 0.0


def main():
    atlas = json.load(open(ATLAS_JSON, "r", encoding="utf-8"))
    # Compute E0 prior shares BEFORE overlaying previous amendments!
    nodes = {n["id"]: n for n in atlas["nodes"]}
    incoming = defaultdict(list)
    for e in atlas["edges"]:
        incoming[e["target"]].append(e)

    # Save pure E0 shares on a fresh copy via enrich_contribution_shares
    atlas_e0 = json.loads(json.dumps(atlas))
    enrich_contribution_shares(atlas_e0)
    e0_share_map = {}
    for e in atlas_e0["edges"]:
        e0_share_map[(e["source"], e["target"])] = e.get("contrib_share_pct", 0.0)

    # Find already-audited targets so we don't duplicate amendments
    already_audited_edges = set()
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
                        already_audited_edges.add((am["source"], am["target"]))

    # Collect candidate target papers with >= 2 incoming edges
    cands = [n for n in atlas["nodes"] if len(incoming[n["id"]]) >= 2 and n.get("openalex_id")]
    cands.sort(key=lambda x: (len(incoming[x["id"]]), x.get("cited_by_count") or 0), reverse=True)

    # Resolve arXiv IDs (first direct DOIs, then OpenAlex batch for remaining top candidates)
    cand_arxiv = {}
    need_oa = []
    for n in cands:
        aid = extract_arxiv_id(n)
        if aid:
            cand_arxiv[n["id"]] = aid
        elif len(need_oa) < 120:
            need_oa.append(n)

    for i in range(0, len(need_oa), 40):
        chunk = need_oa[i : i + 40]
        sids = [n["openalex_id"].split("/")[-1] for n in chunk]
        url = f"https://api.openalex.org/works?filter=openalex:{'|'.join(sids)}&per-page=40&select=id,ids,locations"
        try:
            res = json.loads(http_get(url)).get("results", [])
            by_oa = {w["id"]: w for w in res}
            for n in chunk:
                w = by_oa.get(n["openalex_id"])
                aid = extract_arxiv_id(n, w)
                if aid:
                    cand_arxiv[n["id"]] = aid
        except Exception as e:
            print(f"  [WARN] OA arxiv lookup {i}: {e}")
        time.sleep(0.15)

    ordered_targets = [n for n in cands if n["id"] in cand_arxiv]
    print(f"Located {len(ordered_targets)} Atlas target papers with >=2 incoming edges & arXiv IDs.")

    audited_papers = []
    edge_evals = []
    new_amendments = []
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    TARGET_PAPER_CAP = 42  # target 35-42 papers (~200-300 edges)
    for n in ordered_targets:
        if len(audited_papers) >= TARGET_PAPER_CAP:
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
                    "source": e["source"],
                    "source_title": sn.get("title", "")[:80],
                    "target": nid,
                    "e0_pct": e0_share_map.get((e["source"], nid), 0.0),
                    "located": False,
                    "mention_count": 0,
                    "core_mentions": 0,
                    "bg_mentions": 0,
                    "intro_mentions": 0,
                    "weighted_score": 0.0,
                    "role_class": "R1_unlocated_in_preprint",
                    "sections_cited": [],
                    "quote": "",
                })
                continue

            matched_cnt += 1
            # Count exact anchor references to href="...#<bid>" across sections
            pat = re.compile(r'href="[^"]*#' + re.escape(bid) + r'"', re.I)
            total_m = 0
            core_m = 0
            bg_m = 0
            intro_m = 0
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
                    ctx_raw = schunk[max(0, h.start() - 220) : min(len(schunk), h.end() + 220)]
                    ctx = strip_tags(ctx_raw)
                    sub_bonus = 1.0 if SUBSTANTIVE_RE.search(ctx) else 0.0
                    w_score += sw + sub_bonus
                    if stype == "core_method_or_exp":
                        core_m += 1
                    elif stype == "background":
                        bg_m += 1
                    else:
                        intro_m += 1
                    if not best_quote or (stype == "core_method_or_exp" and len(best_quote) < 40):
                        best_quote = f"[{stitle}] {ctx[:190]}"

            if total_m == 0:
                # In bibliography but zero body anchor links found -> minimal bibliographic presence
                w_score = 0.25
                role = "E1-t_bib_only_no_body_anchor"
            elif core_m >= 1:
                role = "E1-t_core_dependency"
            elif bg_m >= 1:
                role = "E1-t_background_dependency"
            else:
                role = "E1-t_hollow_intro_only"

            raw_scores.append(w_score)
            edge_details.append({
                "source": e["source"],
                "source_title": sn.get("title", "")[:80],
                "target": nid,
                "e0_pct": e0_share_map.get((e["source"], nid), 0.0),
                "located": True,
                "bib_id": bid,
                "match_score": mscore,
                "mention_count": total_m,
                "core_mentions": core_m,
                "bg_mentions": bg_m,
                "intro_mentions": intro_m,
                "weighted_score": round(w_score, 2),
                "role_class": role,
                "sections_cited": secs_hit[:6],
                "quote": best_quote,
            })

        # Require at least 2 predecessors located in the ar5iv paper for valid E0 vs E1-t comparison
        if matched_cnt < 2:
            continue

        tot_w = sum(raw_scores) or 1.0
        for d, sc in zip(edge_details, raw_scores):
            d["e1t_pct"] = round(100.0 * sc / tot_w, 1) if d["located"] else 0.0
            d["abs_diff_pp"] = round(abs(d["e1t_pct"] - d["e0_pct"]), 1)
            edge_evals.append(d)

            if (d["source"], nid) not in already_audited_edges:
                ev_tier = "E1-t_fulltext_audited" if d["located"] else "R1_unlocated_in_preprint"
                am = {
                    "amendment_id": f"AM_E1T_20261225_{nid}_{d['source']}",
                    "target_type": "edge",
                    "target_id": f"{d['source']}->{nid}",
                    "source": d["source"],
                    "target": nid,
                    "action": "upgrade_e0_to_e1t",
                    "error_code": "E0_TO_E1T_FULLTEXT_AUDIT",
                    "evidence_tier": ev_tier,
                    "contrib_share_pct": d["e1t_pct"],
                    "mention_count": d["mention_count"],
                    "role_class": d["role_class"],
                    "sections_cited": d["sections_cited"],
                    "reason": f"Batch ar5iv E1-t audit on arXiv:{aid}: {d['mention_count']} body mentions (core={d['core_mentions']}, bg={d['bg_mentions']}, intro={d['intro_mentions']}); E0 prior {d['e0_pct']}% -> E1-t {d['e1t_pct']}%.",
                    "evidence": {
                        "source_url": src_url,
                        "arxiv_id": aid,
                        "quote": d["quote"] or f"Bib entry {d.get('bib_id', 'N/A')} unlocated in body anchors.",
                    },
                    "proposer": "ingenuity-commons-e1t-ar5iv-auditor-v1",
                    "timestamp": ts,
                }
                new_amendments.append(am)
                already_audited_edges.add((d["source"], nid))

        # Check Top-1 agreement on this paper (among located edges)
        loc_edges = [d for d in edge_details if d["located"]]
        top_e0 = max(loc_edges, key=lambda x: x["e0_pct"])["source"]
        top_e1 = max(loc_edges, key=lambda x: x["e1t_pct"])["source"]
        audited_papers.append({
            "target_id": nid,
            "title": n.get("title", "")[:90],
            "domain": n.get("domain"),
            "year": n.get("year"),
            "arxiv_id": aid,
            "source_url": src_url,
            "total_in_edges": len(edge_details),
            "located_edges": matched_cnt,
            "top1_match": top_e0 == top_e1,
        })
        print(f"  [{len(audited_papers):02d}] arXiv:{aid} | {n.get('title','')[:52]:52s} | loc={matched_cnt}/{len(edge_details)} | top1={top_e0==top_e1}")
        time.sleep(0.25)

    # Compute P1 aggregate metrics on ALL located edges!
    loc_all = [d for d in edge_evals if d["located"]]
    unloc_all = [d for d in edge_evals if not d["located"]]
    e0_vals = [d["e0_pct"] for d in loc_all]
    e1_vals = [d["e1t_pct"] for d in loc_all]
    abs_errs = [d["abs_diff_pp"] for d in loc_all]

    core_cnt = sum(1 for d in loc_all if d["role_class"] == "E1-t_core_dependency")
    bg_cnt = sum(1 for d in loc_all if d["role_class"] == "E1-t_background_dependency")
    hollow_cnt = sum(1 for d in loc_all if d["role_class"] in ("E1-t_hollow_intro_only", "E1-t_bib_only_no_body_anchor"))
    top1_agree = sum(1 for p in audited_papers if p["top1_match"])

    # E0 error on hollow citations: how much E0 over-credited intro-only/hollow citations!
    hollow_e0_mean = statistics.mean([d["e0_pct"] for d in loc_all if d["role_class"] in ("E1-t_hollow_intro_only", "E1-t_bib_only_no_body_anchor")]) if hollow_cnt else 0.0
    hollow_e1_mean = statistics.mean([d["e1t_pct"] for d in loc_all if d["role_class"] in ("E1-t_hollow_intro_only", "E1-t_bib_only_no_body_anchor")]) if hollow_cnt else 0.0

    summary = {
        "audited_papers": len(audited_papers),
        "total_edges_inspected": len(edge_evals),
        "located_e1t_edges": len(loc_all),
        "unlocated_r1_edges": len(unloc_all),
        "spearman_e0_vs_e1t": round(spearman_corr(e0_vals, e1_vals), 4),
        "pearson_e0_vs_e1t": round(pearson_corr(e0_vals, e1_vals), 4),
        "mae_percentage_points": round(statistics.mean(abs_errs), 2) if abs_errs else 0.0,
        "median_abs_err_pp": round(statistics.median(abs_errs), 2) if abs_errs else 0.0,
        "top1_agreement_pct": round(100.0 * top1_agree / max(1, len(audited_papers)), 1),
        "top1_agreement_frac": f"{top1_agree}/{len(audited_papers)}",
        "core_method_dependency_edges": core_cnt,
        "core_method_dependency_pct": round(100.0 * core_cnt / max(1, len(loc_all)), 1),
        "background_only_edges": bg_cnt,
        "hollow_intro_or_bib_only_edges": hollow_cnt,
        "hollow_citation_rate_pct": round(100.0 * hollow_cnt / max(1, len(loc_all)), 1),
        "hollow_mean_e0_share_pct": round(hollow_e0_mean, 1),
        "hollow_mean_e1t_share_pct": round(hollow_e1_mean, 1),
        "new_amendments_appended": len(new_amendments),
    }

    with open(os.path.join(OUT_DIR, "p1_ar5iv_e1t_results.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "papers": audited_papers, "edges": edge_evals}, f, ensure_ascii=False, indent=2)

    if new_amendments:
        am_path = os.path.join(AMEND_DIR, "e1t_batch_audit_20261225.jsonl")
        with open(am_path, "a", encoding="utf-8") as f:
            for am in new_amendments:
                f.write(json.dumps(am, ensure_ascii=False) + "\n")
        print(f"\nAppended {len(new_amendments)} E1-t amendments -> {am_path}")

    print("\n=== P1 BATCH ar5iv E1-t FULL-TEXT AUDIT SUMMARY ===")
    for k, v in summary.items():
        print(f"  {k:32s}: {v}")


if __name__ == "__main__":
    main()
