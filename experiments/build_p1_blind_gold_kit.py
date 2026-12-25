#!/usr/bin/env python3
"""
Pre-Registered 150-Edge Dual-Blind Human Gold-Standard Validation Kit (P1).
===========================================================================
No IRB / human-subjects ethics review required: internal author/domain-expert
corpus-validation annotation of publicly available arXiv and PubMed Central
full-text articles (standard NLP / bibliometrics gold-standard calibration).

Outputs under experiments/p1_gold_validation/:
  - prereg_manifest_150.json          (locked SHA-256 sampling spec before annotation)
  - sealed_parser_key_DO_NOT_OPEN.json (hidden parser ground-truth key; never shown to annotators)
  - p1_gold_150_blind.csv             (Excel-ready blind sheet: 0 parser labels)
  - annotator_A_blind_workbench.html  (standalone offline interactive HTML scorer for Annotator A)
  - annotator_B_blind_workbench.html  (standalone offline interactive HTML scorer for Annotator B)
"""
import concurrent.futures
import csv
import hashlib
import html
import json
import os
import random
import re
import socket
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

socket.setdefaulttimeout(18)

REPO = Path(r"C:\code\triza-cn\ingenuity-commons-seed")
EXP = REPO / "experiments"
P1_JSON = EXP / "cish_p0_p1_p2" / "p1_cross_ecosystem_results.json"
OUT_DIR = EXP / "p1_gold_validation"
SHARED_GOLD = Path(r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics\p1_gold_validation_150")

sys.path.insert(0, str(EXP))
from cish_p1_ar5iv_e1t_batch import fetch_ar5iv_html, match_predecessor_to_bib, parse_ar5iv

MAILTO = "liuwy@zgclab.edu.cn"


def local_tag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def norm_tokens(s):
    return set(re.findall(r"[a-z0-9]{4,}", (s or "").lower()))


def fetch_url(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": f"TRIZa-TIC-GoldKit/1.0 (mailto:{MAILTO})"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract_pmc_contexts(pmcid, source_doi, source_title):
    """Fetch Europe PMC JATS XML and extract up to 3 verbatim citation passages + section titles."""
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
    try:
        xml_txt = fetch_url(url, timeout=18)
        root = ET.fromstring(xml_txt)
    except Exception as ex:
        return [], f"fetch_error:{type(ex).__name__}"

    # Match target ref id by DOI first, then title token overlap
    s_doi = (source_doi or "").lower().replace("https://doi.org/", "").strip()
    s_toks = norm_tokens(source_title)
    best_rid = None
    best_score = 0.0
    for ref in root.iter():
        if local_tag(ref.tag) != "ref":
            continue
        rid = ref.attrib.get("id")
        if not rid:
            continue
        r_doi = ""
        r_title = ""
        for el in ref.iter():
            t = local_tag(el.tag)
            if t == "pub-id" and (el.attrib.get("pub-id-type") or "").lower() == "doi":
                r_doi = (el.text or "").lower().replace("https://doi.org/", "").strip()
            elif t == "article-title" and not r_title:
                r_title = " ".join("".join(el.itertext()).split())
        if s_doi and r_doi and s_doi == r_doi:
            best_rid = rid
            break
        rtoks = norm_tokens(r_title)
        if s_toks and rtoks:
            ov = len(s_toks & rtoks) / max(1, min(len(s_toks), len(rtoks)))
            if ov > best_score and ov >= 0.45:
                best_score = ov
                best_rid = rid

    if not best_rid:
        return [], "ref_not_matched_in_xml"

    passages = []

    def walk(el, sec_title="Body"):
        tag = local_tag(el.tag)
        cur_sec = sec_title
        if tag == "sec":
            t_el = el.find("title")
            if t_el is not None:
                tt = " ".join("".join(t_el.itertext()).split())
                if tt:
                    cur_sec = tt[:90]
        elif tag == "p":
            # Check if any xref points to best_rid
            hits = [x for x in el.iter() if local_tag(x.tag) == "xref" and x.attrib.get("rid") == best_rid]
            if hits:
                # Reconstruct text marking the cited xref with [[...]]
                chunks = []
                def rec(node):
                    if local_tag(node.tag) == "xref" and node.attrib.get("rid") == best_rid:
                        chunks.append("[[CITE: " + ("".join(node.itertext()).strip() or best_rid) + "]]")
                    else:
                        if node.text:
                            chunks.append(node.text)
                        for ch in node:
                            rec(ch)
                    if node.tail:
                        chunks.append(node.tail)
                rec(el)
                full_p = " ".join("".join(chunks).split())
                idx = full_p.find("[[CITE:")
                lo = max(0, idx - 260)
                hi = min(len(full_p), idx + 320)
                snip = ("..." if lo > 0 else "") + full_p[lo:hi].strip() + ("..." if hi < len(full_p) else "")
                passages.append({"section": cur_sec, "snippet": snip})
                return
        for ch in el:
            walk(ch, cur_sec)

    walk(root)
    return passages[:3], "ok"


def extract_ar5iv_contexts(arxiv_id, source_title):
    """Fetch ar5iv HTML5 and extract up to 3 verbatim citation passages + section titles."""
    if not arxiv_id:
        return [], "missing_arxiv_id"
    try:
        res = fetch_ar5iv_html(arxiv_id)
        html_txt = res[0] if isinstance(res, tuple) else res
    except Exception as ex:
        return [], f"fetch_error:{type(ex).__name__}"
    if not html_txt:
        return [], "empty_html"

    # Parse bibliography items and match source_title
    s_toks = norm_tokens(source_title)
    best_bid = None
    best_ov = 0.0
    for m in re.finditer(r'<li[^>]+id="([^"]*bib\.[^"]+)"[^>]*>(.*?)</li>', html_txt, re.S | re.I):
        bid, body = m.group(1), re.sub(r"<[^>]+>", " ", m.group(2))
        btoks = norm_tokens(body)
        if s_toks and btoks:
            ov = len(s_toks & btoks) / max(1, min(len(s_toks), len(btoks)))
            if ov > best_ov and ov >= 0.42:
                best_ov = ov
                best_bid = bid
    if not best_bid:
        return [], "bib_not_matched"

    # Extract section headings + paragraph snippets referencing #best_bid
    passages = []
    # Split document into sections roughly by <section ...> or heading tags
    sec_pattern = re.compile(r'<h[1-6][^>]*>(.*?)</h[1-6]>', re.S | re.I)
    href_pat = re.compile(r'href="[^"]*#' + re.escape(best_bid) + r'"', re.I)

    # Locate each anchor occurrence
    for m in href_pat.finditer(html_txt):
        pos = m.start()
        # Find nearest preceding heading
        sec_title = "Body"
        for hm in sec_pattern.finditer(html_txt, max(0, pos - 40000), pos):
            sec_title = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(hm.group(1))).split())[:90]
        # Extract surrounding text window
        win_raw = html_txt[max(0, pos - 900):min(len(html_txt), pos + 900)]
        # Mark the anchor cleanly before stripping tags
        win_marked = re.sub(
            r'<a[^>]+href="[^"]*#' + re.escape(best_bid) + r'"[^>]*>(.*?)</a>',
            r' [[CITE: \1]] ',
            win_raw,
            flags=re.S | re.I,
        )
        clean = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(win_marked)).split())
        c_idx = clean.find("[[CITE:")
        if c_idx >= 0:
            lo = max(0, c_idx - 250)
            hi = min(len(clean), c_idx + 300)
            snip = ("..." if lo > 0 else "") + clean[lo:hi].strip() + ("..." if hi < len(clean) else "")
            if not any(p["snippet"] == snip for p in passages):
                passages.append({"section": sec_title, "snippet": snip})
        if len(passages) >= 3:
            break
    return passages, ("ok" if passages else "anchor_not_in_body")


