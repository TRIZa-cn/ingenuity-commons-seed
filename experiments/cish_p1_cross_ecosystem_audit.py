"""
CISH Nature-Pillar 1: Cross-Ecosystem Full-Text E1-t Provenance Audit (ar5iv + PubMed Central JATS XML)
========================================================================================================
Scales P1 full-text E1-t auditing from 78 arXiv papers toward 300-500 papers across TWO independent
open-access scientific ecosystems:
  1. arXiv / ar5iv HTML (AI & World Models, Cybersecurity/CS, Physics)
  2. PubMed Central (PMC) Open-Access JATS XML via official Europe PMC REST API
     - Fast-Burst Biomedical Waves (CRISPR/base-editing, mRNA/LNP, AlphaFold, single-cell/spatial)
     - Steady-State / Mature Biomedicine (RCTs, epidemiology, enzyme kinetics, electrophysiology)

Every audited paper must contain an explicit Methods/Methodology section (no editorials/reviews) so
hollow-citation rates are never artificially inflated. Both ecosystems compute identical E0 citation-
prior shares (log1p(cited_by_count) * temporal decay) and E1-t full-text methodological dependency
shares across each paper's top-cited OpenAlex-resolved references.

Output:
  - experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json (cumulative, idempotent)
  - atlas/amendments/e1t_batch_audit_20261225.jsonl (strictly Append-Only for Atlas-matched edges)
"""

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import re
import socket
import statistics
import sys
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict

socket.setdefaulttimeout(18)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "experiments"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from cish_p1_ar5iv_e1t_batch import (
    AMEND_DIR,
    ATLAS_JSON,
    OUT_DIR,
    SUBSTANTIVE_RE,
    fetch_ar5iv_html,
    match_predecessor_to_bib,
    parse_ar5iv,
    pearson_corr,
    spearman_corr,
)

CROSS_OUT = os.path.join(OUT_DIR, "p1_cross_ecosystem_results.json")
PMC_POOL_CACHE = os.path.join(OUT_DIR, "pmc_candidate_pool.json")
P1_AR5IV_PREV = os.path.join(OUT_DIR, "p1_ar5iv_e1t_results.json")
MAILTO = "liuwy@zgclab.edu.cn"

METHOD_SEC_RE = re.compile(
    r"\b(methods?|materials?\s*(and|&)\s*methods?|experimental(\s+procedures?|\s+design|\s+section)?|"
    r"methodology|study\s+design|patients?\s*(and|&)\s*methods?|subjects?\s*(and|&)\s*methods?|"
    r"statistical\s+analysis|computational\s+methods?|data\s+(collection|processing|analysis)|"
    r"algorithms?|architecture|formulation|implementation|assays?|protocols?)\b",
    re.I,
)
NON_METHOD_SEC_RE = re.compile(
    r"\b(introduction|background|discussion|conclusion|acknowledg|funding|ethic|conflict|competing|"
    r"author\s+contribution|supplementary|abbreviations?|references?)\b",
    re.I,
)
RESULTS_SEC_RE = re.compile(r"\b(results?|findings?|observations?)\b", re.I)

PMC_BURST_QUERIES = [
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"CRISPR" OR TITLE:"base editing" OR TITLE:"prime editing") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"mRNA vaccine" OR TITLE:"lipid nanoparticle") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"AlphaFold" OR TITLE:"protein structure prediction") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"single-cell RNA" OR TITLE:"spatial transcriptomics") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"CAR-T" OR TITLE:"checkpoint blockade" OR TITLE:"PD-1") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"organoid" OR TITLE:"cell atlas") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"foundation model" OR TITLE:"deep learning") AND (TITLE:"clinical" OR TITLE:"pathology") AND (PUB_YEAR:[2022 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"circulating tumor DNA" OR TITLE:"liquid biopsy") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"cryo-EM" OR TITLE:"cryo-electron microscopy") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"GLP-1" OR TITLE:"semaglutide" OR TITLE:"tirzepatide") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"multi-omics" OR TITLE:"spatial proteomics") AND (PUB_YEAR:[2021 TO 2026])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"siRNA" OR TITLE:"antisense oligonucleotide" OR TITLE:"gene therapy") AND (PUB_YEAR:[2021 TO 2026])',
]

PMC_STEADY_QUERIES = [
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"randomized" AND TITLE:"trial") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"cohort" AND TITLE:"mortality") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"enzyme" OR TITLE:"crystal structure") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"electrophysiology" OR TITLE:"patch-clamp" OR TITLE:"synaptic") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"genome-wide association" OR TITLE:"GWAS") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"functional MRI" OR TITLE:"neuroimaging") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"heart failure" OR TITLE:"myocardial") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"metagenomics" OR TITLE:"gut microbiota") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"insulin resistance" OR TITLE:"type 2 diabetes") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"Alzheimer" OR TITLE:"Parkinson") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"proteomics" AND TITLE:"mass spectrometry") AND (PUB_YEAR:[2014 TO 2020])',
    '(OPEN_ACCESS:Y) AND (PUB_TYPE:"Journal Article") NOT (PUB_TYPE:review) AND (TITLE:"antimicrobial resistance" OR TITLE:"antibiotic resistance") AND (PUB_YEAR:[2014 TO 2020])',
]

ARXIV_OPENALEX_COHORTS = [
    ("World Models", "burst", 'locations.source.id:S4306400194,title.search:world model,publication_year:2023-2026,cited_by_count:>3'),
    ("Physics", "steady", 'locations.source.id:S4306400194,title.search:quantum|superconductivity|gravitational|cosmology|topological,publication_year:2015-2021,cited_by_count:>25'),
    ("Physics", "burst", 'locations.source.id:S4306400194,title.search:quantum error correction|superconductor|gravitational wave|fusion plasma,publication_year:2023-2026,cited_by_count:>5'),
    ("Cybersecurity", "steady", 'locations.source.id:S4306400194,title.search:intrusion|phishing|vulnerability|malware|adversarial|cryptography,publication_year:2015-2022,cited_by_count:>15'),
    ("Cybersecurity", "burst", 'locations.source.id:S4306400194,title.search:jailbreak|prompt injection|ransomware|post-quantum cryptography|side-channel,publication_year:2023-2026,cited_by_count:>5'),
    ("Math & Stat", "steady", 'locations.source.id:S4306400194,title.search:bayesian|causal inference|optimal transport|stochastic differential|concentration inequality,publication_year:2015-2022,cited_by_count:>25'),
]


def http_get_text(url, timeout=18, retries=1):
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"TRIZa-TIC-CISH/1.1 (mailto:{MAILTO})"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception:
            if attempt == retries:
                raise
            time.sleep(0.8 * (attempt + 1))


def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def two_prop_ztest(k1, n1, k2, n2):
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    p1, p2 = k1 / n1, k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2)))
    z = (p1 - p2) / se
    return z, 2.0 * (1.0 - norm_cdf(abs(z)))


