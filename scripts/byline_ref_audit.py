"""
Ingenuity Commons — Byline Full-Text Predecessor Contribution Auditor (E0 -> E1-t)
==================================================================================
Fetches public structured full-text HTML (ar5iv / arXiv) for a target paper,
locates every in-text citation to each atlas predecessor, classifies section
reliance (Core Method/Attack/Architecture vs Background vs Intro/Related Work)
and explicit reliance cues, computes normalized E1-t contribution shares (%),
and appends verifiable `upgrade_e0_to_e1t` records to `atlas/amendments/`.

Honest R1 Abstention: if an atlas predecessor is not present in the fetched
preprint bibliography (e.g., added in a later conference revision or forward link),
it is explicitly flagged `R1_unlocated_in_preprint` instead of fabricating a score.
"""

import hashlib
import html as html_mod
import json
import os
import re
import time
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_JSON = os.path.join(REPO_ROOT, "atlas", "human_thought_atlas.json")
AMEND_DIR = os.path.join(REPO_ROOT, "atlas", "amendments")
AMEND_FILE = os.path.join(AMEND_DIR, "amendments_202612.jsonl")

HEADERS = {"User-Agent": "IngenuityCommonsBylineAudit/0.1 (https://triza.cn; mailto:liuwy@zgclab.edu.cn)"}

# Pilot targets with official arXiv IDs (ar5iv structured HTML)
PILOT_TARGETS = [
    ("OA_W2781723315", "1801.01203", "Spectre Attacks: Exploiting Speculative Execution"),
    ("OA_W2963341956", "1810.04805", "BERT: Pre-training of Deep Bidirectional Transformers"),
]

CORE_SEC_PAT = re.compile(
    r"(attack|variant|exploit|method|model|architecture|pre-training|fine-tuning|input|representation|experiment|evaluation|implementation|gadget|side.?channel|ablation|result)",
    re.I,
)
BG_SEC_PAT = re.compile(r"(overview|background|preliminar|motivation|setup)", re.I)
RELIANCE_CUE_PAT = re.compile(
    r"\b(use|uses|using|used|adopt|adopted|employ|employs|employed|follow|follows|following|based on|build on|building on|extend|extends|exploit|exploits|leverag|wordpiece|flush\+reload|evict\+reload|prime\+probe|rop|gadget|elmo|baseline|outperform|compare|compared)\b",
    re.I,
)


def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = html_mod.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def fetch_ar5iv(arxiv_id):
    url = f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
    sha = hashlib.sha256(raw).hexdigest()
    return url, sha, raw.decode("utf-8", errors="ignore")


def parse_bibliography(html_text):
    """Return dict bib_id -> plain bibliography text."""
    bibs = {}
    for m in re.finditer(r'<li\b[^>]*\bid="(bib\.[^"]+)"[^>]*>(.*?)</li>', html_text, flags=re.S):
        bibs[m.group(1)] = strip_tags(m.group(2))
    return bibs


def match_predecessor_to_bib(pred_node, bibs):
    """Match an atlas predecessor node to its exact bibliography entry id."""
    title_words = [
        w for w in re.findall(r"[a-z0-9]{4,}", (pred_node.get("title") or "").lower())
        if w not in {"with", "from", "that", "this", "using", "into", "over", "their", "based", "case", "model", "models", "deep", "large", "word", "words"}
    ]
    first_author = (pred_node.get("authors") or "").split(";")[0].strip().split()[-1].lower() if pred_node.get("authors") else ""
    year_s = str(pred_node.get("year") or "")

    best_id, best_score = None, 0
    for bid, btxt in bibs.items():
        bl = btxt.lower()
        score = 0
        if first_author and len(first_author) >= 3 and first_author in bl:
            score += 3
        if year_s and year_s in bl:
            score += 2
        hits = sum(1 for w in title_words[:6] if w in bl)
        score += hits * 2
        if score > best_score and hits >= 2:
            best_score = score
            best_id = bid
    return best_id, best_score


def extract_sections(html_text):
    """Split HTML into (section_title, section_html) blocks."""
    # Remove bibliography from body scan
    body = re.split(r'<section[^>]*class="[^"]*ltx_bibliography', html_text, maxsplit=1)[0]
    parts = re.split(r'(<h[1-4]\b[^>]*class="[^"]*ltx_title[^"]*"[^>]*>.*?</h[1-4]>)', body, flags=re.S)
    sections = []
    cur_title = "Abstract / Preamble"
    cur_html = []
    for p in parts:
        if p.startswith("<h") and "ltx_title" in p:
            if cur_html:
                sections.append((cur_title, "".join(cur_html)))
            cur_title = strip_tags(p)
            cur_html = []
        else:
            cur_html.append(p)
    if cur_html:
        sections.append((cur_title, "".join(cur_html)))
    return sections


def section_weight(sec_title):
    st = sec_title.lower()
    if "related" in st or "introduction" in st or "conclusion" in st or "mitigat" in st or "acknowledg" in st:
        return 1.0, "context_or_related"
    if CORE_SEC_PAT.search(sec_title):
        return 3.0, "core_method_or_eval"
    if BG_SEC_PAT.search(sec_title):
        return 2.0, "background_overview"
    return 1.5, "body_other"