def build_html_workbench(items, annotator_id: str) -> str:
    items_json = json.dumps(items, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>CISH P1 Dual-Blind Gold-Standard Workbench — Annotator {annotator_id} (N = {len(items)})</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif; margin: 0; background: #f8fafc; color: #0f172a; }}
  header {{ position: sticky; top: 0; z-index: 10; background: #0f172a; color: #fff; padding: 14px 22px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }}
  header h1 {{ margin: 0; font-size: 16px; }}
  .controls {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  button {{ cursor: pointer; border: none; border-radius: 6px; padding: 7px 13px; font-weight: 600; font-size: 13px; }}
  .btn-primary {{ background: #0284c7; color: #fff; }}
  .btn-green {{ background: #059669; color: #fff; }}
  .btn-muted {{ background: #334155; color: #e2e8f0; }}
  main {{ max-width: 980px; margin: 18px auto 60px; padding: 0 16px; }}
  .rubric {{ background: #eff6ff; border-left: 4px solid #1d4ed8; padding: 12px 16px; border-radius: 6px; margin-bottom: 18px; font-size: 13.5px; line-height: 1.55; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px 18px; margin-bottom: 14px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); }}
  .card.done {{ border-left: 5px solid #059669; }}
  .meta {{ font-size: 12px; color: #475569; display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }}
  .badge {{ background: #e2e8f0; color: #1e293b; padding: 2px 7px; border-radius: 4px; font-weight: 600; }}
  .title-row {{ font-size: 14px; margin: 4px 0; }}
  .passage {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 12px; margin: 8px 0; font-size: 13px; line-height: 1.55; }}
  .sec-tag {{ font-weight: 700; color: #1e40af; font-size: 12px; margin-bottom: 3px; }}
  mark {{ background: #fef08a; padding: 0 3px; border-radius: 3px; font-weight: 700; }}
  .choice-row {{ display: flex; gap: 10px; margin-top: 10px; flex-wrap: wrap; align-items: center; }}
  .cbtn {{ background: #f1f5f9; color: #0f172a; border: 1.5px solid #cbd5e1; padding: 7px 14px; border-radius: 6px; font-weight: 600; }}
  .cbtn.active-core {{ background: #059669; color: #fff; border-color: #059669; }}
  .cbtn.active-bg {{ background: #d97706; color: #fff; border-color: #d97706; }}
  .cbtn.active-amb {{ background: #64748b; color: #fff; border-color: #64748b; }}
  input.note {{ flex: 1; min-width: 180px; padding: 6px 9px; border: 1px solid #cbd5e1; border-radius: 5px; font-size: 12.5px; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>CISH P1 Dual-Blind Gold-Standard Workbench — Annotator {annotator_id}</h1>
    <div id="progressTxt" style="font-size:12px;color:#cbd5e1;margin-top:2px;">0 / {len(items)} completed (auto-saved locally)</div>
  </div>
  <div class="controls">
    <button class="btn-muted" onclick="toggleUnlabeled()">Show Unlabeled Only</button>
    <button class="btn-muted" onclick="document.getElementById('resumeFile').click()">Import / Resume JSON</button>
    <input id="resumeFile" type="file" accept=".json" style="display:none" onchange="importJSON(event)"/>
    <button class="btn-primary" onclick="exportJSON()">Export JSON</button>
    <button class="btn-green" onclick="exportCSV()">Export CSV</button>
  </div>
</header>
<main>
  <div class="rubric">
    <b>Blind Annotation Protocol (Pre-Registered, Zero Parser Labels Shown):</b><br/>
    Annotator A and Annotator B score the <b>same 150 edges in independent randomized order</b>, organized into <b>3 balanced blocks of 50 items each</b> (Block 1 = items 1–50, Block 2 = 51–100, Block 3 = 101–150; each block contains exactly 25 arXiv + 25 PubMed Central links). Stopping cleanly after Block 1 (50) or Block 2 (100) still yields a balanced stratified gold subset. Use <b>Import / Resume JSON</b> to continue on another device or hand off remaining blocks.<br/>
    • <b>CORE_METHOD</b>: Substantive methodological, experimental, protocol, dataset, reagent, or primary-baseline reliance.<br/>
    • <b>BACKGROUND_ONLY</b>: Framing, motivation, related-work overview, or general discussion mention without direct methodological use.<br/>
    • <b>AMBIGUOUS</b>: Insufficient snippet evidence or genuinely borderline (use sparingly; click source link if full context is needed).
  </div>
  <div id="list"></div>
</main>
<script>
const ITEMS = {items_json};
const STORE_KEY = "cish_p1_gold150_v2_annotator_{annotator_id}";
let state = JSON.parse(localStorage.getItem(STORE_KEY) || "{{}}");
let onlyUnlabeled = false;

function save() {{
  localStorage.setItem(STORE_KEY, JSON.stringify(state));
  const done = ITEMS.filter(x => state[x.gold_id] && state[x.gold_id].label).length;
  const b1 = ITEMS.filter(x => x.block === 1 && state[x.gold_id] && state[x.gold_id].label).length;
  const b2 = ITEMS.filter(x => x.block === 2 && state[x.gold_id] && state[x.gold_id].label).length;
  const b3 = ITEMS.filter(x => x.block === 3 && state[x.gold_id] && state[x.gold_id].label).length;
  document.getElementById("progressTxt").textContent = `${{done}}/${{ITEMS.length}} done (Block 1: ${{b1}}/50 · Block 2: ${{b2}}/50 · Block 3: ${{b3}}/50 · auto-saved)`;
}}
function importJSON(ev) {{
  const f = ev.target.files && ev.target.files[0];
  if (!f) return;
  const reader = new FileReader();
  reader.onload = () => {{
    try {{
      const data = JSON.parse(reader.result);
      let loaded = 0;
      (data.annotations || []).forEach(a => {{
        if (a.gold_id && (a.label || a.note)) {{
          state[a.gold_id] = {{ label: a.label || "", note: a.note || "", ts: new Date().toISOString() }};
          if (a.label) loaded++;
        }}
      }});
      save(); render();
      alert(`Resumed ${{loaded}} labeled items from ${{f.name}}.`);
    }} catch (err) {{ alert("Invalid JSON file: " + err.message); }}
  }};
  reader.readAsText(f);
}}
function setLabel(gid, lbl) {{
  if (!state[gid]) state[gid] = {{}};
  state[gid].label = lbl;
  state[gid].ts = new Date().toISOString();
  save();
  render();
}}
function setNote(gid, val) {{
  if (!state[gid]) state[gid] = {{}};
  state[gid].note = val;
  save();
}}
function toggleUnlabeled() {{ onlyUnlabeled = !onlyUnlabeled; render(); }}
function esc(s) {{ return String(s||"").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c])); }}
function highlight(s) {{ return esc(s).replace(/\\[\\[CITE: (.*?)\\]\\]/g, "<mark>[$1]</mark>"); }}

function render() {{
  const root = document.getElementById("list");
  root.innerHTML = "";
  ITEMS.forEach(it => {{
    const cur = (state[it.gold_id] || {{}}).label || "";
    const note = (state[it.gold_id] || {{}}).note || "";
    if (onlyUnlabeled && cur) return;
    const div = document.createElement("div");
    div.className = "card" + (cur ? " done" : "");
    const pHtml = (it.passages && it.passages.length)
      ? it.passages.map((p, idx) => `<div class="passage"><div class="sec-tag">Passage ${{idx+1}} · Section: ${{esc(p.section)}}</div><div>${{highlight(p.snippet)}}</div></div>`).join("")
      : `<div class="passage"><i>No inline snippet cached; please click the full-text link above to verify in context.</i></div>`;
    div.innerHTML = `
      <div class="meta">
        <span class="badge" style="background:#dbeafe;color:#1e3a8a">Block ${{it.block}} · #${{it.display_pos}}</span>
        <span class="badge">${{it.gold_id}}</span>
        <span class="badge">${{esc(it.ecosystem_label)}}</span>
        <span class="badge">${{esc(it.domain)}}</span>
        <a href="${{esc(it.fulltext_url)}}" target="_blank" style="color:#0284c7;font-weight:600;">Open Full Text ↗</a>
      </div>
      <div class="title-row"><b>Target (${{it.target_year}}):</b> ${{esc(it.target_title)}}</div>
      <div class="title-row"><b>Cited Precursor:</b> ${{esc(it.source_title)}}</div>
      ${{pHtml}}
      <div class="choice-row">
        <button class="cbtn ${{cur==='CORE_METHOD'?'active-core':''}}" onclick="setLabel('${{it.gold_id}}','CORE_METHOD')">CORE_METHOD</button>
        <button class="cbtn ${{cur==='BACKGROUND_ONLY'?'active-bg':''}}" onclick="setLabel('${{it.gold_id}}','BACKGROUND_ONLY')">BACKGROUND_ONLY</button>
        <button class="cbtn ${{cur==='AMBIGUOUS'?'active-amb':''}}" onclick="setLabel('${{it.gold_id}}','AMBIGUOUS')">AMBIGUOUS</button>
        <input class="note" placeholder="Optional brief rationale..." value="${{esc(note)}}" onchange="setNote('${{it.gold_id}}', this.value)"/>
      </div>`;
    root.appendChild(div);
  }});
  save();
}}

function exportJSON() {{
  const payload = {{
    schema: "triza.cish.p1_gold_annotations.v1",
    annotator: "{annotator_id}",
    exported_utc: new Date().toISOString(),
    annotations: ITEMS.map(it => ({{
      gold_id: it.gold_id,
      label: (state[it.gold_id] || {{}}).label || "",
      note: (state[it.gold_id] || {{}}).note || ""
    }}))
  }};
  const blob = new Blob([JSON.stringify(payload, null, 2)], {{type: "application/json"}});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "p1_gold_150_annotator_{annotator_id}.json";
  a.click();
}}
function exportCSV() {{
  const rows = [["gold_id","ecosystem","domain","label","note"]];
  ITEMS.forEach(it => {{
    const s = state[it.gold_id] || {{}};
    rows.push([it.gold_id, it.ecosystem_label, it.domain, s.label||"", (s.note||"").replace(/"/g,'""')]);
  }});
  const csv = rows.map(r => r.map(v => `"${{v}}"`).join(",")).join("\\n");
  const blob = new Blob([csv], {{type: "text/csv"}});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "p1_gold_150_annotator_{annotator_id}.csv";
  a.click();
}}
render();
</script>
</body>
</html>"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = json.loads(P1_JSON.read_text(encoding="utf-8"))
    paper_map = {p["paper_id"]: p for p in p1["papers"]}

    # Eligible edges: strictly located with >=1 mention (exclude 31 bib-only zero-anchor links)
    elig_arx = [e for e in p1["edges"] if e["ecosystem"] == "ar5iv" and (e["hollow_citation"] or e["core_method_dependency"])]
    elig_pmc = [e for e in p1["edges"] if e["ecosystem"] == "pmc_biomed" and (e["hollow_citation"] or e["core_method_dependency"])]

    rng = random.Random(20261225)

    def stratified_sample(edges_list, target_n):
        # Stratify proportionally by (domain, is_hollow), max 2 edges per target paper for diversity
        buckets = defaultdict(list)
        for e in edges_list:
            buckets[(e["domain"], bool(e["hollow_citation"]))].append(e)
        total = len(edges_list)
        chosen = []
        paper_counts = defaultdict(int)
        # Allocate proportional quotas
        quotas = {}
        rem = target_n
        keys = sorted(buckets.keys())
        for k in keys:
            q = int(round(target_n * len(buckets[k]) / total))
            quotas[k] = min(q, len(buckets[k]))
        diff = target_n - sum(quotas.values())
        for k in sorted(keys, key=lambda x: -len(buckets[x])):
            if diff == 0:
                break
            if diff > 0 and quotas[k] < len(buckets[k]):
                quotas[k] += 1
                diff -= 1
            elif diff < 0 and quotas[k] > 1:
                quotas[k] -= 1
                diff += 1

        for k in keys:
            pool = list(buckets[k])
            rng.shuffle(pool)
            picked = 0
            for e in pool:
                if picked >= quotas[k]:
                    break
                if paper_counts[e["target_id"]] >= 2:
                    continue
                chosen.append(e)
                paper_counts[e["target_id"]] += 1
                picked += 1
            # Relax cap if needed
            if picked < quotas[k]:
                for e in pool:
                    if picked >= quotas[k]:
                        break
                    if e not in chosen:
                        chosen.append(e)
                        picked += 1
        return chosen

    samp_arx = stratified_sample(elig_arx, 75)
    samp_pmc = stratified_sample(elig_pmc, 75)
    # Assign 3 balanced blocks of 50 (each block = 25 arXiv + 25 PMC) so partial completion stays balanced!
    rng.shuffle(samp_arx)
    rng.shuffle(samp_pmc)
    combined_with_block = []
    for blk in (1, 2, 3):
        sl = slice((blk - 1) * 25, blk * 25)
        blk_items = [(blk, e) for e in (samp_arx[sl] + samp_pmc[sl])]
        rng.shuffle(blk_items)
        combined_with_block.extend(blk_items)
    assert len(combined_with_block) == 150

    print(f"Sampled 150 stratified edges across 3 balanced 50-item blocks (25 ar5iv + 25 pmc each). Fetching verbatim contexts...")

    def enrich(idx_blk_edge):
        idx, (blk, e) = idx_blk_edge
        gid = f"GOLD-{idx+1:03d}"
        pr = paper_map.get(e["target_id"], {})
        t_title = pr.get("title") or e["target_id"]
        if e["ecosystem"] == "pmc_biomed":
            url = f"https://europepmc.org/article/PMC/{e['target_id']}"
            passages, status = extract_pmc_contexts(e["target_id"], e.get("source_doi", ""), e.get("source_title", ""))
            eco_lbl = "PubMed Central"
        else:
            aid = pr.get("arxiv_id") or e.get("target_arxiv_id") or ""
            url = f"https://ar5iv.labs.arxiv.org/html/{aid}" if aid else f"https://openalex.org/{e['target_id'].replace('OA_','')}"
            passages, status = extract_ar5iv_contexts(aid, e.get("source_title", ""))
            eco_lbl = "arXiv / ar5iv"
        snip_status = "cached" if passages else f"snippet_missing_use_fulltext_link ({status})"
        blind_item = {
            "gold_id": gid,
            "block": blk,
            "ecosystem_label": eco_lbl,
            "domain": e["domain"],
            "target_id": e["target_id"],
            "target_title": t_title,
            "target_year": e.get("target_year") or pr.get("year"),
            "source_title": e.get("source_title", ""),
            "fulltext_url": url,
            "snippet_status": snip_status,
            "passages": passages,
        }
        key_item = {
            "gold_id": gid,
            "block": blk,
            "ecosystem": e["ecosystem"],
            "domain": e["domain"],
            "regime": e["regime"],
            "target_id": e["target_id"],
            "source_id": e["source_id"],
            "parser_label": "BACKGROUND_ONLY" if e["hollow_citation"] else "CORE_METHOD",
            "total_mentions": e["total_mentions"],
            "method_mentions": e["method_mentions"],
            "substantive_mentions": e["substantive_mentions"],
            "e0_share_pct": e["e0_share_pct"],
            "e1t_share_pct": e["e1t_share_pct"],
        }
        return blind_item, key_item

    blind_items, key_items = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for bi, ki in ex.map(enrich, enumerate(combined_with_block)):
            blind_items.append(bi)
            key_items.append(ki)

    ok_snips = sum(1 for x in blind_items if x["passages"])
    print(f"Context extraction complete: {ok_snips}/150 items have verbatim inline passages cached.")

    # Build INDEPENDENT within-block randomized orders for Annotator A vs Annotator B!
    for ann, ann_seed in (("A", 2026122501), ("B", 2026122502)):
        rng_ann = random.Random(ann_seed)
        ordered = []
        pos = 1
        for blk in (1, 2, 3):
            sub = [dict(x) for x in blind_items if x["block"] == blk]
            rng_ann.shuffle(sub)
            for item in sub:
                item["display_pos"] = pos
                pos += 1
                ordered.append(item)
        (OUT_DIR / f"annotator_{ann}_blind_workbench.html").write_text(
            build_html_workbench(ordered, ann), encoding="utf-8", newline="\n"
        )

    # Write blind CSV (zero parser labels; includes block & explicit snippet_status!)
    csv_path = OUT_DIR / "p1_gold_150_blind.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["block", "gold_id", "ecosystem", "domain", "target_year", "target_title", "source_title", "fulltext_url", "snippet_status", "section_1", "passage_1", "annotator_label", "annotator_note"])
        for x in blind_items:
            p1_sec = x["passages"][0]["section"] if x["passages"] else ""
            p1_txt = x["passages"][0]["snippet"] if x["passages"] else ""
            w.writerow([x["block"], x["gold_id"], x["ecosystem_label"], x["domain"], x["target_year"], x["target_title"], x["source_title"], x["fulltext_url"], x["snippet_status"], p1_sec, p1_txt, "", ""])

    # Write sealed parser key as EXACT LF UTF-8 bytes & hash exact written bytes!
    key_payload = {
        "schema": "triza.cish.p1_gold_sealed_key.v1",
        "warning": "DO NOT OPEN BEFORE COMPLETING DUAL-BLIND HUMAN ANNOTATION",
        "seed": 20261225,
        "n_total": len(key_items),
        "items": key_items,
    }
    key_bytes = (json.dumps(key_payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    key_path = OUT_DIR / "sealed_parser_key_DO_NOT_OPEN.json"
    key_path.write_bytes(key_bytes)
    key_sha = hashlib.sha256(key_path.read_bytes()).hexdigest()

    # Write preregistration manifest (exact LF bytes)
    manifest = {
        "schema": "triza.cish.p1_gold_prereg_manifest.v1",
        "created_utc": "2026-12-25T15:12:00Z",
        "irb_status": "Not human-subjects research: internal domain-expert corpus validation on public open-access articles.",
        "sampling_seed": 20261225,
        "annotator_order_seeds": {"A": 2026122501, "B": 2026122502},
        "balanced_blocks": {"count": 3, "items_per_block": 50, "ar5iv_per_block": 25, "pmc_per_block": 25},
        "sample_size": 150,
        "ecosystem_split": {"ar5iv": 75, "pmc_biomed": 75},
        "verbatim_passages_cached": ok_snips,
        "missing_snippet_items": 150 - ok_snips,
        "sealed_key_sha256": key_sha,
        "primary_metrics": [
            "Inter-annotator raw agreement, Cohen's kappa (95% CI), Gwet's AC1 (full 150 or completed balanced blocks)",
            "Parser vs Human Consensus Accuracy, Precision, Recall, F1 (overall, arXiv, PMC)",
            "Human-consensus PMC vs arXiv background-only gap & Rogan-Gladen calibrated full-corpus estimate"
        ],
    }
    (OUT_DIR / "prereg_manifest_150.json").write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    # Mirror blind files to shared paper directory (excluding sealed key)
    SHARED_GOLD.mkdir(parents=True, exist_ok=True)
    for fn in ("annotator_A_blind_workbench.html", "annotator_B_blind_workbench.html", "p1_gold_150_blind.csv", "prereg_manifest_150.json"):
        (SHARED_GOLD / fn).write_bytes((OUT_DIR / fn).read_bytes())
    print(f"Kit ready in {OUT_DIR} and mirrored (blind files only) to {SHARED_GOLD}")
    print(f"Verified disk Sealed Key SHA-256: {key_sha}")


if __name__ == "__main__":
    main()