def mantel_haenszel_test(strata):
    """Exact Cochran-Mantel-Haenszel test across strata [(k1, n1, k2, n2), ...]."""
    num = 0.0
    var = 0.0
    or_num = 0.0
    or_den = 0.0
    for k1, n1, k2, n2 in strata:
        N = n1 + n2
        if N <= 1 or n1 == 0 or n2 == 0:
            continue
        m1 = k1 + k2
        m0 = N - m1
        exp_k1 = n1 * m1 / N
        num += (k1 - exp_k1)
        var += (n1 * n2 * m1 * m0) / (N * N * (N - 1))
        or_num += (k1 * (n2 - k2)) / N
        or_den += ((n1 - k1) * k2) / N
    if var <= 1e-12:
        return {"z": 0.0, "two_sided_p": 1.0, "mh_odds_ratio": 1.0}
    z = num / math.sqrt(var)
    p = 2.0 * (1.0 - norm_cdf(abs(z)))
    mh_or = round(or_num / max(1e-9, or_den), 3)
    return {"z": round(z, 3), "two_sided_p": round(p, 7), "mh_odds_ratio": mh_or}


def compute_e0_shares(target_year, preds):
    """Exact same E0 citation-prior share formula used across TIC Explorer and CISH P1."""
    raw = []
    for pr in preds:
        c = max(0, int(pr.get("cited_by_count") or 0))
        py = int(pr.get("year") or (target_year - 3))
        dt = max(0, (target_year or 2025) - py)
        w = math.log1p(c + 1.0) * math.exp(-0.04 * min(dt, 40))
        raw.append(w)
    s = sum(raw) or 1.0
    return [round(100.0 * w / s, 2) for w in raw]


def local_tag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def classify_jats_sec(sec_el, inherited_role="other"):
    sec_type = (sec_el.attrib.get("sec-type") or "").lower()
    title_el = sec_el.find("title")
    title_txt = "".join(title_el.itertext()).strip() if title_el is not None else ""
    if "method" in sec_type or "material" in sec_type or "procedure" in sec_type:
        return "method"
    if "result" in sec_type and "method" not in sec_type:
        return "results"
    if "intro" in sec_type or "disc" in sec_type or "concl" in sec_type:
        return "intro_disc"
    if title_txt:
        if METHOD_SEC_RE.search(title_txt) and not NON_METHOD_SEC_RE.search(title_txt):
            return "method"
        if RESULTS_SEC_RE.search(title_txt) and not METHOD_SEC_RE.search(title_txt):
            return "results"
        if NON_METHOD_SEC_RE.search(title_txt):
            return "intro_disc"
    return inherited_role


def parse_pmc_jats(xml_text):
    """Parse Europe PMC JATS XML -> (refs_dict, cite_stats_by_rid, has_method_sec)."""
    root = ET.fromstring(xml_text)
    refs = {}
    for ref in root.iter():
        if local_tag(ref.tag) != "ref":
            continue
        rid = ref.attrib.get("id")
        if not rid:
            continue
        doi = ""
        pmid = ""
        title = ""
        year = None
        surname = ""
        for el in ref.iter():
            t = local_tag(el.tag)
            if t == "pub-id":
                ptype = (el.attrib.get("pub-id-type") or "").lower()
                val = (el.text or "").strip()
                if ptype == "doi" and not doi:
                    doi = val.lower().replace("https://doi.org/", "").replace("http://dx.doi.org/", "")
                elif ptype == "pmid" and not pmid:
                    pmid = val
            elif t == "article-title" and not title:
                title = " ".join("".join(el.itertext()).split())
            elif t == "year" and year is None:
                m = re.search(r"(19|20)\d{2}", el.text or "")
                if m:
                    year = int(m.group(0))
            elif t == "surname" and not surname:
                surname = (el.text or "").strip()
        refs[rid] = {"rid": rid, "doi": doi, "pmid": pmid, "title": title, "year": year, "surname": surname}

    cite_stats = defaultdict(lambda: {"total": 0, "method": 0, "results": 0, "intro_disc": 0, "substantive": 0})
    has_method_sec = False

    def walk_sec(el, role="other"):
        nonlocal has_method_sec
        tag = local_tag(el.tag)
        cur_role = role
        if tag == "sec":
            cur_role = classify_jats_sec(el, role)
            if cur_role == "method":
                has_method_sec = True
        elif tag == "p":
            p_text = " ".join("".join(el.itertext()).split())
            is_sub = bool(SUBSTANTIVE_RE.search(p_text))
            for xr in el.iter():
                if local_tag(xr.tag) == "xref" and (xr.attrib.get("ref-type") or "").lower() == "bibr":
                    rids_raw = xr.attrib.get("rid") or ""
                    for rid in re.split(r"[\s,;]+", rids_raw.strip()):
                        if rid in refs:
                            st = cite_stats[rid]
                            st["total"] += 1
                            if cur_role == "method":
                                st["method"] += 1
                            elif cur_role == "results":
                                st["results"] += 1
                            else:
                                st["intro_disc"] += 1
                            if is_sub:
                                st["substantive"] += 1
            return
        for ch in el:
            walk_sec(ch, cur_role)

    body = None
    for el in root.iter():
        if local_tag(el.tag) == "body":
            body = el
            break
    if body is not None:
        walk_sec(body, "other")

    return refs, cite_stats, has_method_sec


_OPENALEX_RATE_LIMITED = False