def audit_target(target_id, arxiv_id, atlas):
    nodes_by_id = {n["id"]: n for n in atlas["nodes"]}
    in_edges = [e for e in atlas["edges"] if e["target"] == target_id]
    print(f"\n=== Auditing {target_id} (arXiv:{arxiv_id}) | {len(in_edges)} incoming predecessors ===")

    url, html_sha, html_text = fetch_ar5iv(arxiv_id)
    bibs = parse_bibliography(html_text)
    sections = extract_sections(html_text)
    print(f"  Fetched {url} (SHA-256 {html_sha[:16]}...), bibs={len(bibs)}, sections={len(sections)}")

    results = []
    for e in in_edges:
        src_id = e["source"]
        snode = nodes_by_id.get(src_id, {})
        bid, mscore = match_predecessor_to_bib(snode, bibs)
        if not bid:
            results.append({
                "source": src_id,
                "target": target_id,
                "title": snode.get("title", src_id),
                "year": snode.get("year"),
                "bib_id": None,
                "mention_count": 0,
                "raw_score": 0.0,
                "sections_cited": [],
                "role_class": "R1_unlocated_in_preprint",
                "evidence_quote": f"Not matched in arXiv:{arxiv_id} bibliography (may appear only in journal/conference revision or indirect link); abstained under R1.",
            })
            continue

        # Scan all sections for href="#bib.bibX"
        mention_count = 0
        raw_score = 0.0
        sec_hits = []
        best_quote = ""
        best_q_weight = -1.0

        cite_pat = re.compile(rf'href="#{re.escape(bid)}"')
        for sec_title, sec_html in sections:
            # Split into paragraphs for clean sentence-level quotes
            for pm in re.finditer(r"<p\b[^>]*>(.*?)</p>", sec_html, flags=re.S):
                p_html = pm.group(1)
                hits_in_p = len(cite_pat.findall(p_html))
                if hits_in_p == 0:
                    continue
                p_txt = strip_tags(p_html)
                sw, srole = section_weight(sec_title)
                cue_mult = 1.5 if RELIANCE_CUE_PAT.search(p_txt) else 1.0
                mention_count += hits_in_p
                raw_score += hits_in_p * sw * cue_mult
                sec_hits.append(f"{sec_title[:42]} (×{hits_in_p})")
                if sw * cue_mult > best_q_weight:
                    best_q_weight = sw * cue_mult
                    # Extract concise snippet (~220 chars)
                    best_quote = f"[{sec_title[:40]}] " + (p_txt[:240] + ("…" if len(p_txt) > 240 else ""))

        if mention_count == 0:
            role_class = "R1_in_bib_but_zero_body_cite"
        elif any("core_method_or_eval" == section_weight(s)[1] for s in sec_hits):
            role_class = "core_method_dependency"
        else:
            role_class = "background_or_comparison"

        results.append({
            "source": src_id,
            "target": target_id,
            "title": snode.get("title", src_id),
            "year": snode.get("year"),
            "bib_id": bid,
            "mention_count": mention_count,
            "raw_score": round(raw_score, 3),
            "sections_cited": sec_hits[:5],
            "role_class": role_class,
            "evidence_quote": best_quote or f"Matched in bibliography ({bid}) with 0 body mentions.",
        })

    # Normalize E1-t shares across located predecessors
    total_raw = sum(r["raw_score"] for r in results) or 1.0
    for r in results:
        r["contrib_share_pct"] = round(100.0 * r["raw_score"] / total_raw, 1) if r["raw_score"] > 0 else 0.0
        r["source_url"] = url
        r["source_html_sha256"] = html_sha

    results.sort(key=lambda x: x["contrib_share_pct"], reverse=True)
    for r in results:
        print(f"  {r['contrib_share_pct']:5.1f}% | cites={r['mention_count']:2d} | {r['role_class']:26s} | {r['year']} {r['title'][:52]}")
    return results


def main():
    atlas = json.load(open(ATLAS_JSON, "r", encoding="utf-8"))
    os.makedirs(AMEND_DIR, exist_ok=True)

    # Load existing amendment IDs to keep idempotent
    existing_ids = set()
    if os.path.exists(AMEND_FILE):
        with open(AMEND_FILE, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    existing_ids.add(json.loads(ln).get("amendment_id"))

    new_amendments = []
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for tid, arxiv_id, _tname in PILOT_TARGETS:
        res = audit_target(tid, arxiv_id, atlas)
        for r in res:
            aid = f"AMD_E1T_{r['source']}_TO_{r['target']}_arXiv{arxiv_id.replace('.', '')}"
            if aid in existing_ids:
                continue
            action = "upgrade_e0_to_e1t" if r["mention_count"] > 0 else "downgrade_to_mention"
            new_amendments.append({
                "amendment_id": aid,
                "target_type": "edge",
                "target_id": f"{r['source']}->{r['target']}",
                "source": r["source"],
                "target": r["target"],
                "action": action,
                "error_code": "ERR_UPGRADE_E0_TO_E1T" if r["mention_count"] > 0 else "ERR_AI_HALLUCINATED_EDGE",
                "evidence_tier": "E1-t_fulltext_audited" if r["mention_count"] > 0 else "R1_unlocated_in_preprint",
                "contrib_share_pct": r["contrib_share_pct"],
                "mention_count": r["mention_count"],
                "role_class": r["role_class"],
                "sections_cited": r["sections_cited"],
                "reason": f"Full-text citation-context audit on arXiv:{arxiv_id} ({r['mention_count']} body mentions; role={r['role_class']}; E1-t share={r['contrib_share_pct']}%).",
                "evidence": {
                    "source_url": r["source_url"],
                    "source_html_sha256": r["source_html_sha256"],
                    "bib_id": r["bib_id"],
                    "quote": r["evidence_quote"],
                },
                "proposer": "byline_ref_audit.py (automated full-text pilot)",
                "timestamp": ts,
            })

    if new_amendments:
        with open(AMEND_FILE, "a", encoding="utf-8") as f:
            for am in new_amendments:
                f.write(json.dumps(am, ensure_ascii=False) + "\n")
        print(f"\nAppended {len(new_amendments)} E1-t full-text amendment records -> {AMEND_FILE}")
    else:
        print("\nNo new amendments to append (already up to date).")


if __name__ == "__main__":
    main()
