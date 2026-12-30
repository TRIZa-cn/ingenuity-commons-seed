#!/usr/bin/env python3
"""
TRIZa Ingenuity Commons (TIC) — Track B: Full-Text E1-auto Enricher & Blind E2 Micro-Review Feeder
==================================================================================================
Pure Python 3 standard library (zero pip installs). Decoupled from lightweight volunteer worker
(`scripts/tic_worker.py`) so beginner volunteers stay fast (~1 min, OpenAlex-only) while this
enricher runs centrally or on advanced volunteer/team machines to:

  1. Resolve Open-Access structured full-text endpoints (ar5iv HTML5 & Europe PMC JATS XML)
     in polite 50-ID OpenAlex batches (1 request per ~200 edges).
  2. Extract CLEAN enclosing <p> citing paragraphs + exact section headings (zero HTML tag leaks)
     for E0 edges not yet audited in `atlas/amendments/*.jsonl`.
  3. Compute the exact CISH v2.2 deterministic E1-t score:
       score = 1.0 * total_mentions + 3.0 * method_mentions + 1.5 * substantive_mentions
     and classify into:
       - `E1-t_auto_core_candidate` (method_mentions >= 1)
       - `E1-t_auto_bg_candidate`   (method_mentions == 0 and total_mentions >= 1)
       (Edges whose citing paper lacks open structured full text or body anchor stay strictly `E0`.)
  4. Emit TWO cleanly separated outputs:
       (a) Append-Only audit file (`atlas/amendments/e1t_auto_<tag>.jsonl`, schema-verified by `verify_pr.py`).
       (b) Blind 10-item (~5 min) micro-review batches (`docs/review_batches/batch_*.json`) for
           the volunteer "one-screen-one-item" UI (`tic-review-ui-handoff`), showing Cited -> Citing
           verbatim paragraph + section + DOI link while STRICTLY HIDING machine scores/labels so
           >=2 independent human reviewers can promote edges cleanly to `E2_community_verified`.
"""

from __future__ import annotations

import argparse
import hashlib
import html as html_lib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SHARDS_DIR = REPO_ROOT / "atlas" / "shards"
AMEND_DIR = REPO_ROOT / "atlas" / "amendments"
BATCH_OUT_DIR = REPO_ROOT / "docs" / "review_batches"

UA = "TIC-E1-Enricher/1.0 (https://triza.cn/tic/; mailto:tic-commons@triza.cn)"

METHOD_SEC_RE = re.compile(
    r"\b(methods?|materials?\s*(and|&)\s*methods?|experimental(\s+procedures?|\s+design|\s+section)?|"
    r"methodology|study\s+design|patients?\s*(and|&)\s*methods?|subjects?\s*(and|&)\s*methods?|"
    r"statistical\s+analysis|computational\s+methods?|data\s+(collection|processing|analysis)|"
    r"algorithms?|architecture|formulation|implementation|model|approach|framework|training|setup|"
    r"experiments?|evaluation|assays?|protocols?)\b",
    re.I,
)
RESULTS_SEC_RE = re.compile(r"\b(results?|findings?|observations?)\b", re.I)
SUBSTANTIVE_RE = re.compile(
    r"\b(build|builds|built|extend|extends|extended|adopt|adopts|adopted|follow|follows|following|"
    r"based on|inspired by|using|use|used|replace|modify|modified|baseline|outperform|compare|"
    r"compared|architecture|framework|algorithm|objective|loss|encoder|decoder|equation|protocol|"
    r"implemented|trained|initialized|fine-tuned|evaluated|adapted|replicated)\b",
    re.I,
)
STOP = {
    "the", "and", "for", "with", "from", "that", "this", "using", "based", "via", "into",
    "over", "towards", "toward", "learning", "deep", "neural", "network", "networks", "model",
    "models", "large", "system", "systems", "analysis", "study", "paper", "approach", "method",
    "methods", "review", "survey", "data", "new", "high", "time", "human", "state",
}