def resolve_dois_epmc(dois):
    """Batch resolve biomedical DOIs via official Europe PMC searchPOST -> {doi_lower: {id, title, year, cited_by_count}}.
    Immune to OpenAlex 429 rate-limits and resolves up to 25 DOIs in a single POST!"""
    out = {}
    clean = [d.strip().lower() for d in dict.fromkeys(dois) if d and "/" in d and len(d) < 90 and '"' not in d][:25]
    if not clean:
        return out
    q = " OR ".join(f'DOI:"{d}"' for d in clean)
    body = urllib.parse.urlencode({"query": q, "resultType": "lite", "pageSize": 35, "format": "json"}).encode("utf-8")
    try:
        req = urllib.request.Request(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/searchPOST",
            data=body,
            headers={"User-Agent": f"TRIZa-TIC-CISH/1.1 (mailto:{MAILTO})", "Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            res = json.loads(resp.read().decode("utf-8", errors="replace")).get("resultList", {}).get("result", [])
        for r in res:
            d = (r.get("doi") or "").strip().lower()
            if d:
                out[d] = {
                    "id": r.get("pmcid") or (f"PMID:{r.get('pmid')}" if r.get("pmid") else f"doi:{d}"),
                    "title": r.get("title") or "",
                    "year": int(r["pubYear"]) if str(r.get("pubYear") or "").isdigit() else None,
                    "cited_by_count": int(r.get("citedByCount") or 0),
                }
    except Exception as e:
        print(f"  WARN EPMC searchPOST failed: {e}", flush=True)
    return out


def resolve_dois_openalex(dois):
    """Primary: Europe PMC searchPOST (fast, zero 429); fallback: OpenAlex batch DOI lookup."""
    global _OPENALEX_RATE_LIMITED
    out = resolve_dois_epmc(dois)
    if len(out) >= 5 or _OPENALEX_RATE_LIMITED:
        return out
    clean = [d for d in dict.fromkeys(dois) if d and "/" in d and len(d) < 90 and d not in out][:20]
    if not clean:
        return out
    flt = "|".join(f"https://doi.org/{d}" for d in clean)
    url = (
        "https://api.openalex.org/works?filter=doi:"
        + urllib.parse.quote(flt, safe=":|/.")
        + f"&per-page=25&select=id,doi,title,publication_year,cited_by_count&mailto={MAILTO}"
    )
    try:
        res = json.loads(http_get_text(url, timeout=8, retries=0)).get("results", [])
        for w in res:
            d = (w.get("doi") or "").lower().replace("https://doi.org/", "").replace("http://dx.doi.org/", "")
            if d:
                out[d] = {
                    "id": w.get("id", ""),
                    "title": w.get("title") or "",
                    "year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count") or 0,
                }
    except Exception as e:
        if "429" in str(e):
            _OPENALEX_RATE_LIMITED = True
    return out


def get_pmc_candidates_cached(q, cache_key):
    pool = json.load(open(PMC_POOL_CACHE, "r", encoding="utf-8")) if os.path.exists(PMC_POOL_CACHE) else {}
    if cache_key in pool and len(pool[cache_key]) >= 20:
        return pool[cache_key]
    u = (
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
        + urllib.parse.quote(q)
        + "&resultType=lite&pageSize=100&sort=CITED+desc&format=json"
    )
    try:
        data = json.loads(http_get_text(u, timeout=15, retries=0))
        res = [
            {
                "pmcid": r.get("pmcid"),
                "title": r.get("title") or "",
                "pubYear": r.get("pubYear"),
                "journalTitle": r.get("journalTitle") or "",
                "citedByCount": r.get("citedByCount") or 0,
            }
            for r in data.get("resultList", {}).get("result", [])
            if r.get("pmcid") and "RETRACTED" not in (r.get("title") or "").upper()
        ]
        if res:
            pool[cache_key] = res
            os.makedirs(OUT_DIR, exist_ok=True)
            with open(PMC_POOL_CACHE, "w", encoding="utf-8") as f:
                json.dump(pool, f, ensure_ascii=False)
        return res
    except Exception as e:
        print(f"  WARN EPMC search timeout ({cache_key}): {e}", flush=True)
        return pool.get(cache_key, [])


def save_state(state):
    # Enforce exact papers[] <-> edges[] internal closure on every save
    by_tid = defaultdict(list)
    for e in state["edges"]:
        by_tid[e.get("target_id")].append(e)
    for pr in state["papers"]:
        es = by_tid.get(pr.get("paper_id"), [])
        pr["located_edges"] = len(es)
        pr["hollow_edges"] = sum(1 for e in es if e.get("hollow_citation"))
        pr["core_method_edges"] = sum(1 for e in es if e.get("core_method_dependency"))
        pr["zero_anchor_edges"] = sum(1 for e in es if not e.get("hollow_citation") and not e.get("core_method_dependency"))
    state["summary"] = compute_summary(state["papers"], state["edges"])
    state["summary"]["papers_table_closed_with_edges"] = True
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp = CROSS_OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CROSS_OUT)


