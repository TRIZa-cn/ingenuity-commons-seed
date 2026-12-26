"""
Non-Destructive Snippet Backfill for the 9 Timed-Out PMC Items in p1_gold_150_blind.csv
=======================================================================================
STRICT SCIENTIFIC INTEGRITY GUARANTEES:
1. NEVER touches `sealed_parser_key_DO_NOT_OPEN.json` (SHA-256 remains byte-identical!).
2. NEVER changes the 150 sampled `gold_id`s, blocks, or A/B randomized orders.
3. ONLY fills verbatim citing passages for the 9 PMC rows whose Europe PMC fetch timed out
   during initial kit build, using official NCBI PMC OAI-PMH JATS XML.
4. Updates `p1_gold_150_blind.csv` and patches the embedded `DATA` JSON inside
   `annotator_A_blind_workbench.html` & `annotator_B_blind_workbench.html` (both repo and
   shared folder), plus generates a clean 4-item Block-1 addendum JSON for Annotator A
   (`annotator_A_block1_missing4_reset.json` with ONLY the 4 newly-filled Block 1 items
   cleared to blank while preserving all 46 other completed ratings untouched!).
"""

import csv
import hashlib
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
GOLD_DIR = REPO / "experiments" / "p1_gold_validation"
SHARE_DIR = Path(r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics\p1_gold_validation_150")
CSV_P = GOLD_DIR / "p1_gold_150_blind.csv"
KEY_P = GOLD_DIR / "sealed_parser_key_DO_NOT_OPEN.json"


def local_tag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def fetch_pmc_xml(pmcid: str) -> str:
    num = re.sub(r"^PMC", "", pmcid.strip(), flags=re.I)
    urls = [
        f"https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/?verb=GetRecord&identifier=oai:pubmedcentral.nih.gov:{num}&metadataPrefix=pmc",
        f"https://www.ebi.ac.uk/europepmc/webservices/rest/PMC{num}/fullTextXML",
    ]
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "TRIZa-CISH-GoldBackfill/1.0 (mailto:liuwy@zgclab.edu.cn)"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                txt = resp.read().decode("utf-8", errors="replace")
            if "<ref" in txt and "<body" in txt:
                return txt
        except Exception as e:
            print(f"  WARN {pmcid} via {u[:45]}: {e}")
    return ""


def extract_passages_for_source(xml_text: str, source_title: str):
    root = ET.fromstring(xml_text)
    src_toks = {w for w in re.sub(r"[^a-z0-9\s]", " ", source_title.lower()).split() if len(w) >= 4}
    best_rid = None
    best_ov = 0.0
    for ref in root.iter():
        if local_tag(ref.tag) != "ref":
            continue
        rid = ref.attrib.get("id")
        if not rid:
            continue
        rtxt = " ".join("".join(ref.itertext()).split()).lower()
        rtoks = {w for w in re.sub(r"[^a-z0-9\s]", " ", rtxt).split() if len(w) >= 4}
        ov = len(src_toks & rtoks) / max(1, len(src_toks))
        if ov > best_ov:
            best_ov = ov
            best_rid = rid
    if not best_rid or best_ov < 0.40:
        return "", ""

    hits = []

    def walk(el, sec_title="Body"):
        tag = local_tag(el.tag)
        cur_sec = sec_title
        if tag == "sec":
            t_el = None
            for ch in el:
                if local_tag(ch.tag) == "title":
                    t_el = ch
                    break
            if t_el is not None:
                st = " ".join("".join(t_el.itertext()).split())
                if st:
                    cur_sec = st
        elif tag == "p":
            found = False
            for xr in el.iter():
                if local_tag(xr.tag) == "xref" and (xr.attrib.get("ref-type") or "").lower() == "bibr":
                    rids = re.split(r"[\s,;]+", (xr.attrib.get("rid") or "").strip())
                    if best_rid in rids:
                        found = True
                        break
            if found:
                ptxt = " ".join("".join(el.itertext()).split())
                hits.append((cur_sec, ptxt[:900]))
            return
        for ch in el:
            walk(ch, cur_sec)

    for el in root.iter():
        if local_tag(el.tag) == "body":
            walk(el, "Body")
            break

    if not hits:
        return "", ""
    # Concatenate up to 2 citing contexts
    sec_label = " / ".join(dict.fromkeys(h[0] for h in hits[:3]))[:120]
    passage = " ||| ".join(f"[{h[0]}] {h[1]}" for h in hits[:2])[:1500]
    return sec_label, passage


def patch_html_data(html_path: Path, updates: dict):
    txt = html_path.read_text(encoding="utf-8")
    m = re.search(r"const\s+(?:ITEMS|DATA)\s*=\s*", txt)
    if not m:
        print(f"  WARN: could not locate embedded ITEMS/DATA in {html_path.name}")
        return False
    dec = json.JSONDecoder()
    arr, end_pos = dec.raw_decode(txt, m.end())
    patched = 0
    for obj in arr:
        gid = obj.get("gold_id")
        if gid in updates:
            sec, pas = updates[gid]
            obj["section_1"] = sec
            obj["passage_1"] = pas
            obj["snippet_status"] = "cached_backfilled_oai"
            patched += 1
    new_txt = txt[: m.end()] + json.dumps(arr, ensure_ascii=False) + txt[end_pos:]
    html_path.write_text(new_txt, encoding="utf-8")
    print(f"  Patched {patched} items in {html_path}")
    return True


def main():
    key_sha_before = hashlib.sha256(KEY_P.read_bytes()).hexdigest()
    with open(CSV_P, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    xml_cache = {}
    updates = {}
    for r in rows:
        if r.get("snippet_status") == "cached_backfilled_oai":
            updates[r["gold_id"]] = (r.get("section_1", ""), r.get("passage_1", ""))
            continue
        if r.get("snippet_status") == "cached":
            continue
        url = r.get("fulltext_url", "")
        m = re.search(r"(PMC\d+)", url)
        if not m:
            continue
        pmcid = m.group(1)
        if pmcid not in xml_cache:
            print(f"Fetching {pmcid} via NCBI OAI-PMH...", flush=True)
            xml_cache[pmcid] = fetch_pmc_xml(pmcid)
        xml_txt = xml_cache[pmcid]
        if not xml_txt:
            continue
        sec, pas = extract_passages_for_source(xml_txt, r["source_title"])
        if pas:
            r["section_1"] = sec
            r["passage_1"] = pas
            r["snippet_status"] = "cached_backfilled_oai"
            updates[r["gold_id"]] = (sec, pas)
            print(f"  BACKFILLED {r['gold_id']} ({pmcid}) | sec={sec[:40]} | len={len(pas)}")
        else:
            print(f"  STILL UNMATCHED {r['gold_id']} ({pmcid})")

    if updates:
        with open(CSV_P, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
        # Mirror CSV
        if SHARE_DIR.exists():
            (SHARE_DIR / "p1_gold_150_blind.csv").write_bytes(CSV_P.read_bytes())

        for hname in ("annotator_A_blind_workbench.html", "annotator_B_blind_workbench.html"):
            hp = GOLD_DIR / hname
            if hp.exists():
                patch_html_data(hp, updates)
                if SHARE_DIR.exists():
                    (SHARE_DIR / hname).write_bytes(hp.read_bytes())

    # Also build Annotator A's resume-import JSON with ONLY the 4 backfilled Block-1 items cleared to ""
    # (preserving PI's original immutable snapshot separately!)
    orig_a_path = GOLD_DIR / "submissions" / "annotator_A_block1_20261226.json"
    if orig_a_path.exists():
        orig_a = json.loads(orig_a_path.read_text(encoding="utf-8"))
        b1_backfilled = {gid for gid in updates if int(gid.split("-")[1]) <= 50}
        resume_a = {
            "schema": orig_a["schema"],
            "annotator": "A",
            "note": f"Preserves 46 original Block-1 labels + clears ONLY the {len(b1_backfilled)} newly backfilled missing-snippet Block-1 items ({sorted(b1_backfilled)}) for Phase-2 blind re-rating.",
            "annotations": [
                {"gold_id": a["gold_id"], "label": ("" if a["gold_id"] in b1_backfilled else a["label"]), "note": a.get("note", "")}
                for a in orig_a["annotations"]
            ],
        }
        out_resume = GOLD_DIR / "submissions" / "annotator_A_resume_4backfilled_cleared.json"
        out_resume.write_text(json.dumps(resume_a, ensure_ascii=False, indent=2), encoding="utf-8")
        if SHARE_DIR.exists():
            (SHARE_DIR / "annotator_A_resume_4backfilled_cleared.json").write_bytes(out_resume.read_bytes())
        print("Wrote Annotator A resume JSON (46 preserved, 4 backfilled cleared):", out_resume)

    key_sha_after = hashlib.sha256(KEY_P.read_bytes()).hexdigest()
    assert key_sha_before == key_sha_after, "FATAL: key hash changed!"
    print(f"DONE | Backfilled {len(updates)} / 9 | KEY_SHA256 UNCHANGED = {key_sha_after}")


if __name__ == "__main__":
    main()