def clean_html_text(raw: str) -> str:
    s = re.sub(r"<(script|style|math)\b[^>]*>[\s\S]*?</\1>", " ", raw or "", flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html_lib.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def title_tokens(title: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]{3,}", (title or "").lower()) if t not in STOP}


def extract_surnames(authors: str | list | None) -> list[str]:
    if isinstance(authors, list):
        authors = "; ".join(str(a) for a in authors)
    out = []
    for part in re.split(r"[;,]", str(authors or "")):
        p = part.replace("et al.", "").strip()
        toks = re.findall(r"[A-Za-z]{3,}", p)
        if toks:
            out.append(toks[-1].lower())
    return out[:4]


def polite_get(url: str, timeout: int = 20) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 429):
            print(f"[POLITE STOP] HTTP {exc.code} on {urllib.parse.urlsplit(url).netloc}; no retry.")
            return None
        return None
    except Exception:
        return None


def load_atlas() -> tuple[dict[str, dict], list[dict], set[str]]:
    nodes: dict[str, dict] = {}
    for p in sorted(SHARDS_DIR.glob("nodes_*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                n = json.loads(line)
                nodes[n["id"]] = n
    edges = [
        json.loads(l)
        for l in (SHARDS_DIR / "edges_all.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    audited_edge_ids: set[str] = set()
    if AMEND_DIR.exists():
        for ap in sorted(AMEND_DIR.glob("*.jsonl")):
            for line in ap.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("target_type") == "edge" and rec.get("action") in ("upgrade_e0_to_e1t", "downgrade_to_mention"):
                    audited_edge_ids.add(rec.get("target_id", ""))
    return nodes, edges, audited_edge_ids


def resolve_oa_batch(oa_ids: list[str]) -> dict[str, dict]:
    """Resolve arxiv_id / pmcid / oa_url for up to 50 OpenAlex works in ONE polite request."""
    out: dict[str, dict] = {}
    for i in range(0, len(oa_ids), 50):
        chunk = oa_ids[i : i + 50]
        filt = "|".join(x[3:] for x in chunk if x.startswith("OA_W"))
        if not filt:
            continue
        url = (
            f"https://api.openalex.org/works?filter=openalex:{filt}&per-page=50"
            f"&select=id,doi,ids,publication_year,open_access,locations&mailto=tic-commons@triza.cn"
        )
        raw = polite_get(url, timeout=22)
        if not raw:
            continue
        try:
            results = json.loads(raw).get("results", [])
        except json.JSONDecodeError:
            continue
        for w in results:
            wid = "OA_" + str(w.get("id", "")).rsplit("/", 1)[-1]
            ids = w.get("ids") or {}
            pmcid = str(ids.get("pmcid") or "").rstrip("/").rsplit("/", 1)[-1].upper()
            if re.fullmatch(r"\d+", pmcid):
                pmcid = "PMC" + pmcid
            elif pmcid and not re.fullmatch(r"PMC\d+", pmcid):
                pmcid = ""
            doi = str(w.get("doi") or "")
            arxiv_id = ""
            m_doi = re.search(r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5})", doi, re.I)
            if m_doi:
                arxiv_id = m_doi.group(1)
            for loc in w.get("locations") or []:
                for k in ("landing_page_url", "pdf_url"):
                    u = str((loc or {}).get(k) or "")
                    if not arxiv_id:
                        m = re.search(r"arxiv\.org/(?:abs|pdf|html)/([0-9]{4}\.[0-9]{4,5})", u, re.I)
                        if m:
                            arxiv_id = m.group(1)
                    if not pmcid:
                        m2 = re.search(r"pmc(?:\.ncbi\.nlm\.nih\.gov)?/articles/(PMC\d+)", u, re.I)
                        if m2:
                            pmcid = m2.group(1).upper()
            out[wid] = {
                "arxiv_id": arxiv_id,
                "pmcid": pmcid.upper() if pmcid else "",
                "is_oa": bool((w.get("open_access") or {}).get("is_oa")),
                "oa_url": (w.get("open_access") or {}).get("oa_url") or "",
            }
        time.sleep(0.25)
    return out


# -----------------------------------------------------------------------------
# Clean paragraph-level parsers: ar5iv HTML5 & Europe PMC JATS XML
# -----------------------------------------------------------------------------
def fetch_ar5iv(arxiv_id: str) -> tuple[str | None, str | None]:
    for url in (
        f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}",
        f"https://arxiv.org/html/{arxiv_id}",
    ):
        body = polite_get(url, timeout=22)
        if body and len(body) > 10000 and ("ltx_bibitem" in body or "ltx_cite" in body):
            return body, url
        time.sleep(0.3)
    return None, None


def parse_ar5iv_paragraphs(html_text: str) -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    """Return (bibitems {bid: clean_text}, paragraphs [(sec_title, raw_p_html, clean_p_text)])."""
    bibitems: dict[str, str] = {}
    for m in re.finditer(r'(<li[^>]*ltx_bibitem[^>]*>)([\s\S]*?)</li>', html_text, re.I):
        idm = re.search(r'id="([^"]+)"', m.group(1))
        if idm:
            bibitems[idm.group(1)] = clean_html_text(m.group(2))

    sec_splits = list(re.finditer(r'<h[1-4][^>]*class="[^"]*ltx_title[^"]*"[^>]*>([\s\S]*?)</h[1-4]>', html_text, re.I))
    paragraphs: list[tuple[str, str, str]] = []
    for idx, m in enumerate(sec_splits):
        sec_title = clean_html_text(m.group(1))[:80]
        if re.search(r"\b(references|bibliography)\b", sec_title, re.I):
            break
        start = m.end()
        end = sec_splits[idx + 1].start() if idx + 1 < len(sec_splits) else len(html_text)
        chunk = html_text[start:end]
        for pm in re.finditer(r"<p\b[^>]*>([\s\S]*?)</p>", chunk, re.I):
            raw_p = pm.group(1)
            clean_p = clean_html_text(raw_p)
            if len(clean_p) >= 25:
                paragraphs.append((sec_title, raw_p, clean_p))
    return bibitems, paragraphs


def fetch_epmc_xml(pmcid: str) -> tuple[str | None, str | None]:
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
    body = polite_get(url, timeout=22)
    if body and "<article" in body and ("<ref-list" in body or "<body" in body):
        return body, url
    return None, None


def parse_epmc_paragraphs(xml_text: str) -> tuple[dict[str, str], list[tuple[str, set[str], str]]]:
    """Return (bibitems {rid: clean_text}, paragraphs [(sec_title, set_of_rids, clean_p_text)])."""
    bibitems: dict[str, str] = {}
    paragraphs: list[tuple[str, set[str], str]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return bibitems, paragraphs

    for ref in root.iter("ref"):
        rid = ref.attrib.get("id")
        if rid:
            txt = re.sub(r"\s+", " ", "".join(ref.itertext())).strip()
            bibitems[rid] = txt

    def walk_sec(elem, cur_title: str):
        for child in elem:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "sec":
                t_el = child.find("title")
                st = re.sub(r"\s+", " ", "".join(t_el.itertext())).strip()[:80] if t_el is not None else cur_title
                walk_sec(child, st or cur_title)
            elif tag == "p":
                rids = {
                    xr.attrib.get("rid", "")
                    for xr in child.iter("xref")
                    if xr.attrib.get("ref-type") in ("bibr", "ref", None) and xr.attrib.get("rid")
                }
                ptxt = re.sub(r"\s+", " ", "".join(child.itertext())).strip()
                if len(ptxt) >= 25:
                    paragraphs.append((cur_title or "Body", rids, ptxt))
            elif tag in ("body", "abstract"):
                walk_sec(child, "Abstract" if tag == "abstract" else cur_title)

    for body in root.iter("body"):
        walk_sec(body, "Body")
    return bibitems, paragraphs


def match_pred_to_bib(pred_node: dict, bibitems: dict[str, str]) -> tuple[str | None, float]:
    p_toks = title_tokens(pred_node.get("title", ""))
    p_surnames = extract_surnames(pred_node.get("authors", ""))
    p_year = str(pred_node.get("year") or "")
    p_doi = (pred_node.get("doi") or "").lower().strip()
    best_bid, best_score = None, 0.0
    for bid, btxt in bibitems.items():
        bl = btxt.lower()
        if p_doi and len(p_doi) > 8 and p_doi in bl:
            return bid, 1.0
        b_toks = title_tokens(btxt)
        overlap = len(p_toks & b_toks) / max(1, min(len(p_toks), 6)) if p_toks else 0.0
        surname_hit = sum(1 for sn in p_surnames if sn in bl) / max(1, len(p_surnames)) if p_surnames else 0.0
        year_hit = 1.0 if (p_year and p_year in btxt) else 0.0
        score = 0.65 * overlap + 0.25 * surname_hit + 0.10 * year_hit
        if (overlap >= 0.50 or (overlap >= 0.33 and surname_hit >= 0.5 and year_hit >= 1.0)) and score > best_score:
            best_score = score
            best_bid = bid
    return best_bid, round(best_score, 3)


def clip_passage(clean_p: str, max_len: int = 460) -> str:
    if len(clean_p) <= max_len:
        return clean_p
    return clean_p[: max_len - 1].rsplit(" ", 1)[0] + "…"


def audit_target_paper(
    target_node: dict,
    incoming_edges: list[dict],
    nodes: dict[str, dict],
    oa_info: dict,
) -> tuple[str, list[dict]]:
    """Audit all incoming E0 edges of one citing target paper. Returns (source_kind, enriched_records)."""
    arxiv_id = oa_info.get("arxiv_id") or ""
    pmcid = oa_info.get("pmcid") or ""

    source_kind = "none"
    source_url = ""
    bibitems: dict[str, str] = {}
    ar5iv_paras: list[tuple[str, str, str]] = []
    epmc_paras: list[tuple[str, set[str], str]] = []

    if arxiv_id:
        html_text, url = fetch_ar5iv(arxiv_id)
        if html_text and url:
            bibitems, ar5iv_paras = parse_ar5iv_paragraphs(html_text)
            if bibitems and ar5iv_paras:
                source_kind, source_url = "ar5iv_html5", url
    if source_kind == "none" and pmcid:
        xml_text, url = fetch_epmc_xml(pmcid)
        if xml_text and url:
            bibitems, epmc_paras = parse_epmc_paragraphs(xml_text)
            if bibitems and epmc_paras:
                source_kind, source_url = "europe_pmc_xml", url

    if source_kind == "none":
        return "unavailable", []

    enriched = []
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for e in incoming_edges:
        src_node = nodes.get(e["source"])
        if not src_node:
            continue
        bid, match_score = match_pred_to_bib(src_node, bibitems)
        if not bid:
            continue

        hits: list[dict] = []
        if source_kind == "ar5iv_html5":
            pat = re.compile(r'href="#' + re.escape(bid) + r'"', re.I)
            for sec_title, raw_p, clean_p in ar5iv_paras:
                cnt = len(pat.findall(raw_p))
                if cnt > 0:
                    hits.append({"section": sec_title, "count": cnt, "passage": clean_p})
        else:
            for sec_title, rids, clean_p in epmc_paras:
                if bid in rids:
                    hits.append({"section": sec_title, "count": 1, "passage": clean_p})

        if not hits:
            continue

        total_mentions = sum(h["count"] for h in hits)
        method_mentions = sum(
            h["count"] for h in hits if METHOD_SEC_RE.search(h["section"]) and not RESULTS_SEC_RE.search(h["section"])
        )
        substantive_mentions = sum(h["count"] for h in hits if SUBSTANTIVE_RE.search(h["passage"]))
        e1_score = round(1.0 * total_mentions + 3.0 * method_mentions + 1.5 * substantive_mentions, 2)
        role_class = "E1-t_auto_core_candidate" if method_mentions >= 1 else "E1-t_auto_bg_candidate"

        # Prefer a method-section quote if available, else the first body passage
        best_hit = next((h for h in hits if METHOD_SEC_RE.search(h["section"])), hits[0])
        quote_clean = clip_passage(best_hit["passage"], 460)
        quote_sha = hashlib.sha256(quote_clean.encode("utf-8")).hexdigest()
        sections_cited = list(dict.fromkeys(h["section"] for h in hits))

        enriched.append({
            "source_node": src_node,
            "target_node": target_node,
            "edge": e,
            "source_kind": source_kind,
            "source_url": source_url,
            "arxiv_id": arxiv_id or None,
            "pmcid": pmcid or None,
            "bib_match_score": match_score,
            "total_mentions": total_mentions,
            "method_mentions": method_mentions,
            "substantive_mentions": substantive_mentions,
            "e1_auto_score": e1_score,
            "role_class": role_class,
            "sections_cited": sections_cited,
            "passages": [
                {"section": h["section"], "text": clip_passage(h["passage"], 600)}
                for h in hits[:3]
            ],
            "quote": f"[{best_hit['section']}] {quote_clean}",
            "quote_sha256": quote_sha,
            "timestamp": now_iso,
        })
    return source_kind, enriched


def to_amendment_record(rec: dict, tag: str) -> dict:
    src = rec["source_node"]["id"]
    dst = rec["target_node"]["id"]
    return {
        "amendment_id": f"AM_E1AUTO_{tag}_{dst}_{src}",
        "target_type": "edge",
        "target_id": f"{src}->{dst}",
        "source": src,
        "target": dst,
        "action": "upgrade_e0_to_e1t",
        "error_code": "E0_TO_E1T_AUTO_FULLTEXT",
        "evidence_tier": "E1-t_auto_fulltext",
        "role_class": rec["role_class"],
        "e1_auto_score": rec["e1_auto_score"],
        "mention_count": rec["total_mentions"],
        "method_mentions": rec["method_mentions"],
        "substantive_mentions": rec["substantive_mentions"],
        "sections_cited": rec["sections_cited"],
        "reason": (
            f"Automated {rec['source_kind']} paragraph audit: {rec['total_mentions']} body mentions "
            f"(method={rec['method_mentions']}, substantive={rec['substantive_mentions']}, "
            f"E1-t score={rec['e1_auto_score']}); pending >=2 independent human reviews for E2 promotion."
        ),
        "evidence": {
            "source_kind": rec["source_kind"],
            "source_url": rec["source_url"],
            **({"arxiv_id": rec["arxiv_id"]} if rec["arxiv_id"] else {}),
            **({"pmcid": rec["pmcid"]} if rec["pmcid"] else {}),
            "bib_match_score": rec["bib_match_score"],
            "quote": rec["quote"],
            "quote_sha256": rec["quote_sha256"],
        },
        "proposer": "tic-e1-enricher-v1",
        "timestamp": rec["timestamp"],
    }


def to_blind_ui_batch(records: list[dict], batch_id: str, title: str) -> dict:
    """Export blind ~5-minute micro-review batch aligned with anqi-codex's one-screen-one-item UI.
    CRITICAL: Machine labels (`role_class`, `e1_auto_score`, `method_mentions`) are STRICTLY OMITTED
    from the volunteer-facing payload to prevent anchoring bias during E2 blind human review."""
    items = []
    for idx, rec in enumerate(records, 1):
        src = rec["source_node"]
        dst = rec["target_node"]
        src_doi = f"https://doi.org/{src['doi']}" if src.get("doi") else None
        dst_doi = f"https://doi.org/{dst['doi']}" if dst.get("doi") else None
        src_authors = "; ".join(str(a) for a in src.get("authors", [])) if isinstance(src.get("authors"), list) else str(src.get("authors") or "")
        dst_authors = "; ".join(str(a) for a in dst.get("authors", [])) if isinstance(dst.get("authors"), list) else str(dst.get("authors") or "")
        items.append({
            "item_id": f"{src['id']}>{dst['id']}",
            "order": idx,
            "domain": dst.get("domain") or src.get("domain") or "Unknown",
            "cited_work": {
                "id": src["id"],
                "title": src.get("title", ""),
                "year": src.get("year"),
                "authors": src_authors,
                "doi_url": src_doi,
            },
            "citing_work": {
                "id": dst["id"],
                "title": dst.get("title", ""),
                "year": dst.get("year"),
                "authors": dst_authors,
                "doi_url": dst_doi,
                "fulltext_url": rec["source_url"],
            },
            "citing_contexts": rec["passages"],
            "sections_cited": rec["sections_cited"],
            "fulltext_available": True,
            "evidence_digest_sha256": rec["quote_sha256"],
            "blind_review_prompt": "仅依据上方被引作品与施引论文原段落，判断施引论文是否实质沿用了被引作品的方法/模型/机制，或仅作背景提及。",
            "choices": [
                {"code": "E2_CORE_METHOD", "label": "实质方法继承（沿用/改进了核心方法、模型或关键结论）"},
                {"code": "E2_BACKGROUND_ONLY", "label": "仅背景提及（引言/相关工作礼节性或综述性提及）"},
                {"code": "ABSTAIN_NEED_FULLTEXT", "label": "段落证据不足 / 无法判定（留白转复核）"},
                {"code": "FLAG_ERROR", "label": "方向错误 / 撤稿或元数据异常（需写明理由）"},
            ],
        })
    return {
        "schema": "tic.micro_review_batch.v1",
        "batch_id": batch_id,
        "title": title,
        "estimated_minutes": max(3, round(len(items) * 0.5)),
        "blind_mode": True,
        "machine_labels_hidden": True,
        "promotion_target": "E2_community_verified (>=2 independent human consensus)",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "item_count": len(items),
        "items": items,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="TIC Track B Full-Text E1-auto Enricher & Blind E2 UI Feeder")
    ap.add_argument("--max-papers", type=int, default=20, help="Max citing OA papers to fetch full text for")
    ap.add_argument("--candidate-pool", type=int, default=100, help="Top N citing papers by E0 edge count to resolve via OpenAlex")
    ap.add_argument("--write-amendments", action="store_true", help="Write Append-Only amendment JSONL to atlas/amendments/")
    ap.add_argument("--out-tag", default=datetime.now(timezone.utc).strftime("%Y%m%d"), help="Tag for output files")
    ap.add_argument("--batch-size", type=int, default=10, help="Items per 5-minute volunteer micro-review batch")
    args = ap.parse_args()

    nodes, edges, audited = load_atlas()
    by_target: dict[str, list[dict]] = defaultdict(list)
    for e in edges:
        if not str(e.get("evidence_tier", "")).startswith("E0"):
            continue
        eid = f"{e['source']}->{e['target']}"
        if eid in audited:
            continue
        if e["target"].startswith("OA_W"):
            by_target[e["target"]].append(e)

    ranked_targets = sorted(by_target.keys(), key=lambda t: (-len(by_target[t]), t))[: args.candidate_pool]
    print(f"[PLAN] Unaudited E0 citing targets available: {len(by_target)}; resolving OA endpoints for top {len(ranked_targets)}...")
    oa_map = resolve_oa_batch(ranked_targets)

    # Prioritize targets that have structured arXiv or PMC full text (mix both ecosystems!)
    arxiv_targets = [t for t in ranked_targets if oa_map.get(t, {}).get("arxiv_id")]
    pmc_targets = [t for t in ranked_targets if oa_map.get(t, {}).get("pmcid") and not oa_map.get(t, {}).get("arxiv_id")]
    # Take up to 4 PMC papers first so biomedicine is represented alongside arXiv
    selected = pmc_targets[: min(6, args.max_papers // 3)] + arxiv_targets
    selected = selected[: args.max_papers]
    print(f"[OA READY] arXiv={len(arxiv_targets)}, PMC-only={len(pmc_targets)} in pool -> auditing {len(selected)} papers...")

    all_enriched: list[dict] = []
    stats = defaultdict(int)
    for idx, tid in enumerate(selected, 1):
        tnode = nodes[tid]
        kind, recs = audit_target_paper(tnode, by_target[tid], nodes, oa_map[tid])
        stats[f"paper_{kind}"] += 1
        all_enriched.extend(recs)
        print(
            f"  [{idx:02d}/{len(selected):02d}] {tid} ({tnode.get('domain')}) -> {kind}: "
            f"{len(recs)}/{len(by_target[tid])} E0 edges localized"
        )
        time.sleep(0.35)

    # Sort high-signal core_method candidates first so volunteers spend effort on high-value backbone edges!
    all_enriched.sort(key=lambda r: (-r["method_mentions"], -r["e1_auto_score"], r["target_node"]["id"]))
    n_core = sum(1 for r in all_enriched if r["role_class"] == "E1-t_auto_core_candidate")
    n_bg = sum(1 for r in all_enriched if r["role_class"] == "E1-t_auto_bg_candidate")
    print(f"\n[SUMMARY] Enriched {len(all_enriched)} E0 edges -> E1-auto (core_candidate={n_core}, bg_candidate={n_bg}) | papers={dict(stats)}")

    if not all_enriched:
        print("[DONE] No edges localized in this run.")
        return

    BATCH_OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Write blind micro-review batches (10 items = ~5 minutes each)
    batch_files = []
    for b_idx in range(0, len(all_enriched), args.batch_size):
        chunk = all_enriched[b_idx : b_idx + args.batch_size]
        num = b_idx // args.batch_size + 1
        bid = f"T-{args.out_tag}-E2M-{num:02d}"
        b_obj = to_blind_ui_batch(chunk, bid, f"全文原段落盲审微批次 #{num:02d}（自动定位 E1-auto → 人工双盲升 E2）")
        out_p = BATCH_OUT_DIR / f"{bid}.json"
        out_p.write_text(json.dumps(b_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        batch_files.append(out_p)
    print(f"[UI BATCHES OK] Wrote {len(batch_files)} blind micro-review batches -> {BATCH_OUT_DIR}")

    if args.write_amendments:
        AMEND_DIR.mkdir(parents=True, exist_ok=True)
        am_path = AMEND_DIR / f"e1t_auto_enrich_{args.out_tag}.jsonl"
        existing_ids: set[str] = set()
        if am_path.exists():
            for l in am_path.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    existing_ids.add(json.loads(l).get("target_id", ""))
        new_lines = []
        for rec in all_enriched:
            am = to_amendment_record(rec, args.out_tag)
            if am["target_id"] not in existing_ids:
                new_lines.append(json.dumps(am, ensure_ascii=False))
                existing_ids.add(am["target_id"])
        if new_lines:
            with am_path.open("a", encoding="utf-8") as f:
                for l in new_lines:
                    f.write(l + "\n")
        print(f"[AMENDMENTS OK] Appended {len(new_lines)} verified E1-auto amendments -> {am_path}")


if __name__ == "__main__":
    main()