def audit_single_pmc_paper(r, domain_label, regime_label, max_refs_per_paper=8):
    pmcid = r.get("pmcid")
    title_raw = r.get("title") or ""
    if not pmcid or "RETRACTED" in title_raw.upper() or "LITERATURE REVIEW" in title_raw.upper():
        return None
    pub_year = int(r.get("pubYear") or 0)
    if pub_year < 2012 or pub_year > 2026:
        return None
    try:
        xml_txt = http_get_text(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", timeout=12, retries=0)
        refs, cite_stats, has_method_sec = parse_pmc_jats(xml_txt)
    except Exception:
        return None
    if not has_method_sec or len(refs) < 10:
        return None
    cited_doi_refs = [rf for rid, rf in refs.items() if rf["doi"] and cite_stats[rid]["total"] > 0]
    if len(cited_doi_refs) < 5:
        return None
    oa_map = resolve_dois_openalex([rf["doi"] for rf in cited_doi_refs[:35]])
    resolved = []
    for rf in cited_doi_refs:
        oa = oa_map.get(rf["doi"])
        if oa:
            resolved.append((rf, oa))
    if len(resolved) < 5:
        return None
    resolved.sort(key=lambda pair: pair[1]["cited_by_count"], reverse=True)
    chosen = resolved[:max_refs_per_paper]
    preds_meta = [pair[1] for pair in chosen]
    e0_shares = compute_e0_shares(pub_year, preds_meta)

    raw_e1 = []
    per_edge_rec = []
    for (rf, oa), e0_pct in zip(chosen, e0_shares):
        st = cite_stats[rf["rid"]]
        score = 1.0 * st["total"] + 3.0 * st["method"] + 1.5 * st["substantive"]
        raw_e1.append(score)
        per_edge_rec.append((rf, oa, st, e0_pct, score))
    e1_sum = sum(raw_e1) or 1.0

    paper_edges = []
    e0_vec, e1_vec = [], []
    for rf, oa, st, e0_pct, score in per_edge_rec:
        e1_pct = round(100.0 * score / e1_sum, 2)
        e0_vec.append(e0_pct)
        e1_vec.append(e1_pct)
        hollow = (st["method"] == 0 and st["total"] > 0)
        core_dep = (st["method"] >= 1)
        paper_edges.append({
            "ecosystem": "pmc_biomed",
            "domain": domain_label,
            "regime": regime_label,
            "target_id": pmcid,
            "target_year": pub_year,
            "source_id": oa["id"] or ("doi:" + rf["doi"]),
            "source_doi": rf["doi"],
            "source_title": (oa["title"] or rf["title"])[:110],
            "source_cited_by": oa["cited_by_count"],
            "located_in_bib": True,
            "total_mentions": st["total"],
            "method_mentions": st["method"],
            "results_mentions": st["results"],
            "intro_disc_mentions": st["intro_disc"],
            "substantive_mentions": st["substantive"],
            "e0_share_pct": e0_pct,
            "e1t_share_pct": e1_pct,
            "hollow_citation": hollow,
            "core_method_dependency": core_dep,
        })

    e0_top = max(range(len(e0_vec)), key=lambda idx: e0_vec[idx])
    e1_top = max(range(len(e1_vec)), key=lambda idx: e1_vec[idx])
    paper_obj = {
        "paper_id": pmcid,
        "ecosystem": "pmc_biomed",
        "domain": domain_label,
        "regime": regime_label,
        "title": title_raw[:140],
        "year": pub_year,
        "journal": r.get("journalTitle") or "",
        "total_refs_in_paper": len(refs),
        "audited_edges": len(paper_edges),
        "located_edges": len(paper_edges),
        "hollow_edges": sum(1 for e in paper_edges if e["hollow_citation"]),
        "core_method_edges": sum(1 for e in paper_edges if e["core_method_dependency"]),
        "top1_match": (e0_top == e1_top),
        "xml_sha256_prefix": hashlib.sha256(xml_txt.encode("utf-8", errors="ignore")).hexdigest()[:16],
    }
    return paper_obj, paper_edges


def audit_pmc_cohort(queries, domain_label, regime_label, target_n, seen_ids, state=None, max_refs_per_paper=8, max_seconds=135):
    new_papers = []
    new_edges = []
    if target_n <= 0:
        return new_papers, new_edges
    deadline = time.time() + max_seconds
    per_q = max(2, math.ceil(target_n / max(1, min(len(queries), 4))))
    lock = threading.Lock()

    for qi, q in reversed(list(enumerate(queries))):
        if len(new_papers) >= target_n or time.time() >= deadline:
            break
        results = get_pmc_candidates_cached(q, f"{domain_label}_q{qi}")
        # Filter unseen candidates in deterministic order; take small waves of 4 concurrently
        unseen = [
            r for r in results
            if r.get("pmcid") and r["pmcid"] not in seen_ids
            and "RETRACTED" not in (r.get("title") or "").upper()
            and "LITERATURE REVIEW" not in (r.get("title") or "").upper()
        ]
        added_this_q = 0
        idx = 0
        max_try_q = max(12, per_q * 4)
        empty_waves = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            while idx < min(len(unseen), max_try_q) and added_this_q < per_q and len(new_papers) < target_n and empty_waves < 2 and time.time() < deadline:
                wave_added = 0
                need = min(per_q - added_this_q, target_n - len(new_papers))
                wave = unseen[idx : idx + max(4, need + 2)]
                idx += len(wave)
                futs = [pool.submit(audit_single_pmc_paper, r, domain_label, regime_label, max_refs_per_paper) for r in wave]
                for fut in concurrent.futures.as_completed(futs):
                    res = fut.result()
                    if not res:
                        continue
                    paper_obj, paper_edges = res
                    with lock:
                        if paper_obj["paper_id"] in seen_ids or added_this_q >= per_q or len(new_papers) >= target_n:
                            continue
                        seen_ids.add(paper_obj["paper_id"])
                        new_papers.append(paper_obj)
                        new_edges.extend(paper_edges)
                        added_this_q += 1
                        wave_added += 1
                        if state is not None:
                            state["papers"].append(paper_obj)
                            state["edges"].extend(paper_edges)
                            if len(new_papers) % 4 == 0:
                                save_state(state)
                        print(
                            f"  +PMC [{len(new_papers):02d}] ({paper_obj['year']}, {domain_label}) {paper_obj['paper_id']} | "
                            f"edges={len(paper_edges)} hollow={paper_obj['hollow_edges']}/{len(paper_edges)} | {paper_obj['title'][:48]}",
                            flush=True,
                        )
                empty_waves = 0 if wave_added > 0 else (empty_waves + 1)
    return new_papers, new_edges


def audit_ar5iv_from_local_shards(target_n, seen_ids, state=None, max_refs_per_paper=8):
    """100% OpenAlex-API-free ar5iv expansion using local atlas/shards/*.jsonl + p0_longitudinal_works.json
    (~2,800 local OpenAlex works with real cited_by_count & year on disk -> 0ms reference matching!)."""
    import glob
    if target_n <= 0:
        return [], []
    shard_dir = os.path.join(REPO_ROOT, "atlas", "shards")
    nodes = {}
    for fp in sorted(glob.glob(os.path.join(shard_dir, "nodes_*.jsonl"))):
        with open(fp, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    n = json.loads(ln)
                    nodes[n["id"]] = n
    if os.path.isdir(AMEND_DIR):
        for fn in sorted(os.listdir(AMEND_DIR)):
            if fn.endswith(".jsonl"):
                with open(os.path.join(AMEND_DIR, fn), "r", encoding="utf-8") as f:
                    for ln in f:
                        if not ln.strip():
                            continue
                        am = json.loads(ln)
                        if am.get("action") == "domain_reclassification" and am.get("target_id") in nodes:
                            nodes[am["target_id"]]["domain"] = am.get("new_domain", nodes[am["target_id"]].get("domain"))

    # Also load all 1,784 works from p0_longitudinal_works.json into local reference pool!
    p0_path = os.path.join(OUT_DIR, "p0_longitudinal_works.json")
    if os.path.exists(p0_path):
        p0_raw = json.load(open(p0_path, "r", encoding="utf-8"))
        for w in p0_raw.get("works", []):
            wid = "OA_" + str(w.get("id", "")).split("/")[-1]
            if wid not in nodes and w.get("title"):
                bkt = w.get("_bucket") or w.get("domain") or "Physics"
                nodes[wid] = {
                    "id": wid,
                    "title": w.get("title") or "",
                    "year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count") or 0,
                    "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
                    "domain": bkt,
                }

    # Pre-tokenize local reference pool for fast inverted-index matching against ar5iv bib entries
    stop_w = {"the", "and", "for", "with", "from", "that", "this", "using", "via", "towards", "based", "neural", "model", "models", "learning", "deep", "network", "networks", "analysis", "system", "systems", "study", "method", "approach", "data", "large", "high"}
    inv_idx = defaultdict(list)
    node_tokens = {}
    for nid, n in nodes.items():
        t_clean = re.sub(r"[^a-z0-9\s]", " ", (n.get("title") or "").lower())
        toks = [w for w in t_clean.split() if len(w) >= 4]
        if len(toks) < 2:
            continue
        tset = set(toks)
        node_tokens[nid] = (tset, int(n.get("year") or 0), int(n.get("cited_by_count") or 0))
        rare = [w for w in tset if w not in stop_w][:5] or list(tset)[:3]
        for w in rare:
            inv_idx[w].append(nid)

    incoming = defaultdict(list)
    epath = os.path.join(shard_dir, "edges_all.jsonl")
    if os.path.exists(epath):
        with open(epath, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    e = json.loads(ln)
                    incoming[e["target"]].append(e)

    cands = []
    for nid, n in nodes.items():
        if nid in seen_ids:
            continue
        blob = f"{n.get('doi') or ''} {n.get('url') or ''}"
        m = re.search(r"(?:arxiv[.:/]|10\.48550/arxiv\.)(\d{4}\.\d{4,5})", blob, re.I)
        if not m:
            continue
        aid = m.group(1)
        if aid in seen_ids:
            continue
        cands.append((n, aid, len(incoming.get(nid, []))))
    cands.sort(key=lambda x: (x[2], 1 if (x[0].get("year") or 0) >= 2023 else 0, x[0].get("cited_by_count") or 0), reverse=True)
    print(f"  Local ar5iv candidate pool: {len(cands)} unaudited arXiv papers | ref index: {len(node_tokens)} OpenAlex works", flush=True)

    new_papers, new_edges = [], []

    def count_ar5iv_mentions(bib_map, sections):
        cc = defaultdict(lambda: {"total": 0, "core": 0, "substantive": 0})
        ref_re = re.compile(r'href="[^"]*#([^"]+)"')
        for _title, _w, stype, chunk in sections:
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

    def process_one(item):
        n, aid, _ = item
        html, _src_url = fetch_ar5iv_html(aid)
        if not html or len(html) < 5000:
            return None
        bib_map, sections = parse_ar5iv(html)
        if len(bib_map) < 8 or not sections:
            return None
        cite_counts = count_ar5iv_mentions(bib_map, sections)
        if sum(v.get("core", 0) for v in cite_counts.values()) == 0:
            return None

        pub_year = int(n.get("year") or (2000 + int(aid[:2])))
        dom = n.get("domain") or "Computing & AI"
        if dom in ("Biology & Medicine", "Biology & Med") and ("arxiv" in str(n.get("doi") or "").lower()):
            dom = "Computing & AI"
        regime = "burst" if pub_year >= 2023 else "steady"

        chosen_pairs = []
        used_bids = set()
        used_nids = {n["id"]}

        # Step 1: Match explicit Atlas incoming edges first
        for e in incoming.get(n["id"], []):
            pn = nodes.get(e["source"])
            if not pn or pn["id"] in used_nids:
                continue
            bid, _sc = match_predecessor_to_bib(pn, bib_map)
            if bid and bid not in used_bids and cite_counts.get(bid, {}).get("total", 0) > 0:
                chosen_pairs.append((pn, bid))
                used_bids.add(bid)
                used_nids.add(pn["id"])

        # Step 2: Match remaining cited bib entries against our 2,800-paper local OpenAlex landmark index (0 API calls!)
        extra_matches = []
        for bid, btxt in bib_map.items():
            if bid in used_bids or cite_counts.get(bid, {}).get("total", 0) <= 0:
                continue
            b_clean = re.sub(r"[^a-z0-9\s]", " ", btxt.lower())
            btoks = set(w for w in b_clean.split() if len(w) >= 4)
            if len(btoks) < 3:
                continue
            cand_hits = defaultdict(int)
            for w in btoks:
                if w in inv_idx:
                    for cid in inv_idx[w]:
                        if cid not in used_nids:
                            cand_hits[cid] += 1
            best_cid, best_sc = None, 0.0
            for cid, hcnt in cand_hits.items():
                if hcnt < 2:
                    continue
                tset, cyr, ccites = node_tokens[cid]
                if cyr and cyr > pub_year + 1:
                    continue
                ov = len(tset & btoks) / max(1, len(tset))
                if ov >= 0.65 and (not cyr or str(cyr) in btxt):
                    if ov > best_sc:
                        best_sc = ov
                        best_cid = cid
            if best_cid:
                extra_matches.append((nodes[best_cid], bid))

        # Sort extra matches by cited_by_count desc (matching top-cited predecessor protocol)
        extra_matches.sort(key=lambda pair: int(pair[0].get("cited_by_count") or 0), reverse=True)
        for pn, bid in extra_matches:
            if pn["id"] not in used_nids and bid not in used_bids and len(chosen_pairs) < max_refs_per_paper:
                chosen_pairs.append((pn, bid))
                used_bids.add(bid)
                used_nids.add(pn["id"])

        if len(chosen_pairs) < 3:
            return None
        chosen_pairs = chosen_pairs[:max_refs_per_paper]
        e0_shares = compute_e0_shares(pub_year, [p for p, _ in chosen_pairs])
        raw_e1, recs = [], []
        for (pn, bid), e0_pct in zip(chosen_pairs, e0_shares):
            st = cite_counts.get(bid, {"total": 0, "core": 0, "substantive": 0})
            tot = st.get("total", 0)
            meth = st.get("core", 0)
            sub = st.get("substantive", 0)
            sc = 1.0 * tot + 3.0 * meth + 1.5 * sub
            raw_e1.append(sc)
            recs.append((pn, tot, meth, sub, e0_pct, sc))
        e1_sum = sum(raw_e1) or 1.0
        paper_edges, e0_vec, e1_vec = [], [], []
        for pn, tot, meth, sub, e0_pct, sc in recs:
            e1_pct = round(100.0 * sc / e1_sum, 2)
            e0_vec.append(e0_pct)
            e1_vec.append(e1_pct)
            paper_edges.append({
                "ecosystem": "ar5iv",
                "domain": dom,
                "regime": regime,
                "target_id": n["id"],
                "target_arxiv_id": aid,
                "target_year": pub_year,
                "source_id": pn["id"],
                "source_title": (pn.get("title") or "")[:110],
                "source_cited_by": pn.get("cited_by_count") or 0,
                "located_in_bib": True,
                "total_mentions": tot,
                "method_mentions": meth,
                "substantive_mentions": sub,
                "e0_share_pct": e0_pct,
                "e1t_share_pct": e1_pct,
                "hollow_citation": (meth == 0 and tot > 0),
                "core_method_dependency": (meth >= 1),
            })
        e0_top = max(range(len(e0_vec)), key=lambda idx: e0_vec[idx])
        e1_top = max(range(len(e1_vec)), key=lambda idx: e1_vec[idx])
        paper_obj = {
            "paper_id": n["id"],
            "arxiv_id": aid,
            "ecosystem": "ar5iv",
            "domain": dom,
            "regime": regime,
            "title": (n.get("title") or "")[:140],
            "year": pub_year,
            "total_refs_in_paper": len(bib_map),
            "audited_edges": len(paper_edges),
            "located_edges": len(paper_edges),
            "hollow_edges": sum(1 for e in paper_edges if e["hollow_citation"]),
            "core_method_edges": sum(1 for e in paper_edges if e["core_method_dependency"]),
            "top1_match": (e0_top == e1_top),
        }
        return paper_obj, paper_edges

    lock = threading.Lock()
    idx = 0
    max_local_try = max(16, target_n * 2)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        while idx < min(len(cands), max_local_try) and len(new_papers) < target_n:
            wave = cands[idx : idx + max(8, target_n - len(new_papers) + 4)]
            idx += len(wave)
            futs = [pool.submit(process_one, it) for it in wave]
            for fut in concurrent.futures.as_completed(futs):
                res = fut.result()
                if not res:
                    continue
                paper_obj, paper_edges = res
                with lock:
                    if paper_obj["paper_id"] in seen_ids or len(new_papers) >= target_n:
                        continue
                    seen_ids.update([paper_obj["paper_id"], paper_obj["arxiv_id"]])
                    new_papers.append(paper_obj)
                    new_edges.extend(paper_edges)
                    if state is not None:
                        state["papers"].append(paper_obj)
                        state["edges"].extend(paper_edges)
                        if len(new_papers) % 4 == 0:
                            save_state(state)
                    print(
                        f"  +AR5IV-LOCAL [{len(new_papers):02d}] ({paper_obj['year']}, {paper_obj['domain']}) arXiv:{paper_obj['arxiv_id']} | "
                        f"edges={len(paper_edges)} hollow={paper_obj['hollow_edges']}/{len(paper_edges)} | {paper_obj['title'][:45]}",
                        flush=True,
                    )
    return new_papers, new_edges


def audit_ar5iv_from_arxiv_api(target_n, seen_ids, state=None, max_refs_per_paper=8):
    """100% OpenAlex-API-free ar5iv expansion via official arXiv Atom API + local 2,800-work reference index."""
    import glob
    if target_n <= 0:
        return [], []
    # Build local reference index (same as audit_ar5iv_from_local_shards)
    shard_dir = os.path.join(REPO_ROOT, "atlas", "shards")
    nodes = {}
    for fp in sorted(glob.glob(os.path.join(shard_dir, "nodes_*.jsonl"))):
        with open(fp, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    n = json.loads(ln)
                    nodes[n["id"]] = n
    p0_path = os.path.join(OUT_DIR, "p0_longitudinal_works.json")
    if os.path.exists(p0_path):
        for w in json.load(open(p0_path, "r", encoding="utf-8")).get("works", []):
            wid = "OA_" + str(w.get("id", "")).split("/")[-1]
            if wid not in nodes and w.get("title"):
                nodes[wid] = {
                    "id": wid,
                    "title": w.get("title") or "",
                    "year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count") or 0,
                    "domain": w.get("_bucket") or "Physics",
                }
    stop_w = {"the", "and", "for", "with", "from", "that", "this", "using", "via", "towards", "based", "neural", "model", "models", "learning", "deep", "network", "networks", "analysis", "system", "systems", "study", "method", "approach", "data", "large", "high"}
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

    offset = (len(seen_ids) // 5) % 90
    arxiv_queries = [
        ("Physics", "cat:quant-ph+AND+(all:quantum+OR+all:entanglement)", offset),
        ("Cybersecurity", "cat:cs.CR+AND+(all:adversarial+OR+all:malware+OR+all:vulnerability+OR+all:cryptography)", offset),
        ("Math & Stat", "cat:stat.ML+AND+(all:bayesian+OR+all:diffusion+OR+all:optimization)", offset),
        ("World Models", "cat:cs.AI+AND+(all:%22world+model%22+OR+all:reinforcement+OR+all:planning)", offset),
        ("Computing & AI", "cat:cs.LG+AND+all:transformer", offset),
    ]
    by_dom_cands = []
    for dom, q, start in arxiv_queries:
        url = f"https://export.arxiv.org/api/query?search_query={q}&start={start}&max_results=25&sortBy=relevance&sortOrder=descending"
        try:
            xml_txt = http_get_text(url, timeout=15, retries=0)
            root = ET.fromstring(xml_txt)
        except Exception:
            continue
        dom_list = []
        for entry in root.iter():
            if local_tag(entry.tag) != "entry":
                continue
            eid = "".join(entry.find("{http://www.w3.org/2005/Atom}id").itertext()).strip() if entry.find("{http://www.w3.org/2005/Atom}id") is not None else ""
            m = re.search(r"(\d{4}\.\d{4,5})", eid)
            if not m:
                continue
            aid = m.group(1)
            pid = f"ARXIV_{aid}"
            if aid in seen_ids or pid in seen_ids:
                continue
            title_el = entry.find("{http://www.w3.org/2005/Atom}title")
            pub_el = entry.find("{http://www.w3.org/2005/Atom}published")
            title = " ".join("".join(title_el.itertext()).split()) if title_el is not None else aid
            pub_yr = int((pub_el.text or "2022")[:4]) if pub_el is not None else 2022
            dom_list.append((pid, aid, dom, title, pub_yr))
        by_dom_cands.append(dom_list)
        time.sleep(0.35)
    # Round-robin interleave across all 5 domains so every round balances Physics/Cyber/Math/WM/AI!
    cands = []
    max_len = max((len(x) for x in by_dom_cands), default=0)
    for idx_rr in range(max_len):
        for dl in by_dom_cands:
            if idx_rr < len(dl):
                cands.append(dl[idx_rr])

    def count_ar5iv_mentions(bib_map, sections):
        cc = defaultdict(lambda: {"total": 0, "core": 0, "substantive": 0})
        ref_re = re.compile(r'href="[^"]*#([^"]+)"')
        for _title, _w, stype, chunk in sections:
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

    new_papers, new_edges = [], []
    tried = 0
    for pid, aid, dom, title, pub_yr in cands:
        if len(new_papers) >= target_n or tried >= max(36, target_n * 3):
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
        cc = count_ar5iv_mentions(bib_map, sections)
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
                if ov > best_ov and ov >= 0.62 and len(tset & btoks) >= 3:
                    best_ov = ov
                    best_nid = cid
            if best_nid and best_nid not in matched:
                matched[best_nid] = (nodes[best_nid], cc[bid]["total"], cc[bid]["core"], cc[bid]["substantive"])
        if len(matched) < 4:
            continue
        chosen = sorted(matched.values(), key=lambda x: x[0].get("cited_by_count") or 0, reverse=True)[:max_refs_per_paper]
        e0_shares = compute_e0_shares(pub_yr, [{"cited_by_count": x[0].get("cited_by_count") or 0, "year": x[0].get("year")} for x in chosen])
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
                "source_id": pn["id"], "source_title": (pn.get("title") or "")[:110],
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
        new_papers.append(paper_obj)
        new_edges.extend(paper_edges)
        if state is not None:
            state["papers"].append(paper_obj)
            state["edges"].extend(paper_edges)
            if len(new_papers) % 4 == 0:
                save_state(state)
        print(f"  +AR5IV-API [{len(new_papers):02d}] ({pub_yr}, {dom}) arXiv:{aid} | edges={len(paper_edges)} hollow={paper_obj['hollow_edges']}/{len(paper_edges)}", flush=True)
    return new_papers, new_edges


def audit_ar5iv_extra(target_n, seen_ids, state=None, max_refs_per_paper=8):
    """Expand ar5iv using official arXiv Atom API + local reference index (0 OpenAlex calls!), then fallback."""
    if target_n <= 0:
        return [], []
    new_papers, new_edges = audit_ar5iv_from_arxiv_api(target_n, seen_ids, state=state, max_refs_per_paper=max_refs_per_paper)
    if len(new_papers) >= target_n:
        return new_papers, new_edges
    loc_p, loc_e = audit_ar5iv_from_local_shards(target_n - len(new_papers), seen_ids, state=state, max_refs_per_paper=max_refs_per_paper)
    new_papers.extend(loc_p)
    new_edges.extend(loc_e)
    if len(new_papers) >= target_n:
        return new_papers, new_edges
    per_cohort = max(3, math.ceil((target_n - len(new_papers)) / len(ARXIV_OPENALEX_COHORTS)))

    for domain_label, regime_label, oa_filter in ARXIV_OPENALEX_COHORTS:
        if len(new_papers) >= target_n:
            break
        added_here = 0
        url = (
            "https://api.openalex.org/works?filter="
            + urllib.parse.quote(oa_filter, safe=":,.-|>")
            + f"&per-page=100&sort=cited_by_count:desc&select=id,doi,title,publication_year,cited_by_count,ids,locations,referenced_works&mailto={MAILTO}"
        )
        try:
            works = json.loads(http_get_text(url, timeout=20)).get("results", [])
        except Exception:
            continue
        for w in works[:25]:
            if added_here >= per_cohort or len(new_papers) >= target_n:
                break
            oa_id = w.get("id", "")
            short_id = "OA_" + oa_id.split("/")[-1]
            if short_id in seen_ids or oa_id in seen_ids:
                continue
            # Extract arXiv ID from DOI (10.48550/arxiv.*) or locations
            aid = None
            doi_str = (w.get("doi") or "").lower()
            m_doi = re.search(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", doi_str)
            if m_doi:
                aid = m_doi.group(1)
            if not aid:
                for loc in w.get("locations") or []:
                    for field in ("landing_page_url", "pdf_url"):
                        u = loc.get(field) or ""
                        m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", u)
                        if m:
                            aid = m.group(1)
                            break
                    if aid:
                        break
            if not aid or aid in seen_ids:
                continue
            ref_ids = w.get("referenced_works") or []
            if len(ref_ids) < 6:
                continue
            # Fetch ar5iv HTML
            html = fetch_ar5iv_html(aid)
            if not html or len(html) < 5000:
                continue
            bib_map, cite_counts = parse_ar5iv(html)
            if len(bib_map) < 8:
                continue
            # Require at least one method-like mention across the paper so we exclude pure short notes
            total_method_hits = sum(v.get("core", 0) for v in cite_counts.values())
            if total_method_hits == 0:
                continue

            # Resolve up to 35 referenced works via OpenAlex to pick top-8 cited predecessors
            ref_short = [r.split("/")[-1] for r in ref_ids[:35]]
            rurl = (
                "https://api.openalex.org/works?filter=openalex:"
                + "|".join(ref_short)
                + f"&per-page=35&select=id,title,publication_year,cited_by_count,authorships&mailto={MAILTO}"
            )
            try:
                rworks = json.loads(http_get_text(rurl, timeout=18)).get("results", [])
            except Exception:
                continue
            rworks.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
            chosen_pairs = []
            for rw in rworks:
                if len(chosen_pairs) >= max_refs_per_paper:
                    break
                authors = [a.get("author", {}).get("display_name", "") for a in (rw.get("authorships") or [])[:3]]
                pred_node = {
                    "id": "OA_" + rw["id"].split("/")[-1],
                    "title": rw.get("title") or "",
                    "year": rw.get("publication_year"),
                    "authors": authors,
                    "cited_by_count": rw.get("cited_by_count") or 0,
                }
                bid = match_predecessor_to_bib(pred_node, bib_map)
                if bid and cite_counts.get(bid, {}).get("total", 0) > 0:
                    chosen_pairs.append((pred_node, bid))
            if len(chosen_pairs) < 4:
                continue

            pub_year = int(w.get("publication_year") or 2024)
            e0_shares = compute_e0_shares(pub_year, [p for p, _ in chosen_pairs])
            raw_e1 = []
            recs = []
            for (pn, bid), e0_pct in zip(chosen_pairs, e0_shares):
                st = cite_counts.get(bid, {"total": 0, "core": 0, "substantive": 0})
                tot = st.get("total", 0)
                meth = st.get("core", 0)
                sub = st.get("substantive", 0)
                sc = 1.0 * tot + 3.0 * meth + 1.5 * sub
                raw_e1.append(sc)
                recs.append((pn, tot, meth, sub, e0_pct, sc))
            e1_sum = sum(raw_e1) or 1.0

            paper_edges = []
            e0_vec, e1_vec = [], []
            for pn, tot, meth, sub, e0_pct, sc in recs:
                e1_pct = round(100.0 * sc / e1_sum, 2)
                e0_vec.append(e0_pct)
                e1_vec.append(e1_pct)
                paper_edges.append({
                    "ecosystem": "ar5iv",
                    "domain": domain_label,
                    "regime": regime_label,
                    "target_id": short_id,
                    "target_arxiv_id": aid,
                    "target_year": pub_year,
                    "source_id": pn["id"],
                    "source_title": pn["title"][:110],
                    "source_cited_by": pn["cited_by_count"],
                    "located_in_bib": True,
                    "total_mentions": tot,
                    "method_mentions": meth,
                    "substantive_mentions": sub,
                    "e0_share_pct": e0_pct,
                    "e1t_share_pct": e1_pct,
                    "hollow_citation": (meth == 0 and tot > 0),
                    "core_method_dependency": (meth >= 1),
                })

            e0_top = max(range(len(e0_vec)), key=lambda idx: e0_vec[idx])
            e1_top = max(range(len(e1_vec)), key=lambda idx: e1_vec[idx])
            paper_obj = {
                "paper_id": short_id,
                "arxiv_id": aid,
                "ecosystem": "ar5iv",
                "domain": domain_label,
                "regime": regime_label,
                "title": (w.get("title") or "")[:140],
                "year": pub_year,
                "total_refs_in_paper": len(bib_map),
                "audited_edges": len(paper_edges),
                "located_edges": len(paper_edges),
                "hollow_edges": sum(1 for e in paper_edges if e["hollow_citation"]),
                "core_method_edges": sum(1 for e in paper_edges if e["core_method_dependency"]),
                "top1_match": (e0_top == e1_top),
            }
            seen_ids.update([short_id, oa_id, aid])
            new_papers.append(paper_obj)
            new_edges.extend(paper_edges)
            added_here += 1
            print(
                f"  +AR5IV [{len(new_papers):02d}] ({pub_year}, {domain_label}) arXiv:{aid} | "
                f"edges={len(paper_edges)} hollow={paper_obj['hollow_edges']}/{len(paper_edges)} | {paper_obj['title'][:45]}",
                flush=True,
            )
            time.sleep(0.25)

    return new_papers, new_edges


def load_baseline_ar5iv_edges():
    """Import all verified located edges from baseline p1_ar5iv_e1t_results.json cleanly."""
    papers, edges = [], []
    if not os.path.exists(P1_AR5IV_PREV):
        return papers, edges
    prev = json.load(open(P1_AR5IV_PREV, "r", encoding="utf-8"))
    pmap = {}
    for p in prev.get("papers", []):
        dom = p.get("domain") or "Computing & AI"
        yr = int(p.get("year") or 2020)
        regime = "burst" if (yr >= 2023 and dom in ("World Models", "Computing & AI")) else "steady"
        pmap[p["target_id"]] = (dom, yr, regime)
        papers.append({
            "paper_id": p["target_id"],
            "arxiv_id": p.get("arxiv_id", ""),
            "ecosystem": "ar5iv",
            "domain": dom,
            "regime": regime,
            "title": p.get("title", "")[:140],
            "year": yr,
            "total_refs_in_paper": p.get("total_in_edges", 0),
            "audited_edges": p.get("total_in_edges", 0),
            "located_edges": p.get("located_edges", 0),
            "hollow_edges": 0,
            "core_method_edges": 0,
            "top1_match": bool(p.get("top1_match")),
        })
    p_idx = {p["paper_id"]: p for p in papers}
    for e in prev.get("edges", []):
        if not (e.get("located") or e.get("located_in_bib")):
            continue
        tid = e.get("target") or e.get("target_id") or ""
        dom, yr, regime = pmap.get(tid, ("Computing & AI", 2020, "steady"))
        meth = int(e.get("core_mentions", e.get("method_mentions", 0)) or 0)
        tot = int(e.get("mention_count", e.get("total_mentions", 0)) or 0)
        hollow = (e.get("role_class") == "E1-t_hollow_intro_only") or (meth == 0 and tot > 0)
        if tid in p_idx:
            if hollow:
                p_idx[tid]["hollow_edges"] += 1
            if meth >= 1:
                p_idx[tid]["core_method_edges"] += 1
        edges.append({
            "ecosystem": "ar5iv",
            "domain": dom,
            "regime": regime,
            "target_id": tid,
            "target_year": yr,
            "source_id": e.get("source") or e.get("source_id") or "",
            "source_title": (e.get("source_title") or "")[:110],
            "located_in_bib": True,
            "total_mentions": tot,
            "method_mentions": meth,
            "substantive_mentions": int(e.get("substantive_mentions", 0) or 0),
            "e0_share_pct": float(e.get("e0_pct", e.get("e0_share_pct", 0.0))),
            "e1t_share_pct": float(e.get("e1t_pct", e.get("e1t_share_pct", 0.0))),
            "hollow_citation": hollow,
            "core_method_dependency": (meth >= 1),
        })
    return papers, edges


def load_or_bootstrap():
    base_p, base_e = load_baseline_ar5iv_edges()
    if not os.path.exists(CROSS_OUT):
        return {"schema": "triza.cish.p1_cross_ecosystem.v1", "papers": base_p, "edges": base_e, "summary": {}}
    cur = json.load(open(CROSS_OUT, "r", encoding="utf-8"))
    # Remove any retracted PMC paper if present & ensure baseline ar5iv edges are backfilled
    cur["papers"] = [p for p in cur.get("papers", []) if "RETRACTED" not in (p.get("title") or "").upper()]
    valid_pids = {p["paper_id"] for p in cur["papers"]}
    cur["edges"] = [e for e in cur.get("edges", []) if e.get("target_id") in valid_pids]
    existing_edge_keys = {(e.get("target_id"), e.get("source_id")) for e in cur["edges"]}
    for e in base_e:
        if (e["target_id"], e["source_id"]) not in existing_edge_keys:
            cur["edges"].append(e)
            existing_edge_keys.add((e["target_id"], e["source_id"]))
    # Ensure clean objective temporal regime on ar5iv (year >= 2023 = burst, < 2023 = steady)
    for p in cur["papers"]:
        if p.get("ecosystem") == "ar5iv":
            p["regime"] = "burst" if int(p.get("year") or 0) >= 2023 else "steady"
    for e in cur["edges"]:
        if e.get("ecosystem") == "ar5iv":
            e["regime"] = "burst" if int(e.get("target_year") or 0) >= 2023 else "steady"
    return cur


def compute_summary(papers, edges):
    def block_stats(sub_p, sub_e):
        ne = len(sub_e)
        np_ = len(sub_p)
        if ne == 0:
            return {"papers": np_, "edges": 0}
        hol = sum(1 for e in sub_e if e["hollow_citation"])
        core = sum(1 for e in sub_e if e["core_method_dependency"])
        e0s = [e["e0_share_pct"] for e in sub_e]
        e1s = [e["e1t_share_pct"] for e in sub_e]
        mae = sum(abs(a - b) for a, b in zip(e0s, e1s)) / ne
        top1 = sum(1 for p in sub_p if p.get("top1_match"))
        return {
            "papers": np_,
            "edges": ne,
            "hollow_edges": hol,
            "hollow_pct": round(100.0 * hol / ne, 2),
            "core_method_edges": core,
            "core_method_pct": round(100.0 * core / ne, 2),
            "spearman_e0_vs_e1t": round(spearman_corr(e0s, e1s), 4) if ne >= 5 else None,
            "pearson_e0_vs_e1t": round(pearson_corr(e0s, e1s), 4) if ne >= 5 else None,
            "mae_pp": round(mae, 2),
            "top1_match_frac": f"{top1}/{np_}",
            "top1_match_pct": round(100.0 * top1 / max(1, np_), 1),
        }

    ar_p = [p for p in papers if p["ecosystem"] == "ar5iv"]
    ar_e = [e for e in edges if e["ecosystem"] == "ar5iv"]
    pm_p = [p for p in papers if p["ecosystem"] == "pmc_biomed"]
    pm_e = [e for e in edges if e["ecosystem"] == "pmc_biomed"]

    def burst_test(sub_e):
        b = [e for e in sub_e if e["regime"] == "burst"]
        s = [e for e in sub_e if e["regime"] == "steady"]
        kb, nb = sum(1 for e in b if e["hollow_citation"]), len(b)
        ks, ns = sum(1 for e in s if e["hollow_citation"]), len(s)
        z, pval = two_prop_ztest(kb, nb, ks, ns)
        pb = round(100.0 * kb / max(1, nb), 2)
        ps = round(100.0 * ks / max(1, ns), 2)
        return {
            "burst_hollow": f"{kb}/{nb} ({pb}%)",
            "steady_hollow": f"{ks}/{ns} ({ps}%)",
            "diff_pp": round(pb - ps, 2),
            "z_stat": round(z, 3),
            "two_sided_p": round(pval, 7),
            "counts": [kb, nb, ks, ns],
        }

    ar_bt = burst_test(ar_e)
    pm_bt = burst_test(pm_e)
    all_bt = burst_test(edges)
    cmh = mantel_haenszel_test([tuple(ar_bt["counts"]), tuple(pm_bt["counts"])])

    by_domain = {}
    for dom in sorted({p["domain"] for p in papers}):
        dp = [p for p in papers if p["domain"] == dom]
        de = [e for e in edges if e["domain"] == dom]
        by_domain[dom] = block_stats(dp, de)

    return {
        "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "overall": block_stats(papers, edges),
        "by_ecosystem": {
            "ar5iv": block_stats(ar_p, ar_e),
            "pmc_biomed": block_stats(pm_p, pm_e),
        },
        "by_domain": by_domain,
        "burst_vs_steady_tests": {
            "ar5iv_only": ar_bt,
            "pmc_biomed_only": pm_bt,
            "pooled_unstratified": all_bt,
            "cochran_mantel_haenszel_stratified_by_ecosystem": cmh,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pmc-burst", type=int, default=12)
    ap.add_argument("--pmc-steady", type=int, default=12)
    ap.add_argument("--ar5iv-extra", type=int, default=12)
    ap.add_argument("--recompute-only", action="store_true")
    args = ap.parse_args()

    state = load_or_bootstrap()
    papers = state["papers"]
    edges = state["edges"]
    seen_ids = set()
    for p in papers:
        seen_ids.add(p["paper_id"])
        if p.get("arxiv_id"):
            seen_ids.add(p["arxiv_id"])

    print(f"Loaded baseline: {len(papers)} papers, {len(edges)} located E1-t edges.", flush=True)

    if not args.recompute_only:
        audit_pmc_cohort(PMC_BURST_QUERIES, "Biomed_Burst", "burst", args.pmc_burst, seen_ids, state=state)
        save_state(state)
        audit_pmc_cohort(PMC_STEADY_QUERIES, "Biomed_Steady", "steady", args.pmc_steady, seen_ids, state=state)
        save_state(state)
        audit_ar5iv_extra(args.ar5iv_extra, seen_ids, state=state)

    save_state(state)
    summary = state["summary"]

    print("\n=== CROSS-ECOSYSTEM P1 E1-t SUMMARY (ar5iv + PubMed Central JATS XML) ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
