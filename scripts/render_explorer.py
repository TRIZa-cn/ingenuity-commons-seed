"""
Ingenuity Commons — Interactive Macro-to-Micro Explorer Renderer (v0.4)
=====================================================================
Upgrades:
1. Predecessor Contribution Share Estimation (前序工作贡献率):
   - For E1-t micro-graphs with verified Shapley/macro_shapley weights -> displays verified E1-t % (gold/green).
   - For E0 auto-crawled edges -> computes a transparent, reproducible E0 structural+semantic prior %
     combining (a) lexical overlap with target title/abstract, (b) log(1 + cited_by), and (c) recency decay,
     normalized to sum to 100% across each target's incoming predecessors (explicitly badged as E0 prior).
2. Clean non-overlapping Ego-Graph layout:
   - Left column (upstream predecessors): labels right-aligned to the left of nodes (zero curve overlap!).
   - Edge stroke width proportional to contribution share + crisp percentage pill label on every incoming curve!
   - Right Inspector panel displays a ranked Predecessor Contribution Share Bar Chart.
3. Distinct visual shapes:
   - Gold double-ring circle (★) = deep micro-graph available
   - Bright double-ring circle (◎) = drillable lineage hub (degree >= 2)
   - Dashed small diamond (◆) = non-drillable leaf node
"""

import json
import base64
import hashlib
from pathlib import Path
import math
import os
import re

if __package__:
    from .lineage_flow import allocate, historical_view, require
else:
    from lineage_flow import allocate, historical_view, require

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_JSON = os.path.join(REPO_ROOT, "atlas", "human_thought_atlas.json")
AMEND_DIR = os.path.join(REPO_ROOT, "atlas", "amendments")
MICRO_DIR = os.path.join(REPO_ROOT, "atlas", "micro_graphs")
OUT_HTML = os.path.join(REPO_ROOT, "docs", "index.html")

STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "for", "to", "and", "or", "with", "by",
    "from", "via", "using", "based", "towards", "toward", "into", "as", "at",
    "new", "deep", "large", "model", "models", "method", "methods", "system",
    "systems", "analysis", "study", "paper", "auto", "crawled", "round",
    "foundational", "ancestor", "descendant", "awaiting", "volunteer", "byline",
    "audit", "openalex", "high", "impact", "seed",
}


def tokenize(text):
    toks = re.findall(r"[a-z0-9]{3,}", (text or "").lower())
    return {t for t in toks if t not in STOPWORDS}


def enrich_contribution_shares(atlas):
    """Compute transparent E0 prior contribution shares (%) for every target's incoming predecessors."""
    nodes_by_id = {n["id"]: n for n in atlas["nodes"]}
    incoming = {}
    for e in atlas["edges"]:
        incoming.setdefault(e["target"], []).append(e)

    for target_id, in_edges in incoming.items():
        tnode = nodes_by_id.get(target_id)
        if not tnode:
            continue
        t_toks = tokenize(tnode.get("title", "") + " " + tnode.get("summary", ""))
        t_year = tnode.get("year") or 2020

        raw_scores = []
        for e in in_edges:
            snode = nodes_by_id.get(e["source"])
            if not snode:
                raw_scores.append(1.0)
                continue
            s_toks = tokenize(snode.get("title", "") + " " + snode.get("summary", ""))
            # 1. Semantic lexical overlap (1.0 base + 4.5 * Jaccard overlap)
            inter = len(t_toks & s_toks)
            union = max(1, len(t_toks | s_toks))
            sem_score = 1.0 + 4.5 * (inter / union)

            # 2. Log citation impact
            cited = snode.get("cited_by_count") or 500
            cite_score = math.log10(10.0 + max(0, cited))

            # 3. Recency / directness decay (closer in time -> slightly higher direct inspiration prior)
            s_year = snode.get("year") or t_year
            gap = max(0, t_year - s_year)
            recency_score = 1.0 / (1.0 + 0.035 * gap)

            # 4. Curated pillar / relation boost
            pillar_boost = 1.35 if e.get("evidence_tier") == "curated_pillar" else 1.0

            score = sem_score * cite_score * recency_score * pillar_boost
            raw_scores.append(max(0.01, score))

        total_score = sum(raw_scores) or 1.0
        for e, sc in zip(in_edges, raw_scores):
            share_pct = 100.0 * sc / total_score
            e["contrib_share_pct"] = share_pct
            e["contrib_basis"] = (
                "curated_pillar_prior"
                if e.get("evidence_tier") == "curated_pillar"
                else "E0_auto_prior (semantic+citation+recency)"
            )

    # Overlay Append-Only E1-t full-text amendments & domain metadata_patch reclassifications!
    if os.path.isdir(AMEND_DIR):
        edge_lookup = {(e["source"], e["target"]): e for e in atlas["edges"]}
        applied = 0
        reclassified = 0
        for fn in sorted(os.listdir(AMEND_DIR)):
            if not fn.endswith(".jsonl"):
                continue
            with open(os.path.join(AMEND_DIR, fn), "r", encoding="utf-8") as f:
                for ln in f:
                    if not ln.strip():
                        continue
                    am = json.loads(ln)
                    if am.get("action") == "metadata_patch" and am.get("target_type") == "node":
                        tid = am.get("target_id")
                        if tid in nodes_by_id:
                            nd = nodes_by_id[tid]
                            if am.get("new_domain"):
                                old_d = am.get("old_domain") or nd.get("domain")
                                nd["domain"] = am["new_domain"]
                                nd["domain_reclassified_from"] = old_d
                                nd["domain_amendment_id"] = am.get("amendment_id", "")
                                tag = f" [Append-Only 学科纠偏: {old_d} → {am['new_domain']}]"
                                if tag not in (nd.get("summary") or ""):
                                    nd["summary"] = (nd.get("summary") or "") + tag
                                reclassified += 1
                            if am.get("new_year"):
                                nd["year"] = am["new_year"]
                                nd["first_public_year"] = am.get("first_public_year", am.get("old_year"))
                                if am.get("venue_issue"):
                                    nd["venue_issue"] = am["venue_issue"]
                        continue
                    key = (am.get("source"), am.get("target"))
                    if key in edge_lookup:
                        e = edge_lookup[key]
                        e["evidence_tier"] = am.get("evidence_tier", e["evidence_tier"])
                        if am.get("contrib_share_pct") is not None:
                            e["archived_share_pct"] = am["contrib_share_pct"]
                        e["contrib_share_pct"] = am.get("contrib_share_pct", e["contrib_share_pct"])
                        e["contrib_basis"] = f"{am.get('evidence_tier')} ({am.get('role_class', '')})"
                        e["mention_count"] = am.get("mention_count")
                        e["role_class"] = am.get("role_class")
                        e["sections_cited"] = am.get("sections_cited") or []
                        ev = am.get("evidence") or {}
                        e["evidence_quote"] = ev.get("quote", "")
                        e["evidence_url"] = ev.get("source_url", "")
                        e["amendment_id"] = am.get("amendment_id", "")
                        applied += 1
        atlas.setdefault("stats", {})["e1tAuditedEdges"] = applied
        atlas.setdefault("stats", {})["domainReclassifiedNodes"] = reclassified


    # Apply display rounding once per target, *after* the last amendment.
    for target, edges in incoming.items():
        dst = nodes_by_id[target]
        for e in edges:
            src = nodes_by_id[e["source"]]
            year = src.get("first_public_year") or src.get("year")
            require(not year or not dst.get("year") or int(year) <= int(dst["year"]),
                    f"Reversed publication years {src['id']} -> {target}")
        scores = [e["contrib_share_pct"] for e in edges]
        if not any(scores):
            # A set of excluded references is not evidence of attribution.
            continue
        for e, ticks in zip(edges, allocate(scores)):
            e["contrib_share_pct"] = ticks / 10


def load_micro_graphs():
    mapping = {
        "P_GR_1916": ("relativity_micro.json", "Special to General Relativity (21 nodes, 34 edges)"),
        "P_SR_1905": ("relativity_micro.json", "Special to General Relativity (21 nodes, 34 edges)"),
        "C_TRANSFORMER_2017": ("transformer_micro.json", "Transformer to ChatGPT (18 nodes, 12 edges)"),
        "S_TLS13_2018": ("tls13_micro.json", "SSL 3.0 / TLS 1.2 to TLS 1.3 (10 nodes, 6 edges)"),
    }
    res = {}
    for nid, (fname, label) in mapping.items():
        fp = os.path.join(MICRO_DIR, fname)
        if not os.path.exists(fp):
            continue
        raw = json.load(open(fp, "r", encoding="utf-8"))
        details, m_edges, excluded = historical_view(raw)
        m_nodes = []
        for n in raw.get("nodes", []):
            m_nodes.append({
                **details[n["id"]],
                "id": n["id"],
                "title": n.get("title", n["id"]),
                "sub": n.get("sub", ""),
                "date": n.get("date", ""),
                "tier": n.get("tier", ""),
                "detail": n.get("detail", ""),
                "col": n.get("col", 0),
                "slot": n.get("slot", 0),
            })
        res[nid] = {"label": label.split(" (")[0] + f" ({len(m_nodes)} nodes, {len(m_edges)} edges)",
                    "nodes": m_nodes, "edges": m_edges, "excluded": excluded}
    return res


def render(split=False):
    atlas = json.load(open(ATLAS_JSON, "r", encoding="utf-8"))
    from datetime import datetime, timezone
    if __package__:
        from .render_river import render as render_river
    else:
        from render_river import render as render_river
    render_river(atlas, datetime.now(timezone.utc).date().isoformat(),
                 os.path.join(os.path.dirname(OUT_HTML), "river.html"))
    if __package__:
        from .render_river_cyber import render as render_cyber
    else:
        from render_river_cyber import render as render_cyber
    render_cyber(atlas, datetime.now(timezone.utc).date().isoformat(),
                 os.path.join(os.path.dirname(OUT_HTML), "river-cyber.html"))
    enrich_contribution_shares(atlas)
    micro = load_micro_graphs()
    if split:
        atlas['microGraphs'] = micro
    atlas_js = json.dumps(atlas, ensure_ascii=False, separators=(",",":")).replace("<", "\\u003c")
    backup = ""
    if split:
        data = atlas_js.encode("utf8")
        revision = hashlib.sha256(data).hexdigest()[:16]
        Path(OUT_HTML).with_name("atlas_data.json").write_bytes(data)
        backup = '<script id="atlas-backup" type="application/json">' + atlas_js + '</script>'
        atlas_js = f"""await (async () => {{
          const local = () => JSON.parse(document.getElementById("atlas-backup").textContent);
          if (location.protocol === 'file:' || !globalThis.crypto?.subtle) return local();
          try {{
            const response = await fetch("atlas_data.json?v={revision}", {{signal: AbortSignal.timeout(6500)}});
            if (!response.ok) throw Error("HTTP " + response.status);
            const bytes = await response.arrayBuffer();
            const sha = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
            if (Array.from(sha, n => n.toString(16).padStart(2,"0")).join("") !== "{hashlib.sha256(data).hexdigest()}") throw Error("Revision mismatch");
            return JSON.parse(new TextDecoder().decode(bytes));
          }} catch (error) {{
            console.warn("Using matching embedded atlas", error.name);
            return local();
          }}
        }})()"""
    micro_js = 'ATLAS.microGraphs' if split else json.dumps(micro, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>倕思薪火 · TRIZᵃ Ingenuity Commons (TIC) — 人类思想谱系交互全图</title>
<link rel="icon" type="image/svg+xml" href="tic-logo.svg" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #0a0f1c; color: #e2e8f0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif; overflow: hidden; height: 100vh; display: flex; flex-direction: column; }}
  header {{ padding: 9px 18px; background: #111827; border-bottom: 1px solid #1e293b; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
  .brand-wrap {{ display: flex; align-items: center; gap: 11px; }}
  .brand-logo {{ width: 36px; height: 36px; flex-shrink: 0; border-radius: 8px; box-shadow: 0 2px 10px rgba(20,184,166,0.28); }}
  header h1 {{ font-size: 15.5px; color: #38bdf8; letter-spacing: 0.3px; }}
  header h1 sup {{ font-size: 10.5px; color: #fbbf24; margin-left: 1px; }}
  .lang-switch {{ display: flex; gap: 6px; margin-bottom: 12px; }}
  .lang-btn {{ padding: 4px 12px; border-radius: 6px; border: 1px solid #334155; background: #1e293b; color: #94a3b8; font-size: 12px; font-weight: 600; cursor: pointer; }}
  .lang-btn.active {{ background: #0284c7; color: #fff; border-color: #38bdf8; }}
  .stats {{ font-size: 12px; color: #94a3b8; margin-top: 2px; }}
  .controls {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
  .controls select, .controls button, .controls input {{ background: #1e293b; color: #e2e8f0; border: 1px solid #334155; border-radius: 6px; padding: 5px 8px; font-size: 12px; cursor: pointer; }}
  .controls button:hover {{ background: #334155; }}
  .controls label {{ font-size: 12px; color: #cbd5e1; display: flex; align-items: center; gap: 4px; cursor: pointer; }}
  .quick-bar {{ padding: 5px 18px; background: #0c1322; border-bottom: 1px solid #1e293b; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 11px; color: #94a3b8; }}
  .chip {{ background: #1e293b; color: #cbd5e1; border: 1px solid #334155; border-radius: 12px; padding: 2px 9px; font-size: 11px; cursor: pointer; transition: all 0.15s; }}
  .chip:hover {{ background: #0284c7; color: #fff; border-color: #38bdf8; }}
  .tab-bar {{ display: flex; gap: 6px; margin-bottom: 10px; border-bottom: 1px solid #1e293b; padding-bottom: 8px; }}
  .tab-btn {{ flex: 1; padding: 5px 8px; font-size: 12px; font-weight: 600; border-radius: 6px; border: 1px solid #334155; background: #0f172a; color: #94a3b8; cursor: pointer; }}
  .tab-btn.active {{ background: #0284c7; color: #fff; border-color: #38bdf8; }}
  .res-item {{ background: #0f172a; border: 1px solid #1e293b; border-radius: 7px; padding: 8px 10px; margin-bottom: 7px; cursor: pointer; transition: border-color 0.15s; }}
  .res-item:hover {{ border-color: #38bdf8; }}
  .res-title {{ font-size: 12.5px; font-weight: 600; color: #f8fafc; line-height: 1.35; margin-bottom: 4px; }}
  .res-meta {{ font-size: 11px; color: #94a3b8; display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .res-actions {{ margin-top: 5px; display: flex; gap: 6px; }}
  .mini-btn {{ padding: 2px 8px; font-size: 11px; border-radius: 4px; border: 1px solid #334155; background: #1e293b; color: #38bdf8; cursor: pointer; }}
  .mini-btn:hover {{ background: #0284c7; color: #fff; }}
  .cta-pill {{ background: linear-gradient(90deg, #0284c7, #0d9488) !important; color: #fff !important; border: none !important; font-weight: 600; }}
  .controls .tic-dispute{{display:inline-flex;align-items:center;justify-content:center;gap:7px;background:#6ee7d5;color:#062f35;border-radius:8px;font-size:14px;font-weight:700;text-decoration:none;padding:7px 13px;min-height:34px}}.tic-dispute:hover{{filter:brightness(1.09)}}
  .cta-pill:hover {{ filter: brightness(1.12); }}
  .modal-backdrop {{ display: none; position: fixed; inset: 0; background: rgba(2,6,23,0.78); z-index: 999; align-items: center; justify-content: center; padding: 20px; }}
  .modal-backdrop.open {{ display: flex; }}
  .modal-card {{ width: min(820px, 96vw); max-height: 86vh; overflow-y: auto; background: #0f172a; border: 1px solid #334155; border-radius: 12px; padding: 22px 26px; color: #e2e8f0; box-shadow: 0 24px 60px rgba(0,0,0,0.55); line-height: 1.65; font-size: 13.5px; }}
  .modal-head {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1e293b; padding-bottom: 10px; margin-bottom: 14px; }}
  .modal-head h2 {{ font-size: 17px; color: #38bdf8; margin: 0; }}
  .modal-close {{ background: #1e293b; color: #cbd5e1; border: 1px solid #334155; border-radius: 6px; padding: 4px 10px; cursor: pointer; font-size: 13px; }}
  .modal-close:hover {{ background: #ef4444; color: #fff; border-color: #ef4444; }}
  .modal-card h3 {{ font-size: 14.5px; color: #5eead4; margin: 14px 0 6px; }}
  .modal-card p {{ margin: 6px 0; color: #cbd5e1; }}
  .modal-card ul, .modal-card ol {{ margin: 6px 0 8px 20px; color: #cbd5e1; }}
  .modal-card li {{ margin: 4px 0; }}
  .modal-card a {{ color: #38bdf8; text-decoration: none; }}
  .modal-card a:hover {{ text-decoration: underline; }}
  .modal-card pre {{ background: #020617; border: 1px solid #1e293b; border-radius: 8px; padding: 10px 12px; overflow-x: auto; font-size: 12px; color: #a5f3fc; margin: 8px 0; }}
  .tool-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; margin: 10px 0; }}
  .tool-card {{ background: #111827; border: 1px solid #1e293b; border-radius: 8px; padding: 11px 13px; }}
  .tool-card b {{ color: #f8fafc; font-size: 13px; }}
  .tool-card .sub {{ font-size: 11.5px; color: #94a3b8; margin: 4px 0 7px; }}
  #breadcrumbBar {{ padding: 6px 18px; background: #0f172a; border-bottom: 1px solid #1e293b; font-size: 12px; color: #94a3b8; display: flex; align-items: center; justify-content: space-between; }}
  .crumb-btn {{ background: #0284c7; color: #fff; border: none; border-radius: 5px; padding: 3px 10px; font-size: 12px; cursor: pointer; }}
  .crumb-btn:hover {{ background: #0369a1; }}
  main {{ flex: 1; display: flex; position: relative; overflow: hidden; }}
  #canvasWrap {{ flex: 1; position: relative; overflow: hidden; cursor: grab; }}
  #canvasWrap:active {{ cursor: grabbing; }}
  svg {{ width: 100%; height: 100%; }}
  aside {{ width: 370px; background: #111827; border-left: 1px solid #1e293b; padding: 16px; overflow-y: auto; font-size: 13px; line-height: 1.55; }}
  aside h2 {{ font-size: 15px; color: #f8fafc; margin-bottom: 8px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; margin-right: 5px; margin-bottom: 6px; }}
  .b-micro {{ background: #d97706; color: #fff; }}
  .b-hub {{ background: #0284c7; color: #fff; }}
  .b-leaf {{ background: #334155; color: #94a3b8; border: 1px dashed #64748b; }}
  .b-domain {{ background: #312e81; color: #c7d2fe; }}
  .b-e0 {{ background: #1e293b; color: #38bdf8; border: 1px solid #0284c7; }}
  .kv {{ margin: 6px 0; color: #cbd5e1; }}
  .kv b {{ color: #94a3b8; font-weight: 600; }}
  .drill-cta {{ width: 100%; margin: 10px 0; padding: 8px 12px; border-radius: 6px; border: none; font-size: 13px; font-weight: 600; cursor: pointer; background: #0284c7; color: #fff; }}
  .drill-cta:hover {{ background: #0369a1; }}
  .drill-disabled {{ width: 100%; margin: 10px 0; padding: 8px 12px; border-radius: 6px; border: 1px dashed #475569; font-size: 12px; background: #0f172a; color: #64748b; text-align: center; }}
  .contrib-box {{ background: #0f172a; border: 1px solid #1e293b; border-radius: 8px; padding: 10px; margin: 10px 0; }}
  .contrib-row {{ margin: 7px 0; }}
  .contrib-head {{ display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 3px; gap: 6px; }}
  .contrib-name {{ color: #e2e8f0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; cursor: pointer; }}
  .contrib-name:hover {{ color: #38bdf8; text-decoration: underline; }}
  .contrib-pct {{ color: #38bdf8; font-weight: 700; flex-shrink: 0; }}
  .bar-bg {{ height: 6px; background: #1e293b; border-radius: 3px; overflow: hidden; }}
  .bar-fill {{ height: 100%; background: linear-gradient(90deg, #0284c7, #38bdf8); border-radius: 3px; }}
  .legend {{ position: absolute; left: 14px; bottom: 14px; background: rgba(15,23,42,0.94); border: 1px solid #334155; border-radius: 8px; padding: 9px 13px; font-size: 11px; color: #cbd5e1; pointer-events: none; line-height: 1.7; }}
  .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }}
  .shape-icon {{ display: inline-block; font-weight: 700; margin-right: 3px; }}

  .mobile-tools {{ display:none }}
  @media (max-width: 760px) {{
    .controls .cta-pill:last-child {{ order:-2 }}
    .controls .tic-dispute{{order:-3;min-height:44px}}
    .tool-grid {{ grid-template-columns:minmax(0,1fr) }}
    #worker-public {{ overflow-wrap:anywhere }}
    *, *::before, *::after {{ box-sizing:border-box }}
    html, body {{ width:100%; max-width:100vw; height:100dvh; overflow-x:hidden; overflow-y:auto }}
    header {{ padding:10px 12px 6px; gap:6px; flex:none; max-width:100% }}
    header > div {{ min-width:0; max-width:100% }}
    header h1 {{ font-size:14px; line-height:1.3; word-break:break-word }}
    .stats {{ font-size:11px; white-space:normal }}
    .controls,.quick-bar {{ width:100%; flex-wrap:nowrap; overflow-x:auto; scrollbar-width:thin }}
    .controls > *, .quick-bar > *, #breadcrumbBar > * {{ flex:none; white-space:nowrap; min-height:40px; font-size:14px }}
    .controls input[type=text] {{ order:-1; font-size:16px }}
    .controls select {{ max-width:45vw }}
    .quick-bar {{ flex:none; padding:5px 12px }}
    .chip {{ border-radius:20px; padding:4px 14px }}
    #breadcrumbBar {{ flex:none; overflow-x:auto; padding:0 12px }}
    #crumbText {{ display:flex; gap:4px; align-items:center }}
    main {{ flex-direction:column; min-height:440px }}
    #canvasWrap {{ flex:1 1 48%; touch-action:pinch-zoom }}
    aside {{ width:100%; flex:1 1 52%; min-height:0; padding:10px 12px; border-top:1px solid #334155; border-left:0; overflow-wrap:anywhere }}
    .legend {{ display:none; inset:8px 62px auto 8px; max-height:calc(100% - 16px); overflow:auto; touch-action:pan-y; font-size:12px; pointer-events:auto }}
    .legend.shown {{ display:block }}
    .mobile-tools {{ position:absolute; display:flex; flex-direction:column; right:8px; top:8px; gap:5px; z-index:5 }}
    .mobile-tools button {{ background:#111827; border:1px solid #475569; border-radius:8px; color:#e2e8f0; font-size:16px; width:44px; height:44px }}
    .mini-btn,.tab-btn,.lang-btn {{ min-height:42px; padding:6px 12px; font-size:14px }}
    .res-title {{ font-size:15px }}
    .modal-card {{ padding:15px; overflow-wrap:anywhere }}
  }}
</style>
</head>
<body>
<header>
  <div class="brand-wrap">
    <img src="tic-logo.svg" alt="TIC Logo" class="brand-logo" />
    <div>
      <h1>倕思薪火 · TRIZ<sup>a</sup> Ingenuity Commons (TIC) — 人类思想谱系交互全图</h1>
      <div class="stats" id="statsBar"></div><div class="stats" id="overviewCount"></div>
    </div>
  </div>
  <div class="controls">
    <a href="river-cyber.html" style="color:#0f766e">安全星河</a>
    <a class="tic-dispute" href="https://triza.cn/tic/#dispute">帮忙解决一条学术分歧</a>
    <a href="https://triza.cn/tic/" style="color:#0f766e">任务认领</a>
    <a href="river.html" style="display:inline-flex;align-items:center;gap:5px;padding:5px 11px;border-radius:6px;background:linear-gradient(90deg,#0f766e,#0284c7);color:#fff;font-size:12px;font-weight:600;text-decoration:none;box-shadow:0 0 12px rgba(82,236,207,0.35)" title="切换安淇设计的「人类思想的历史长河 · 演进脉络」星河视图">🌌 演进脉络（星河视图）</a>
    <select id="domainFilter" title="按学科领域筛选"><option value="ALL">全部学科领域</option></select>
    <select id="searchScope" title="选择搜索视角">
      <option value="all">全部视角</option>
      <option value="title">按标题/概念</option>
      <option value="author">按学者/作者</option>
      <option value="year">按年份/区间</option>
      <option value="doi">按 DOI / ID</option>
    </select>
    <input id="searchBox" type="text" placeholder="搜概念/作者/2006-2015/DOI..." style="width:195px;cursor:text;" />
    <select id="tierFilter" title="按证据与影响力视角筛选">
      <option value="ALL">全部层级</option>
      <option value="MICRO">★ 含微图谱</option>
      <option value="E1T">✓ 含 E1-t 核验</option>
      <option value="HIGH_CITE">高被引 (≥1,000)</option>
      <option value="SUPER_HUB">核心枢纽 (度≥4)</option>
      <option value="RECLASSIFIED">含学科纠偏</option>
    </select>
    <select id="sortBy" title="结果排序视角">
      <option value="cited_desc">按被引降序</option>
      <option value="year_asc">按演进脉络 (早→晚)</option>
      <option value="year_desc">按最新前沿 (晚→早)</option>
      <option value="degree_desc">按枢纽度数降序</option>
    </select>
    <label><input type="checkbox" id="onlyDrillable" /> 仅可下钻</label>
    <button onclick="resetView()" title="聚焦右侧 2026 最新前沿成果">聚焦 2026 前沿</button>
    <button class="cta-pill" onclick="openModal('aboutModal')">🔥 关于 TIC · 招募倡议</button>
    <button class="cta-pill" onclick="openModal('toolsModal')" style="background:linear-gradient(90deg,#4f46e5,#0284c7)!important">🧰 工具下载 &amp; 参与指南</button>
  </div>
</header>
<div class="quick-bar">
  <span>快捷多视角：</span>
  <span id="dynamicTopDomains" style="display:inline-flex;gap:6px;align-items:center"></span>
  <button class="chip" onclick="applyPreset('e1t')">✓ E1-t 全文核验</button>
  <button class="chip" onclick="applyPreset('micro')">★ 深层微图谱</button>
  <button class="chip" onclick="applyPreset('recent')">🚀 2024–2026 前沿</button>
  <button class="chip" onclick="applyPreset('top5k')">🔥 超高引 ≥5,000</button>
  <button class="chip" onclick="applyPreset('clear')" style="color:#f87171">✕ 清空筛选</button>
</div>
<div id="breadcrumbBar">
  <span id="crumbText">当前视图：<b>宏观全景（默认聚焦右侧 2026 最新前沿）</b> ｜ 💡 <b>鼠标单击节点</b>查看详情与前序贡献率 · <b>双击 ◎ 双环圆</b>下钻看子节点谱系关系</span>
  <button id="backBtn" class="crumb-btn" style="display:none" onclick="goBack()">← 返回上一层</button>
</div>
<main>
  <div id="canvasWrap"><svg id="svg"></svg>
    <div class="mobile-tools">
      <button type="button" aria-label="放大图谱" onclick="zoomCenter(1.3)">＋</button>
      <button type="button" aria-label="缩小图谱" onclick="zoomCenter(1/1.3)">−</button>
      <button type="button" aria-expanded="false" onclick="this.setAttribute('aria-expanded',this.parentElement.nextElementSibling.classList.toggle('shown'))">图例</button>
    </div>
    <div class="legend">
      <div>
        <span class="shape-icon" style="color:#fbbf24">◎</span><b>金色双环圆</b> = 含已挂接微图谱（含 E1-t/Shapley 贡献率） &nbsp;
        <span class="shape-icon" style="color:#38bdf8">◎</span><b>双环实心圆</b> = 可下钻枢纽（边粗细与 % = 前序 E0 初估贡献率） &nbsp;
        <span class="shape-icon" style="color:#64748b">◆</span><b>虚线小菱形</b> = <b>叶子节点（无法下钻）</b>
      </div>
      <div>
        <span class="dot" style="background:#14b8a6"></span>World Models &nbsp;
        <span class="dot" style="background:#a78bfa"></span>Computing &amp; AI &nbsp;
        <span class="dot" style="background:#f97316"></span>Cybersecurity &nbsp;
        <span class="dot" style="background:#38bdf8"></span>Physics &nbsp;
        <span class="dot" style="background:#34d399"></span>Biology &amp; Med &nbsp;
        <span class="dot" style="background:#fbbf24"></span>Math &amp; GameTheory &nbsp;
        <span class="dot" style="background:#fb7185"></span>Systems &amp; Standards &nbsp;
        <span class="dot" style="background:#94a3b8"></span>Hardware &nbsp;
        <span class="dot" style="background:#f472b6"></span>Chemistry &amp; Materials &nbsp;
        <span class="dot" style="background:#e879f9"></span>Humanities, Education &amp; Policy
      </div>
      <div style="margin-top:4px;color:#38bdf8;font-weight:600">💡 操作提示：鼠标单击节点 → 右侧查看详情与前序贡献率 ｜ 双击 ◎ 双环圆 → 下钻查看子节点谱系关系 ｜ 滚轮缩放 / 拖拽向左浏览历史</div>
    </div>
  </div>
  <aside id="inspector">
    <h2>节点详情 &amp; 前序贡献率</h2>
    <p style="color:#94a3b8">单击任意节点即可在右侧查看<b>前序工作贡献率排行榜</b>；<b>双击双环圆（◎）</b>下钻后，每条上游连线上都会直接显示贡献率百分比与粗细权重。</p>
  </aside>
</main>

<div id="aboutModal" class="modal-backdrop" onclick="if(event.target===this)closeModal('aboutModal')">
  <div class="modal-card">
    <div class="modal-head">
      <div style="display:flex;align-items:center;gap:10px">
        <img src="tic-logo.svg" alt="TIC Logo" style="width:28px;height:28px;border-radius:6px" />
        <h2>倕思薪火 · TRIZ<sup>a</sup> Ingenuity Commons (TIC)</h2>
      </div>
      <button class="modal-close" onclick="closeModal('aboutModal')">✕ 关闭 / Close</button>
    </div>
    <div class="lang-switch">
      <button id="btnAboutZh" class="lang-btn active" onclick="setAboutLang('zh')">中文倡议书</button>
      <button id="btnAboutEn" class="lang-btn" onclick="setAboutLang('en')">English Manifesto</button>
    </div>
    <div id="aboutZh">
      <p style="color:#5eead4;font-weight:600">以倕思之法，传人类思想薪火 · 「倕思」= TRIZ<sup>a</sup> + Ingenuity（百工巧思），「薪火」= Commons（人类知识公地），全称 TRIZ<sup>a</sup> Ingenuity Commons（简称 TIC）</p>
      <p>过去几年，刘文印带领团队基于 TRIZ 创新理论，研发了端到端的创新构思与开发平台 <b>倕思（TRIZ<sup>a</sup>，<a href="https://triza.cn" target="_blank">triza.cn</a>）</b>。在一系列真实科研与工程任务中，我们亲身验证了这套理论、方法和工具的有效性。如今，我们依托开放协作网络 <b>倕思网（TRIZ<sup>a</sup>Net）</b>，正式发起 <b>「倕思薪火」人类思想谱系计划（TIC）</b>，面向全球科研人员、工程师与高校师生招募志愿者，共同构建一份公开、可追溯、可核查的 <b>人类思想谱系交互全图</b>。</p>
      <h3>三大使命与愿景（并严守四大结构性陷阱防火墙）</h3>
      <ol>
        <li><b>坚守纯净人类思想谱系与科学真理的洁净室（抗 GEO 污染与静态标签漂移）</b>：在生成式引擎优化（GEO）、合成废料、静态空心引用（70.4%）与底层标识漂移（如癌症研究 MC38 细胞系不同来源株仅共享 35.3% 非同义突变）持续侵蚀科学根基的当下，借助 AI 提效与人类严格双盲复核，为全人类守护一块只增不改、直达底层原始证据的真理宝库。</li>
        <li><b>后 AI 时代人机共创科学真理的开放实验台（反单队孤证、反自评泡沫、证伪同等加权）</b>：通过 Byline 过程溯源（区分独立见证 <code>E1-t</code> 与可摆拍自述 <code>E1-p</code>），正式将 <b>「阴性结果与严格证伪边（<code>falsification / negative_result</code>）」设为与正面验证同权甚至加权（<code>1.0×–1.5×</code>）</b>的功劳项与课程学分项，彻底消灭科研“只报喜不报忧”的发表偏倚；重点难题推行 <b>每题双盲两队独立交叉验证</b>，并仿照 <b>TRIZ 五级发明等级 × 朗道对数尺度（L1–L5）</b>以数量级区分问题、贡献与人才，严禁自封等级（参见本项目的 <a href="TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html" target="_blank">自指人机协作思想谱系交互图 v3.1 →</a>）。</li>
        <li><b>下一代基座大模型与世界模型的理想高质量数据底座（反商业闭源与零地缘排斥）</b>：永久 <code>CC BY-SA 4.0</code> / <code>Apache-2.0</code>、<b>全球零地缘政治排斥</b>，持续沉淀严格时序因果（<code>src ≤ dst</code>）的机器优先 Parquet/CSR 思想谱系，并定期向全球公开发布 <b>《TIC 年度跨学科 100 大科学猜想与博士开题悬赏榜》</b>，为科研人员与下一代世界模型提供纯净、高信噪比的推理基座。</li>
      </ol>
      <h3>警惕并规避 AI 科研时代的四大结构性陷阱</h3>
      <ul>
        <li><b>陷阱 1｜商业垄断与地缘排斥</b>：拒绝闭源额度绑架与地域排除，坚持永久开源公地与双院分权（理事会筹资 vs STSC 独立学术裁决）。</li>
        <li><b>陷阱 2｜“单队孤证”与发表偏倚</b>：坚持 <b>每题双盲两队独立交叉验证</b>，并对 <b>阴性结果与严格证伪边（<code>1.0×–1.5×</code>）</b>同等或加权计功，坚决避免虚夸。</li>
        <li><b>陷阱 3｜不透明的“自评自封”泡沫</b>：拒绝黑箱自封高阶突破，采用 <b>TRIZ × 朗道对数尺度（L1–L5）</b> 绑定公开 <code>E1-t</code> 实证与历史时间窗口沉淀。</li>
        <li><b>陷阱 4｜停留在静态表面与 GEO 噪声</b>：穿透静态被引数与目录标签，直达全文方法锚点、可执行代码沙箱与结构化数据湖仓（详见 <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/TIC_CONTRIBUTION_PROTOCOL_V1.2.md" target="_blank">贡献协议与量级规范 v1.2 →</a>）。</li>
      </ul>
      <h3>你可以这样参与 TIC 共建（自查即共创 · 零门槛）</h3>
      <ol>
        <li><b>论文离线自查即共创（推荐学者与课题组 · <code>triza-paper-audit v1.3.1</code>）</b>：在自己电脑 <b>100% 离线</b>体检已发表论文与未发表草稿（统计一致性、AI 幽灵文献、转引连错与图像取证；<b>未发表原稿零外发</b>）。对已发表论文定位出的公开 <code>E1-auto</code> 候选引用边，经您逐条查看知情清单并明确同意后一键推送至 <a href="https://triza.cn/tic/#paper-audit" target="_blank">TIC 交件页</a>，顺手在人类思想星河中标定自己团队的坐标（参见发起人 <a href="https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md" target="_blank">369 篇生涯论文 0 隐私公开自查报告 →</a>）。</li>
        <li><b>零代码 3 分钟网页人工核查与外部双盲验证</b>：直接打开 <a href="https://triza.cn/tic/#review" target="_blank">论文核查台</a> / <a href="https://triza.cn/tic/#dispute" target="_blank">学术分歧复核</a> 裁决高价值方法继承边，或匿名参与 <a href="https://triza.cn/tic/cish-gold150.html" target="_blank">150 题跨学科方法继承外部双盲验证工作台</a>（不收姓名与 IP；阴性证伪与纠错同等甚至加权记功）。</li>
        <li><b>1 分钟轻量包自动扩图（<code>TIC-Worker-RC2.8.zip</code>）</b>：免注册免 Git，两下回车或交由本机 AI Agent 按十大学科缺口补充 <code>E0</code> 候选节点，并在 <a href="https://triza.cn/tic/#upload" target="_blank">官网交件页</a> 拿加密回执。</li>
        <li><b>先存证后公开 &amp; Git PR 进阶共创（<code>triza-byline v1.0.2</code>）</b>：未发表阶段性成果支持在 <a href="https://triza.cn/tic/#ideas" target="_blank">贡献存证页</a> <b>先交 SHA-256 占位、公开后再核验（Commit-Now, Reveal-Later）</b>，所有核验补正按 Append-Only 永久留痕署名。</li>
      </ol>
      <h3>永久开源许可与最新开放研究进展（2027-01-01）</h3>
      <ul>
        <li><b>开源协议与实时规模</b>：全部代码与工具采用 <b>Apache-2.0</b>，公共谱系数据采用 <b>CC BY-SA 4.0</b>；主干全图已汇聚 <b>8,633 节点 / 11,516 有向边</b>（含 <a href="river-cyber.html" target="_blank">网安百年星河 718 节点</a>、616 条跨源互证与 168 条盲审分歧卡）。</li>
        <li><b>最新开放成果</b>：<a href="https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md" target="_blank">发起人 369 篇生涯论文 0 隐私自查公开示范（0 撤稿 · 0 幽灵文献 · 1,135 条 E1-auto 候选边）</a> · <a href="https://triza.cn/tic/cish-gold150.html" target="_blank">150 题外部双盲验证工作台</a> · <a href="TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html" target="_blank">TRIZᵃNet &amp; TIC 自指谱系交互图 v3.1</a> · <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/WORLD-MODELS-FORECAST-2026-2030.md" target="_blank">World Models 2026–2030 盲封预测协议</a> · <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/WDO_2027_WORLD_DATA_CONGRESS_FORUM_PROPOSAL.md" target="_blank">WDO 2027 世界数据大会分论坛提案</a> · 跨生态实证（944 篇全文、6,781 条匹配引用边；2 位共同作者 150 边双盲初标 90 条共识中 <code>E1-t</code> ROC-AUC <b>0.876</b> [PMC 0.934] vs <code>E0</code> <b>0.470</b>，<i>P</i> = 0.00040；外部独立学者盲标开放进行中）。</li>
        <li><b>联系与加入</b>：通过 GitHub Issue / PR 直接参与（<a href="https://github.com/TRIZa-cn/ingenuity-commons-seed" target="_blank">TRIZa-cn/ingenuity-commons-seed</a>），或访问 <a href="https://triza.cn" target="_blank">triza.cn</a> 联系团队（<code>liuwy@zgclab.edu.cn</code>）。</li>
      </ul>
    </div>
    <div id="aboutEn" style="display:none">
      <p style="color:#5eead4;font-weight:600">Passing the Torch of Human Ingenuity through TRIZ<sup>a</sup> · TRIZ<sup>a</sup> Ingenuity Commons (TIC; Chinese: 倕思薪火 — Chuisī fuses TRIZ<sup>a</sup> + Ingenuity; Xīnhuǒ embodies the open knowledge Commons)</p>
      <p>Over the past several years, Wenyin Liu and collaborators built <b>TRIZ<sup>a</sup> (<a href="https://triza.cn" target="_blank">triza.cn</a>)</b>, an end-to-end ideation and development platform grounded in TRIZ methodology. Built atop the open collaboration network <b>TRIZ<sup>a</sup>Net</b>, we launch <b>TRIZ<sup>a</sup> Ingenuity Commons (TIC)</b> and invite volunteers worldwide to co-build an open, auditable, interactive <b>Atlas of Human Thought Lineage</b>.</p>
      <h3>Three Core Missions &amp; Four Structural Anti-Trap Safeguards</h3>
      <ol>
        <li><b>An Anti-GEO Sanctuary for Pure Human Thought &amp; Scientific Truth</b>: As GEO sludge, static hollow citations (70.4%), and underlying lineage drift (e.g., MC38 tumor cell-line sublines sharing only 35.3% non-synonymous variants) erode public science, TIC pairs AI efficiency with strict human dual-blind verification to safeguard an append-only bedrock anchored in primary evidence.</li>
        <li><b>An Open Testbed for Post-AI Co-Creation (Anti-Hype, Equal/Bonus Falsification Credit, Dual-Team Verification)</b>: Using Byline process provenance (<code>E1-t</code> vs <code>E1-p</code>), TIC formally awards <b>equal or bonus weight (<code>1.0×–1.5×</code>) to rigorous negative results &amp; falsification edges (<code>falsification / negative_result</code>)</b> to eliminate positive-only publication bias, mandates <b>Dual-Team Independent Cross-Verification</b> on flagship conjectures, and adopts a <b>TRIZ × Landau Logarithmic Order-of-Magnitude Scale (L1–L5)</b> with strict bans on self-awarded tiers (<a href="TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html" target="_blank">Reflexive Lineage Explorer v3.1 →</a>).</li>
        <li><b>High-Purity Data for Foundation &amp; World Models — With Zero Geopolitical Exclusion</b>: Permanently open (<code>CC BY-SA 4.0</code> / <code>Apache-2.0</code>) with <b>global non-exclusion</b>, TIC curates chronologically strict (<code>src ≤ dst</code>) Parquet/CSR lineage and publishes the open <b>Annual TIC Top-100 Cross-Disciplinary Conjectures &amp; PhD Thesis Bounty</b>.</li>
      </ol>
      <h3>Four Structural Traps TIC Explicitly Guards Against</h3>
      <ul>
        <li><b>Trap 1 — Commercial Enclosure &amp; Geopolitical Exclusion</b>: Permanently open commons, zero geographic bans, strict separation between funding Council and independent STSC.</li>
        <li><b>Trap 2 — Single-Team Echo &amp; Positive-Result Publication Bias</b>: <b>Dual-Team Independent Cross-Verification</b> per key conjecture plus <b>equal/bonus credit (<code>1.0×–1.5×</code>) for negative results &amp; falsification</b>.</li>
        <li><b>Trap 3 — Self-Awarded Hype Ratings</b>: Grounded <b>TRIZ × Landau Logarithmic Scale (L1–L5)</b> requiring public <code>E1-t</code> evidence and time-tested reproducibility.</li>
        <li><b>Trap 4 — Surface Metadata &amp; GEO Contamination</b>: Penetrating static labels down to full-text anchors, executable sandboxes, and columnar lakehouse provenance (<a href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/TIC_CONTRIBUTION_PROTOCOL_V1.2.md" target="_blank">Protocol v1.2 →</a>).</li>
      </ul>
      <h3>How You Can Contribute (Self-Audit as Co-Creation)</h3>
      <ol>
        <li><b>Self-Audit Your Papers Locally &amp; Co-Create (<code>triza-paper-audit v1.3.1</code>)</b>: Audit published papers or unpublished drafts <b>100% offline</b> for statistical consistency, AI ghost references, citation error propagation, and image forensics (<b>zero upload of unpublished drafts</b>). After reviewing an itemized zero-PII consent list, optionally submit public <code>E1-auto</code> edges from published papers to <a href="https://triza.cn/tic/#paper-audit" target="_blank">TIC</a>—see our founder's <a href="https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md" target="_blank">369-paper zero-PII public self-audit benchmark →</a>.</li>
        <li><b>3-Min Web Review &amp; External Dual-Blind Validation</b>: Adjudicate high-value edges or disputes directly at <a href="https://triza.cn/tic/#review" target="_blank">triza.cn/tic</a>, or join the anonymous <a href="https://triza.cn/tic/cish-gold150.html" target="_blank">150-edge external blind benchmark workbench</a> (no name, email, or IP recorded; falsification carries equal/bonus credit).</li>
        <li><b>1-Min Balanced Expansion (<code>TIC-Worker-RC2.8.zip</code>)</b>: Zero-signup worker expanding all ten disciplines with local claim receipts and read-only OpenAlex lookups.</li>
        <li><b>Commit-Now, Reveal-Later &amp; Append-Only PRs (<code>triza-byline v1.0.2</code>)</b>: Pre-publication teams can anchor a SHA-256 commitment at <a href="https://triza.cn/tic/#ideas" target="_blank">triza.cn/tic/#ideas</a> and reveal verified provenance only after public release.</li>
      </ol>
      <h3>Open Licenses &amp; Latest Open Research (2027-01-01)</h3>
      <ul>
        <li><b>Licensing &amp; Live Atlas</b>: <b>Apache-2.0</b> (code) &amp; <b>CC BY-SA 4.0</b> (data); live main graph holds <b>8,633 nodes / 11,516 edges</b> (including the 718-node <a href="river-cyber.html" target="_blank">Cybersecurity River</a>, 616 corroborations, and 168 blind dispute cards).</li>
        <li><b>Open Benchmarks</b>: <a href="https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md" target="_blank">369-Paper Zero-PII Self-Audit Showcase (0 retractions, 0 ghost refs, 1,135 E1-auto edges)</a> · <a href="https://triza.cn/tic/cish-gold150.html" target="_blank">150-Edge External Blind Workbench</a> · <a href="TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html" target="_blank">Reflexive Lineage Explorer v3.1</a> · <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/WORLD-MODELS-FORECAST-2026-2030.md" target="_blank">Sealed 2026–2030 World Models Forecast Registry</a> · Empirical audits (944 full texts, 6,781 links; 150-edge dual-blind co-author pilot, 90 agreed: <code>E1-t</code> ROC-AUC <b>0.876</b> [PMC 0.934] vs <code>E0</code> <b>0.470</b>, <i>P</i> = 0.00040; independent external blind validation open).</li>
        <li><b>Join Us</b>: Open a GitHub Issue or PR at <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed" target="_blank">TRIZa-cn/ingenuity-commons-seed</a> or contact <code>liuwy@zgclab.edu.cn</code>.</li>
      </ul>
    </div>
  </div>
</div>

<div id="toolsModal" class="modal-backdrop" onclick="if(event.target===this)closeModal('toolsModal')">
  <div class="modal-card">
    <div class="modal-head">
      <h2>🧰 倕思薪火 (TIC) 工具下载与 3 步参与指南</h2>
      <button class="modal-close" onclick="closeModal('toolsModal')">✕ 关闭</button>
    </div>
    <p><a href="https://triza.cn/tic/" target="_blank" rel="noopener">直接在线核查一篇论文</a> 或参与 <a href="https://triza.cn/tic/cish-gold150.html" target="_blank" rel="noopener">150 题匿名外部双盲验证</a>，无需安装；也推荐先用 <code>triza-paper-audit v1.3.1</code> <b>本地离线自查自己论文并顺手共创</b>。使用本地补图包时，可在 <a href="https://triza.cn/tic/#upload" target="_blank" rel="noopener">官网交件</a> 并保存回执。只交公开书目，勿上传私人凭证或未发表原稿。</p>
    <div class="tool-grid">
      <div class="tool-card" style="border-color:rgba(16,185,129,0.55);background:rgba(16,185,129,0.08)">
<div id="worker-public"><small>内置核验版</small> · <a target="_blank" rel="noopener" href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/TIC_VOLUNTEER_INVITATION_CARD_10SEC.md">志愿者招募令</a> · <a target="_blank" rel="noopener" href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/GRADUATE_SCHOOL_INITIATIVE_TIC.md">教师与学生倡议书</a><details><summary>展开转发文案 · 志愿者 / 课堂</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><pre style="white-space:pre-wrap;overflow-wrap:anywhere"></pre></details></div>
        <b>1. 外部志愿者 30 秒一键启动包（<span data-worker-version>RC2.8</span> · 推荐）</b>
        <div class="sub">免注册、免审批、免 Git · 支持两下回车或 <code>python -B run.py --auto</code> 自动分配 <code>v-</code> 公开代号并按 10 大学科缺口补图，只读查 OpenAlex、默认不自动上传，自动交件须本人明确同意。</div>
        <a data-worker-zip href="https://triza.cn/tic/TIC-Worker-RC2.8.zip" target="_blank">下载 TIC-Worker-<span data-worker-version>RC2.8</span>.zip →</a><br/>
        <a data-worker-sum href="https://triza.cn/tic/TIC-Worker-RC2.8.zip.sha256" target="_blank" style="font-size:11.5px;color:#34d399">官方整包 SHA-256 校验清单 →</a> · <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed/blob/main/docs/TIC_VOLUNTEER_INVITATION_CARD_10SEC.md" target="_blank" style="font-size:11.5px;color:#93c5fd">10 秒转发话术卡 →</a>
      </div>
      <div class="tool-card">
        <b>2. 倕思桌面端 &amp; 插件下载中心</b>
        <div class="sub">TRIZa.cn 官方应用、TRIZaNet 协作网及全套插件（含问题分析、构思、决策、谱系）。</div>
        <a href="https://triza.cn/app/#downloads" target="_blank">前往 triza.cn/app/#downloads →</a>
      </div>
      <div class="tool-card">
        <b>3. triza-paper-audit v1.3.1 &amp; triza-byline v1.0.2（自查即共创 · 离线审计）</b>
        <div class="sub">Apache-2.0 · 100% 本地离线体检论文（statcheck / GRIM / Carlisle / AI 幽灵文献 / 转引连错复制 / 图像取证），已发表论文公开 <code>E1-auto</code> 边经知情同意一键推送 TIC；搭配 Byline 记录人机二维贡献。</div>
        <a href="https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1" target="_blank" rel="noopener">triza-paper-audit v1.3.1 →</a> · <a href="https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md" target="_blank" rel="noopener">369 篇 0 隐私自查示范 →</a><br/>
        <a href="https://github.com/TRIZa-cn/triza-byline/releases/download/v1.0.2/triza-byline-1.0.2.zip" target="_blank" rel="noopener">Byline 1.0.2 · GitHub</a> · <a href="https://triza.cn/app/#downloads" target="_blank" rel="noopener">官网下载中心</a>
      </div>
      <div class="tool-card">
        <b>4. TIC 星河视图、150 题外部盲标 &amp; 开源公地仓</b>
        <div class="sub">CC BY-SA 4.0 数据 + Apache-2.0 代码 · 实时 8,633 节点 / 11,516 边交互星河、网安百年星河与 150 题匿名外部双盲验证工作台。</div>
        <a href="river.html" target="_blank">演进脉络星河图 →</a> · <a href="river-cyber.html" target="_blank">网安星河 →</a> · <a href="https://triza.cn/tic/cish-gold150.html" target="_blank" rel="noopener">150 题外部盲标 →</a> · <a href="https://github.com/TRIZa-cn/ingenuity-commons-seed" target="_blank">GitHub →</a>
      </div>
    </div>
    <h3>路径 A：外部志愿者 / AI Agent 30 秒零门槛起步（推荐，免 Git、免报备）</h3>
    <pre># 1. 下载 TIC-Worker-<span data-worker-version>RC2.8</span>.zip 并核对官方 SHA-256：
#    <span data-worker-hash>ee6cf32254f8570a9a9788148a6f75f0cbe292013d1adfd9334e616f1cace72b</span>
# 2. 解压到独立目录，Windows 双击 run.bat 按两次回车（macOS/Linux: sh run.sh），
#    或直接让本机 AI Agent 运行（免申请代号和学科，按代号在缺口最大的三个学科中选一门）：
python -B run.py --check
python -B run.py --auto
# 默认不自动交件。可选：运行 python -B run.py --upload on，阅读并手动确认。
# python -B run.py --resume 只续交；--upload off 关闭。

# 3. 仅手动模式：在 https://triza.cn/tic/#upload 选择本轮 TIC-*.zip，核对摘要后交件，保留回执。
#    私密认领凭证自动保存在本机 ~/.tic-volunteer/claims/（请私密备份，切勿分享）。</pre>
    <h3>路径 B：开发者 Git PR 进阶通道（本地离线审计 + Append-Only 追加）</h3>
    <pre>git clone https://github.com/TRIZa-cn/ingenuity-commons-seed.git
cd ingenuity-commons-seed
python scripts/verify_pr.py --atlas-dir atlas --base-ref origin/main --repo-dir .
# 校验 PASS 后提交 Pull Request；经自动 CI 与独立人类复核后永久署名并入全图！</pre>
    <p><a href="https://triza.cn/tic/#ideas">团队贡献存证</a> · 发表前只交 SHA-256，留存原件，公开后再核验署名。<a href="https://triza.cn/tic/#paper-audit">论文审计与公开引用预览</a> · 未发表稿件仅在本地离线自查。</p>
  </div>
</div>
{backup}
<script>
async function loadAtlas() {{
const ATLAS = {atlas_js};
const MICRO = {micro_js};
const DOMAIN_COLORS = {{
  "World Models": "#14b8a6",
  "Computing & AI": "#a78bfa",
  "Cybersecurity": "#f97316",
  "Physics": "#38bdf8",
  "Biology & Medicine": "#34d399",
  "Biology & Med": "#34d399",
  "Math & GameTheory": "#fbbf24",
  "Systems & Standards": "#fb7185",
  "Engineering & Hardware": "#94a3b8",
  "Hardware": "#94a3b8",
  "Chemistry & Materials": "#f472b6",
  "Humanities, Education & Policy": "#e879f9"
}};

const nodeById = new Map();
const inMap = new Map(), outMap = new Map();
ATLAS.nodes.forEach(n => {{ nodeById.set(n.id, n); inMap.set(n.id, []); outMap.set(n.id, []); }});
ATLAS.edges.forEach(e => {{
  if (outMap.has(e.source)) outMap.get(e.source).push(e);
  if (inMap.has(e.target)) inMap.get(e.target).push(e);
}});

function getNodeKind(n) {{
  if (MICRO[n.id]) return "micro";
  const deg = (inMap.get(n.id)?.length || 0) + (outMap.get(n.id)?.length || 0);
  if (deg >= 2) return "hub";
  return "leaf";
}}

const drillableCount = ATLAS.nodes.filter(n => getNodeKind(n) !== "leaf").length;
const leafCount = ATLAS.nodes.length - drillableCount;
document.getElementById("statsBar").textContent =
  `总节点: ${{ATLAS.nodes.length}}（可下钻 ◎ ${{drillableCount}} · 叶子终点 ◆ ${{leafCount}}）| 有向边: ${{ATLAS.edges.length}} | 已完成轮次: Round ${{ATLAS.stats.completedRounds || 3}} | 数据许可: ${{ATLAS.dataLicense}}`;

const allDomains = Array.from(new Set(ATLAS.nodes.map(n => n.domain))).sort();
const df = document.getElementById("domainFilter");
const orderedDomains = [];
if (allDomains.includes("Computing & AI")) orderedDomains.push({{ val: "Computing & AI", lbl: "Computing & AI（含 World Models）" }});
if (allDomains.includes("World Models")) orderedDomains.push({{ val: "World Models", lbl: "  ↳ World Models（AI 专项）" }});
allDomains.filter(d => d !== "Computing & AI" && d !== "World Models").forEach(d => orderedDomains.push({{ val: d, lbl: d }}));
orderedDomains.forEach(item => {{ const o = document.createElement("option"); o.value = item.val; o.textContent = item.lbl; df.appendChild(o); }});

let lastMacroPos = new Map();
let lastFilteredNodes = [];
let selectedNodeId = null;
let inspectorMode = "results";

function hasE1tEdge(nid) {{
  return (inMap.get(nid) || []).some(e => e.evidence_tier === "E1-t_fulltext_audited");
}}

function matchYearQuery(year, q) {{
  if (!year) return false;
  const rng = q.match(/^(\\d{{4}})\\s*[-–~]\\s*(\\d{{4}})$/);
  if (rng) return year >= parseInt(rng[1], 10) && year <= parseInt(rng[2], 10);
  const ge = q.match(/^>=\\s*(\\d{{4}})$/);
  if (ge) return year >= parseInt(ge[1], 10);
  const le = q.match(/^<=\\s*(\\d{{4}})$/);
  if (le) return year <= parseInt(le[1], 10);
  return String(year).includes(q);
}}

function getFilteredNodes() {{
  const dom = df.value;
  const scope = document.getElementById("searchScope").value;
  const tier = document.getElementById("tierFilter").value;
  const sortBy = document.getElementById("sortBy").value;
  const onlyD = document.getElementById("onlyDrillable").checked;
  const q = document.getElementById("searchBox").value.trim().toLowerCase();

  let list = ATLAS.nodes.filter(n => {{
    // Hierarchy: selecting "Computing & AI" includes its subfield "World Models"
    if (dom === "Computing & AI") {{
      if (n.domain !== "Computing & AI" && n.domain !== "World Models") return false;
    }} else if (dom !== "ALL" && n.domain !== dom) {{
      return false;
    }}
    if (onlyD && getNodeKind(n) === "leaf") return false;
    const deg = (inMap.get(n.id)?.length || 0) + (outMap.get(n.id)?.length || 0);
    if (tier === "MICRO" && !MICRO[n.id]) return false;
    if (tier === "E1T" && !hasE1tEdge(n.id)) return false;
    if (tier === "HIGH_CITE" && (n.cited_by_count || 0) < 1000) return false;
    if (tier === "SUPER_HUB" && deg < 4) return false;
    if (tier === "RECLASSIFIED" && !n.domain_reclassified_from) return false;

    if (q) {{
      if (scope === "title") {{
        if (!(n.title || "").toLowerCase().includes(q) && !(n.summary || "").toLowerCase().includes(q)) return false;
      }} else if (scope === "author") {{
        if (!String(n.authors || "").toLowerCase().includes(q)) return false;
      }} else if (scope === "year") {{
        if (!matchYearQuery(n.year, q)) return false;
      }} else if (scope === "doi") {{
        if (!((n.doi || "") + " " + n.id + " " + (n.openalex_id || "")).toLowerCase().includes(q)) return false;
      }} else {{
        const hay = ((n.title || "") + " " + (n.authors || "") + " " + (n.year || "") + " " + n.id + " " + (n.doi || "") + " " + (n.domain || "") + " " + (n.summary || "")).toLowerCase();
        if (q.match(/^(\\d{{4}}\\s*[-–~]\\s*\\d{{4}}|>=\\s*\\d{{4}}|<=\\s*\\d{{4}})$/)) {{
          if (!matchYearQuery(n.year, q)) return false;
        }} else if (!hay.includes(q)) {{
          return false;
        }}
      }}
    }}
    return true;
  }});

  list.sort((a, b) => {{
    if (sortBy === "year_asc") return (a.year || 9999) - (b.year || 9999);
    if (sortBy === "year_desc") return (b.year || 0) - (a.year || 0);
    if (sortBy === "degree_desc") {{
      const da = (inMap.get(a.id)?.length || 0) + (outMap.get(a.id)?.length || 0);
      const db = (inMap.get(b.id)?.length || 0) + (outMap.get(b.id)?.length || 0);
      return db - da || (b.cited_by_count || 0) - (a.cited_by_count || 0);
    }}
    return (b.cited_by_count || 0) - (a.cited_by_count || 0);
  }});
  return list;
}}

window.focusNode = function(id) {{
  selectedNodeId = id;
  const cur = viewStack[viewStack.length - 1];
  if (cur.mode === "macro" && !lastMacroPos.has(id)) renderMacro();
  if (cur.mode === "macro" && lastMacroPos.has(id)) {{
    const p = lastMacroPos.get(id);
    const rect = wrap.getBoundingClientRect();
    scale = Math.max(scale, 0.95);
    tx = rect.width * 0.45 - p.x * scale;
    ty = rect.height * 0.48 - p.y * scale;
    renderMacro();
  }}
  inspectorMode = "detail";
  selectNode(id);
}};

window.switchTab = function(mode) {{
  inspectorMode = mode;
  if (mode === "results") renderResultsPanel();
  else if (selectedNodeId) selectNode(selectedNodeId);
}};

function renderResultsPanel() {{
  const list = lastFilteredNodes;
  const show = list.slice(0, 80);
  const tabHtml = `<div class="tab-bar">
    <button class="tab-btn active" onclick="switchTab('results')">📋 检索命中 (${{list.length}})</button>
    <button class="tab-btn" onclick="switchTab('detail')">🔍 节点详情</button>
  </div>`;
  if (!list.length) {{
    document.getElementById("inspector").innerHTML = tabHtml + `<p style="color:#94a3b8">当前视角下没有匹配节点，可切换搜索视角或点击“清空筛选”。</p>`;
    return;
  }}
  const items = show.map(n => {{
    const col = DOMAIN_COLORS[n.domain] || "#94a3b8";
    const kind = getNodeKind(n);
    const deg = (inMap.get(n.id)?.length || 0) + (outMap.get(n.id)?.length || 0);
    const citeStr = n.cited_by_count != null ? n.cited_by_count.toLocaleString() : "-";
    const drillBtn = kind !== "leaf" ? `<button class="mini-btn" onclick="event.stopPropagation();drillInto('${{n.id}}')">下钻子谱系</button>` : "";
    return `<div class="res-item" onclick="focusNode('${{n.id}}')">
      <div class="res-title">${{n.year || ''}} · ${{n.title.replace(/</g,'&lt;')}}</div>
      <div class="res-meta">
        <span><span class="dot" style="background:${{col}}"></span>${{n.domain}}</span>
        <span>被引 ${{citeStr}} · 度 ${{deg}}</span>
      </div>
      <div class="res-actions">
        <button class="mini-btn" onclick="event.stopPropagation();focusNode('${{n.id}}')">📍 定位详情</button>
        ${{drillBtn}}
      </div>
    </div>`;
  }}).join("");
  const tail = list.length > 80 ? `<div style="font-size:11px;color:#64748b;text-align:center;padding:6px">仅展示前 80 / ${{list.length}} 条，可进一步缩小筛选条件</div>` : "";
  document.getElementById("inspector").innerHTML = tabHtml + items + tail;
}}

function canonicalDomain(d) {{
  if (d === "Biology & Medicine") return "Biology & Med";
  if (d === "Engineering & Hardware") return "Hardware";
  return d || "Other";
}}
const DOMAIN_ICONS = {{
  "Computing & AI": "🤖",
  "Cybersecurity": "🛡️",
  "World Models": "🌐",
  "Biology & Med": "🧬",
  "Physics": "⚛️",
  "Math & GameTheory": "📐",
  "Systems & Standards": "⚙️",
  "Hardware": "🔌",
  "Chemistry & Materials": "🧪",
  "Humanities, Education & Policy": "📚"
}};
let nodeHeat = {{}};
try {{ nodeHeat = JSON.parse(localStorage.getItem("tic_node_heat_v1") || "{{}}"); }} catch {{ nodeHeat = {{}}; }}
function bumpNodeHeat(id, delta = 1) {{
  if (!id) return;
  nodeHeat[id] = (nodeHeat[id] || 0) + delta;
  try {{ localStorage.setItem("tic_node_heat_v1", JSON.stringify(nodeHeat)); }} catch {{}}
  renderDynamicQuickChips();
}}
function renderDynamicQuickChips() {{
  const box = document.getElementById("dynamicTopDomains");
  if (!box) return;
  // Every node starts with base heat = 1 (cold start == node count), plus user click/drill heat!
  const scoreByDom = new Map();
  const countByDom = new Map();
  ATLAS.nodes.forEach(n => {{
    const cd = canonicalDomain(n.domain);
    const h = 1 + (nodeHeat[n.id] || 0);
    scoreByDom.set(cd, (scoreByDom.get(cd) || 0) + h);
    countByDom.set(cd, (countByDom.get(cd) || 0) + 1);
  }});
  const top3 = Array.from(scoreByDom.entries())
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, 3);
  box.innerHTML = top3.map(([dom, sc]) => {{
    const icon = DOMAIN_ICONS[dom] || "📌";
    const cnt = countByDom.get(dom) || 0;
    const clicks = sc - cnt;
    const tip = clicks > 0 ? `节点数 ${{cnt}} + 交互热度 ${{clicks}}（总热度 ${{sc}}）` : `按节点基础热度排序（当前 ${{cnt}} 节点；点击/下钻自动提升热度）`;
    const safeDom = dom.replace(/'/g, "\\'");
    return `<button class="chip" title="${{tip}}" onclick="applyDomainPreset('${{safeDom}}')">${{icon}} ${{dom}} (${{cnt}})</button>`;
  }}).join("");
}}
window.applyDomainPreset = function(dom) {{
  viewStack = [{{ mode: "macro", title: "宏观全景" }}];
  document.getElementById("searchScope").value = "all";
  document.getElementById("tierFilter").value = "ALL";
  document.getElementById("sortBy").value = "cited_desc";
  document.getElementById("onlyDrillable").checked = false;
  document.getElementById("searchBox").value = "";
  df.value = Array.from(df.options).some(o => o.value === dom) ? dom : "ALL";
  inspectorMode = "results";
  resetView();
  onFilterChange();
}};

window.applyPreset = function(key) {{
  viewStack = [{{ mode: "macro", title: "宏观全景" }}];
  df.value = "ALL";
  document.getElementById("searchScope").value = "all";
  document.getElementById("tierFilter").value = "ALL";
  document.getElementById("sortBy").value = "cited_desc";
  document.getElementById("onlyDrillable").checked = false;
  document.getElementById("searchBox").value = "";
  if (key === "e1t") {{ document.getElementById("tierFilter").value = "E1T"; }}
  else if (key === "micro") {{ document.getElementById("tierFilter").value = "MICRO"; }}
  else if (key === "recent") {{ document.getElementById("searchScope").value = "year"; document.getElementById("searchBox").value = "2024-2026"; document.getElementById("sortBy").value = "cited_desc"; }}
  else if (key === "top5k") {{ document.getElementById("tierFilter").value = "HIGH_CITE"; document.getElementById("sortBy").value = "cited_desc"; }}
  inspectorMode = "results";
  resetView();
  onFilterChange();
}};

let viewStack = [{{ mode: "macro", title: "宏观全景" }}];
let tx = 40, ty = 20, scale = 0.62;
const svg = document.getElementById("svg");
const wrap = document.getElementById("canvasWrap");
let dragging = false, sx = 0, sy = 0;
wrap.addEventListener("mousedown", e => {{ dragging = true; sx = e.clientX - tx; sy = e.clientY - ty; }});
window.addEventListener("mouseup", () => dragging = false);
window.addEventListener("mousemove", e => {{ if (!dragging) return; tx = e.clientX - sx; ty = e.clientY - sy; applyTf(); }});
wrap.addEventListener("wheel", e => {{
  e.preventDefault();
  const f = e.deltaY < 0 ? 1.12 : 0.89;
  scale = Math.max(0.2, Math.min(2.8, scale * f));
  applyTf();
}}, {{ passive: false }});

function zoomCenter(by) {{
  const next = Math.max(0.2, Math.min(2.8, scale * by));
  const cx = wrap.clientWidth / 2, cy = wrap.clientHeight / 2;
  tx = cx - (cx - tx) * next / scale;
  ty = cy - (cy - ty) * next / scale;
  scale = next;
  applyTf();
}}
let dragTouch;
svg.addEventListener('pointerdown', e => {{
  if (e.pointerType !== 'touch' || !e.isPrimary) return;
  dragTouch = {{ id:e.pointerId, x:e.clientX, y:e.clientY, tx, ty }};
}});
svg.addEventListener('pointermove', e => {{
  if (e.pointerId !== dragTouch?.id) return;
  tx = dragTouch.tx + e.clientX - dragTouch.x;
  ty = dragTouch.ty + e.clientY - dragTouch.y;
  applyTf();
}});
for (const type of ['pointerup','pointercancel']) svg.addEventListener(type, e => {{
  if (e.pointerId === dragTouch?.id) dragTouch = null;
}});
function applyTf() {{ const g = document.getElementById("viewport"); if (g) g.setAttribute("transform", `translate(${{tx}},${{ty}}) scale(${{scale}})`); }}
function resetView() {{
  const cur = viewStack[viewStack.length - 1];
  const cw = (wrap && wrap.clientWidth) ? wrap.clientWidth : 1040;
  if (cur.mode === "macro") {{
    // Default focus on the 2026 frontier on the right edge (x=2560, label edge ~2820)
    scale = cw < 760 ? 0.54 : 0.72;
    tx = Math.round(cw - 2820 * scale - 20);
    ty = 16;
  }} else {{
    tx = 30; ty = 30; scale = 0.85;
  }}
  applyTf();
}}

function updateBreadcrumb() {{
  const bar = document.getElementById("crumbText");
  const back = document.getElementById("backBtn");
  const trail = viewStack.map((v, i) => i === viewStack.length - 1 ? `<b style="color:#38bdf8">${{v.title}}</b>` : v.title).join(" › ");
  const hint = viewStack.length === 1
    ? ` <span style="color:#94a3b8">｜ 💡 <b style="color:#e2e8f0">鼠标单击节点</b>看右侧详情 · <b style="color:#e2e8f0">双击 ◎ 双环圆</b>下钻子节点谱系（默认聚焦右侧 2026 前沿，左拖看历史）</span>`
    : ` <span style="color:#94a3b8">｜ 💡 单击子节点看详情 · 双击 ◎ 继续下钻 · 点右侧按钮返回上一层</span>`;
  bar.innerHTML = "当前位置：" + trail + hint;
  back.style.display = viewStack.length > 1 ? "inline-block" : "none";
}}

window.goBack = function() {{
  if (viewStack.length > 1) {{
    viewStack.pop();
    resetView();
    render();
  }}
}};

window.drillInto = function(id) {{
  const n = nodeById.get(id);
  if (!n) return;
  bumpNodeHeat(id, 3);
  const kind = getNodeKind(n);
  if (kind === "leaf") return;
  if (kind === "micro") {{
    viewStack.push({{ mode: "micro", nodeId: id, title: `微图谱：${{n.title.slice(0, 28)}}` }});
  }} else {{
    viewStack.push({{ mode: "ego", nodeId: id, title: `子谱系：${{n.title.slice(0, 28)}}` }});
  }}
  resetView();
  render();
  selectNode(id);
}};

function drawNodeShape(x, y, col, kind, isPillar) {{
  if (kind === "leaf") {{
    const d = 7;
    return `<polygon points="${{x}},${{y-d}} ${{x+d}},${{y}} ${{x}},${{y+d}} ${{x-d}},${{y}}" fill="#0f172a" stroke="#64748b" stroke-width="1.6" stroke-dasharray="2.5,1.5"/>`;
  }}
  if (kind === "micro") {{
    return `<circle cx="${{x}}" cy="${{y}}" r="17" fill="none" stroke="#fbbf24" stroke-width="2" stroke-dasharray="4,2"/>
            <circle cx="${{x}}" cy="${{y}}" r="12" fill="${{col}}" stroke="#fbbf24" stroke-width="2.2"/>
            <text x="${{x}}" y="${{y+4}}" text-anchor="middle" fill="#0a0f1c" font-size="11" font-weight="800">★</text>`;
  }}
  const r = isPillar ? 12 : 9;
  return `<circle cx="${{x}}" cy="${{y}}" r="${{r+4}}" fill="none" stroke="${{col}}" stroke-width="1.3" opacity="0.7"/>
          <circle cx="${{x}}" cy="${{y}}" r="${{r}}" fill="${{isPillar ? col : '#1e293b'}}" stroke="${{col}}" stroke-width="2.2"/>`;
}}

function renderMacro() {{
  lastFilteredNodes = getFilteredNodes();
  // Keep the complete search and adjacency indexes. Cap only overview DOM.
  const limit = 900;
  let visNodes = lastFilteredNodes;
  if (visNodes.length>limit) {{
    const pinned = n => n.id===selectedNodeId ? 3 : MICRO[n.id] ? 2 : n.evidence_tier==="curated_pillar" ? 1 : 0;
    visNodes = [...visNodes].sort((a,b) => pinned(b)-pinned(a) ||
      (b.cited_by_count||0)-(a.cited_by_count||0)).slice(0,limit);
  }}
  document.getElementById("overviewCount").textContent = visNodes.length<lastFilteredNodes.length ?
    "全景取 "+visNodes.length+" 个地标，检索覆盖 "+lastFilteredNodes.length+" 个节点" : "";
  const visSet = new Set(visNodes.map(n => n.id));
  const visEdges = ATLAS.edges.filter(e => visSet.has(e.source) && visSet.has(e.target));

  const DOMAIN_PRIORITY = ["World Models", "Computing & AI", "Cybersecurity", "Biology & Med", "Physics", "Math & GameTheory", "Systems & Standards", "Hardware", "Chemistry & Materials"];
  const domList = Array.from(new Set(visNodes.map(n => n.domain))).sort((a, b) => {{
    const ia = DOMAIN_PRIORITY.indexOf(a), ib = DOMAIN_PRIORITY.indexOf(b);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
  }});
  const years = visNodes.map(n => n.year || 1980);
  const maxY = Math.max(2026, ...years);
  const laneCount = new Map();
  const pos = new Map();
  visNodes.forEach(n => {{
    const dIdx = Math.max(0, domList.indexOf(n.domain));
    const yNorm = (Math.max(1900, n.year || 1980) - 1900) / Math.max(1, (maxY - 1900));
    const x = (n.year && n.year < 1900) ? 70 : (160 + yNorm * 2400);
    const key = dIdx + "_" + Math.round(x / 180);
    const slot = laneCount.get(key) || 0;
    laneCount.set(key, slot + 1);
    const y = 90 + dIdx * 280 + (slot % 5) * 48;
    pos.set(n.id, {{ x, y }});
  }});
  lastMacroPos = pos;

  let out = `<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/></marker></defs><g id="viewport" transform="translate(${{tx}},${{ty}}) scale(${{scale}})">`;
  [1900,1940,1960,1980,1995,2005,2012,2018,2024,2026].forEach(yr => {{
    const gx = 160 + ((yr - 1900) / Math.max(1, (maxY - 1900))) * 2400;
    const isFrontier = yr === 2026;
    out += `<line x1="${{gx}}" y1="25" x2="${{gx}}" y2="${{Math.max(1400, domList.length*300)}}" stroke="${{isFrontier ? '#38bdf8' : '#1e293b'}}" stroke-width="${{isFrontier ? 1.8 : 1}}" stroke-dasharray="4,4" opacity="${{isFrontier ? 0.75 : 1}}"/><text x="${{gx+4}}" y="40" fill="${{isFrontier ? '#38bdf8' : '#475569'}}" font-size="13" font-weight="${{isFrontier ? 700 : 400}}">${{isFrontier ? '2026 前沿' : yr}}</text>`;
  }});
  visEdges.forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const isAuto = e.evidence_tier === "E0_auto_citation_crawl";
    const pct = e.contrib_share_pct ?? 15;
    const sw = Math.max(1.0, Math.min(4.2, 0.8 + pct / 18));
    const mx = (a.x + b.x) / 2;
    out += `<path d="M ${{a.x}} ${{a.y}} C ${{mx}} ${{a.y}}, ${{mx}} ${{b.y}}, ${{b.x}} ${{b.y}}" fill="none" stroke="${{isAuto ? '#475569' : '#38bdf8'}}" stroke-width="${{sw.toFixed(2)}}" stroke-dasharray="${{isAuto ? '5,4' : ''}}" opacity="${{isAuto ? 0.6 : 0.85}}" marker-end="url(#arr)"/>`;
  }});
  visNodes.forEach(n => {{
    const p = pos.get(n.id);
    const col = DOMAIN_COLORS[n.domain] || "#94a3b8";
    const kind = getNodeKind(n);
    const isPillar = n.evidence_tier === "curated_pillar";
    const label = (n.title.length > 32 ? n.title.slice(0, 31) + "…" : n.title);
    const cursor = kind === "leaf" ? "default" : "pointer";
    const dbl = kind === "leaf" ? "" : `ondblclick="drillInto('${{n.id}}')"`;
    const titleTip = kind === "leaf" ? "叶子终点（无法下钻）" : (kind === "micro" ? "双击进入微图谱" : "双击查看前序贡献率与子谱系");
    const hlRing = (n.id === selectedNodeId) ? `<circle cx="${{p.x}}" cy="${{p.y}}" r="22" fill="none" stroke="#38bdf8" stroke-width="2.6" stroke-dasharray="4,3"/>` : "";
    out += `<g style="cursor:${{cursor}}" onclick="selectNode('${{n.id}}')" ${{dbl}}>
      <title>${{titleTip}}：${{n.title.replace(/"/g,'&quot;')}}</title>
      ${{hlRing}}
      ${{drawNodeShape(p.x, p.y, col, kind, isPillar)}}
      <text x="${{p.x + (kind==='leaf' ? 11 : 18)}}" y="${{p.y + 4}}" fill="${{kind==='leaf' ? '#94a3b8' : '#f8fafc'}}" font-size="${{kind==='leaf' ? 10 : 11.5}}" font-weight="${{kind==='leaf' ? '400' : '600'}}">${{n.year || ''}} · ${{label.replace(/</g,'&lt;')}}</text>
    </g>`;
  }});
  out += `</g>`;
  svg.innerHTML = out;
}}

function renderMicro(parentId) {{
  const mg = MICRO[parentId];
  if (!mg) return;
  const pos = new Map();
  mg.nodes.forEach((n, idx) => {{
    const x = 130 + (n.col != null ? n.col : (idx % 5)) * 280;
    const y = 100 + (n.slot != null ? n.slot : Math.floor(idx / 5)) * 120;
    pos.set(n.id, {{ x, y }});
  }});
  let out = `<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24"/></marker></defs><g id="viewport" transform="translate(${{tx}},${{ty}}) scale(${{scale}})">`;
  mg.edges.forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const mx = (a.x + b.x) / 2;
    const parallel = mg.edges.filter(t => t.source===e.source && t.target===e.target);
    const offset = (parallel.indexOf(e) - (parallel.length-1)/2)*36;
    const my = (a.y + b.y) / 2 + offset;
    const sw = e.contrib_share_pct ? Math.max(1.4, Math.min(4.8, 1.0 + e.contrib_share_pct / 16)) : 1.8;
    out += `<path d="M ${{a.x+100}} ${{a.y}} C ${{mx}} ${{a.y+offset*4/3}}, ${{mx}} ${{b.y+offset*4/3}}, ${{b.x-100}} ${{b.y}}" fill="none" stroke="#fbbf24" stroke-width="${{sw.toFixed(2)}}" opacity="0.82" marker-end="url(#arr)"/>`;
    if (e.contrib_share_pct != null) {{
      out += `<rect x="${{mx-24}}" y="${{my-10}}" width="48" height="18" rx="9" fill="#0f172a" stroke="#fbbf24" stroke-width="1"/>
              <text x="${{mx}}" y="${{my+3}}" text-anchor="middle" fill="#fbbf24" font-size="10" font-weight="700">${{e.contrib_share_pct}}%</text>`;
    }}
  }});
  mg.nodes.forEach(n => {{
    const p = pos.get(n.id);
    const shortT = (n.title || n.id).slice(0, 26);
    out += `<g style="cursor:pointer" onclick="selectMicroNode('${{parentId}}','${{n.id}}')">
      <rect x="${{p.x-100}}" y="${{p.y-28}}" width="200" height="56" rx="8" fill="#1e293b" stroke="#fbbf24" stroke-width="1.6"/>
      <text x="${{p.x-90}}" y="${{p.y-8}}" fill="#fbbf24" font-size="11" font-weight="700">${{n.id}} · ${{n.date || ''}}</text>
      <text x="${{p.x-90}}" y="${{p.y+12}}" fill="#f8fafc" font-size="11">${{shortT.replace(/</g,'&lt;')}}</text>
    </g>`;
  }});
  out += `</g>`;
  svg.innerHTML = out;
}}

function renderEgo(centerId) {{
  const center = nodeById.get(centerId);
  if (!center) return;
  const incE = [...(inMap.get(centerId) || [])].sort((a, b) => (b.contrib_share_pct || 0) - (a.contrib_share_pct || 0));
  const outE = [...(outMap.get(centerId) || [])].sort((a, b) => (b.contrib_share_pct || 0) - (a.contrib_share_pct || 0));
  const upNodes = incE.map(e => nodeById.get(e.source)).filter(Boolean);
  const dnNodes = outE.map(e => nodeById.get(e.target)).filter(Boolean);

  const pos = new Map();
  const maxRows = Math.max(1, upNodes.length, dnNodes.length);
  const cy = 90 + ((maxRows - 1) * 78) / 2;
  const leftX = 390, centerX = 760, rightX = 1130;
  pos.set(centerId, {{ x: centerX, y: cy }});
  upNodes.forEach((n, i) => pos.set(n.id, {{ x: leftX, y: 90 + i * 78 }}));
  dnNodes.forEach((n, i) => pos.set(n.id, {{ x: rightX, y: 90 + i * 78 }}));

  let out = `<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/></marker></defs><g id="viewport" transform="translate(${{tx}},${{ty}}) scale(${{scale}})">`;
  out += `<text x="${{leftX-16}}" y="42" text-anchor="end" fill="#38bdf8" font-size="13" font-weight="700">← 上游前序工作 (${{upNodes.length}} · 按贡献率降序)</text>`;
  out += `<text x="${{centerX}}" y="42" text-anchor="middle" fill="#fbbf24" font-size="13" font-weight="700">当前焦点节点</text>`;
  out += `<text x="${{rightX+16}}" y="42" text-anchor="start" fill="#34d399" font-size="13" font-weight="700">下游延伸影响 (${{dnNodes.length}}) →</text>`;

  // Incoming edges with stroke width proportional to contribution share + crisp % pill label!
  incE.forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const pct = e.contrib_share_pct ?? 0;
    const isE1t = e.evidence_tier === "E1-t_fulltext_audited";
    const isR1 = e.evidence_tier === "R1_unlocated_in_preprint";
    const col = isE1t ? "#10b981" : (isR1 ? "#64748b" : "#38bdf8");
    const sw = isR1 ? 1.1 : Math.max(1.4, Math.min(5.8, 1.0 + pct / 9.5));
    const dash = isR1 ? 'stroke-dasharray="4,4"' : "";
    const mx = (a.x + b.x) / 2;
    const lx = a.x + (b.x - a.x) * 0.38;
    const ly = a.y + (b.y - a.y) * 0.30;
    out += `<path d="M ${{a.x+14}} ${{a.y}} C ${{mx}} ${{a.y}}, ${{mx}} ${{b.y}}, ${{b.x-18}} ${{b.y}}" fill="none" stroke="${{col}}" stroke-width="${{sw.toFixed(2)}}" ${{dash}} opacity="${{isR1 ? 0.55 : 0.9}}" marker-end="url(#arr)"/>`;
    const pillTxt = isR1 ? "R1 · 0%" : (isE1t ? `✓ ${{pct.toFixed(1)}}%` : `${{pct.toFixed(1)}}%`);
    out += `<rect x="${{lx-32}}" y="${{ly-10}}" width="64" height="19" rx="9" fill="#0f172a" stroke="${{col}}" stroke-width="1.2"/>
            <text x="${{lx}}" y="${{ly+3}}" text-anchor="middle" fill="${{col}}" font-size="10.5" font-weight="700">${{pillTxt}}</text>`;
  }});

  // Outgoing edges with this node's share in the descendant
  outE.forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const pct = e.contrib_share_pct ?? 0;
    const mx = (a.x + b.x) / 2;
    const lx = a.x + (b.x - a.x) * 0.64;
    const ly = a.y + (b.y - a.y) * 0.72;
    out += `<path d="M ${{a.x+18}} ${{a.y}} C ${{mx}} ${{a.y}}, ${{mx}} ${{b.y}}, ${{b.x-14}} ${{b.y}}" fill="none" stroke="#34d399" stroke-width="1.8" opacity="0.78" marker-end="url(#arr)"/>`;
    if (pct > 0) {{
      out += `<rect x="${{lx-24}}" y="${{ly-9}}" width="48" height="17" rx="8" fill="#0f172a" stroke="#34d399" stroke-width="0.9"/>
              <text x="${{lx}}" y="${{ly+3}}" text-anchor="middle" fill="#34d399" font-size="9.5" font-weight="600">${{pct.toFixed(0)}}%</text>`;
    }}
  }});

  // Draw Left nodes (labels right-aligned to the LEFT of the node -> ZERO curve overlap!)
  upNodes.forEach(n => {{
    const p = pos.get(n.id);
    const col = DOMAIN_COLORS[n.domain] || "#94a3b8";
    const kind = getNodeKind(n);
    const cursor = kind === "leaf" ? "default" : "pointer";
    const dbl = kind === "leaf" ? "" : `ondblclick="drillInto('${{n.id}}')"`;
    const lbl = (n.title.length > 34 ? n.title.slice(0, 33) + "…" : n.title);
    out += `<g style="cursor:${{cursor}}" onclick="selectNode('${{n.id}}')" ${{dbl}}>
      ${{drawNodeShape(p.x, p.y, col, kind, false)}}
      <text x="${{p.x - 18}}" y="${{p.y + 4}}" text-anchor="end" fill="#e2e8f0" font-size="11.5" font-weight="500">${{n.year || ''}} · ${{lbl.replace(/</g,'&lt;')}}</text>
    </g>`;
  }});

  // Draw Center node (label centered ABOVE node -> ZERO curve overlap!)
  const cp = pos.get(centerId);
  const ccol = DOMAIN_COLORS[center.domain] || "#f97316";
  const clbl = (center.title.length > 36 ? center.title.slice(0, 35) + "…" : center.title);
  out += `<g style="cursor:pointer" onclick="selectNode('${{centerId}}')">
    ${{drawNodeShape(cp.x, cp.y, ccol, getNodeKind(center), true)}}
    <rect x="${{cp.x-150}}" y="${{cp.y-46}}" width="300" height="24" rx="6" fill="rgba(15,23,42,0.92)" stroke="${{ccol}}" stroke-width="1"/>
    <text x="${{cp.x}}" y="${{cp.y-30}}" text-anchor="middle" fill="#f8fafc" font-size="11.5" font-weight="700">${{center.year || ''}} · ${{clbl.replace(/</g,'&lt;')}}</text>
  </g>`;

  // Draw Right nodes (labels left-aligned to the RIGHT of node -> ZERO curve overlap!)
  dnNodes.forEach(n => {{
    const p = pos.get(n.id);
    const col = DOMAIN_COLORS[n.domain] || "#94a3b8";
    const kind = getNodeKind(n);
    const cursor = kind === "leaf" ? "default" : "pointer";
    const dbl = kind === "leaf" ? "" : `ondblclick="drillInto('${{n.id}}')"`;
    const lbl = (n.title.length > 34 ? n.title.slice(0, 33) + "…" : n.title);
    out += `<g style="cursor:${{cursor}}" onclick="selectNode('${{n.id}}')" ${{dbl}}>
      ${{drawNodeShape(p.x, p.y, col, kind, false)}}
      <text x="${{p.x + 18}}" y="${{p.y + 4}}" text-anchor="start" fill="#e2e8f0" font-size="11.5" font-weight="500">${{n.year || ''}} · ${{lbl.replace(/</g,'&lt;')}}</text>
    </g>`;
  }});

  out += `</g>`;
  svg.innerHTML = out;
}}

function render() {{
  updateBreadcrumb();
  const cur = viewStack[viewStack.length - 1];
  if (cur.mode !== "macro") document.getElementById("overviewCount").textContent="";
  if (cur.mode === "macro") renderMacro();
  else if (cur.mode === "micro") renderMicro(cur.nodeId);
  else if (cur.mode === "ego") renderEgo(cur.nodeId);
}}

window.selectMicroNode = function(parentId, mid) {{
  const mg = MICRO[parentId];
  const n = mg?.nodes.find(x => x.id === mid);
  if (!n) return;
  const inc = (mg.edges || []).filter(e => e.target === mid);
  if (n.local_pct) inc.push({{source:"本地起点",relation:"无外部来源",contrib_share_pct:n.local_pct}});
  const inputHtml = Object.entries(n.inputs || {{}}).map(([id,rows]) =>
    '<div class="kv"><b>'+id+'</b> · 汇总权重 '+n.child_weights[id]+'<br>'+
    (rows.map(e => (e.kind==='internal'?'内部 ':'外部 ')+e.from+' '+e.share_pct+'%').join(' + ')||'起点，无入边')+'</div>').join('');
  const refs = mg.excluded.filter(e=>e.target===mid).map(e=>e.source+(e.reason==='date'?' 日期倒置':' 原先验为零'));
  const barHtml = inc.length ? `<div class="contrib-box"><div style="font-size:12px;color:#fbbf24;font-weight:700;margin-bottom:6px">上游贡献率 · 自底向上估算</div>` +
    inc.map(e => `<div class="contrib-row"><div class="contrib-head"><span>${{e.source}} (${{e.relation}})</span><span style="color:#fbbf24;font-weight:700">${{e.contrib_share_pct != null ? e.contrib_share_pct + '%' : '待标定'}}</span></div></div>`).join("") + `</div>` : "";
  document.getElementById("inspector").innerHTML = `
    <h2>${{n.title}}</h2>
    <div><span class="badge b-micro">微图谱节点 · ${{n.id}}</span><span class="badge b-domain">${{n.date || ''}}</span></div>
    ${{barHtml}}
    ${{inputHtml}}
    <div class="kv">档案先验按落点分配，外部合计与每条内部边等权。缺少子权重时等分。日期范围重叠时先后待核。</div>
    ${{refs.length ? '<div class="kv">仅留档，无归因 · '+refs.join('，')+'</div>' : ''}}
    <div class="kv"><b>层级:</b> ${{n.tier || 'N/A'}}</div>
    <div class="kv"><b>摘要:</b> ${{n.sub || ''}}</div>
    <div class="kv"><b>详情:</b> ${{n.detail || '暂无补充'}}</div>
  `;
}};

window.selectNode = function(id) {{
  const n = nodeById.get(id);
  if (!n) return;
  const kind = getNodeKind(n);
  const inc = [...(inMap.get(id) || [])].sort((a, b) => (b.contrib_share_pct || 0) - (a.contrib_share_pct || 0));
  const outE = outMap.get(id) || [];
  const doiLink = n.doi ? `<a href="https://doi.org/${{n.doi.split("/").map(encodeURIComponent).join("/")}}" target="_blank" style="color:#38bdf8">${{n.doi.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")}}</a>` : "历史经典 / 无 DOI";
  const kindBadge = kind === "micro"
    ? `<span class="badge b-micro">★ 含深层微图谱（可下钻）</span>`
    : (kind === "hub" ? `<span class="badge b-hub">◎ 可下钻枢纽（度数 ${{inc.length+outE.length}}）</span>` : `<span class="badge b-leaf">◆ 叶子终点（无法下钻）</span>`);
  const drillBtn = kind === "leaf"
    ? `<div class="drill-disabled">◆ 当前为叶子终点（无下级可下钻，无需双击）</div>`
    : `<button class="drill-cta" onclick="drillInto('${{n.id}}')">🔍 下钻展开该节点${{kind==='micro' ? '微图谱' : '前序贡献率子谱系'}}</button>`;

  let contribHtml = "";
  if (inc.length > 0) {{
    const hasE1t = inc.some(e => e.evidence_tier === "E1-t_fulltext_audited");
    const hdrBadge = hasE1t
      ? `<span class="badge" style="margin:0;background:#065f46;color:#6ee7b7;border:1px solid #10b981">✓ E1-t 全文引文核验</span>`
      : `<span class="badge b-e0" style="margin:0">E0 自动先验 · 待 Byline 核验</span>`;
    const subNote = hasE1t
      ? `基于 ar5iv 原文全文章节权重（核心方法/攻击=3×、背景=2×、引言/相关工作=1×）与实质依赖动词实测算得；未在预印本出现的文献诚实标为 R1。`
      : `综合语义重合 + 对数被引 + 时序衰减归一化；经志愿者 Byline 精读正文后可升级为 E1-t 实证份额。`;
    contribHtml = `<div class="contrib-box">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
        <span style="font-size:12px;font-weight:700;color:#f8fafc">前序贡献率 · 归一化展示 (${{inc.length}})</span>
        ${{hdrBadge}}
      </div>
      <div style="font-size:11px;color:#94a3b8;margin-bottom:8px">${{subNote}}</div>` +
      inc.map(e => {{
        const sn = nodeById.get(e.source);
        const pct = e.contrib_share_pct ?? 0;
        const isE1t = e.evidence_tier === "E1-t_fulltext_audited";
        const isR1 = e.evidence_tier === "R1_unlocated_in_preprint";
        const label = sn ? `${{sn.year || ''}} · ${{sn.title.slice(0, 26)}}` : e.source;
        const barCol = isE1t ? "linear-gradient(90deg, #059669, #10b981)" : (isR1 ? "#475569" : "linear-gradient(90deg, #0284c7, #38bdf8)");
        const metaLine = isE1t
          ? `<div style="font-size:10.5px;color:#6ee7b7;margin-top:2px">正文引用 ×${{e.mention_count}} · ${{e.role_class}}</div>` +
            (e.evidence_quote ? `<div style="font-size:10px;color:#94a3b8;margin-top:2px;line-height:1.35">${{e.evidence_quote.slice(0, 130).replace(/</g,'&lt;')}}…</div>` : "")
          : (isR1 ? `<div style="font-size:10.5px;color:#94a3b8;margin-top:2px">R1 弃权：未在 arXiv 预印本参考文献中检出</div>` : "");
        return `<div class="contrib-row">
          <div class="contrib-head">
            <span class="contrib-name" onclick="selectNode('${{e.source}}')" title="${{sn ? sn.title.replace(/"/g,'&quot;') : e.source}}">${{label.replace(/</g,'&lt;')}}</span>
            <span class="contrib-pct" style="color:${{isE1t ? '#10b981' : (isR1 ? '#64748b' : '#38bdf8')}}">${{isR1 ? 'R1' : pct.toFixed(1) + '%'}}</span>
          </div>
          <div class="bar-bg"><div class="bar-fill" style="width:${{Math.min(100, pct)}}%;background:${{barCol}}"></div></div>
          ${{metaLine}}
        </div>`;
      }}).join("") + `</div>`;
  }}

  selectedNodeId = id;
  bumpNodeHeat(id, 1);
  inspectorMode = "detail";
  const tabHtml = `<div class="tab-bar">
    <button class="tab-btn" onclick="switchTab('results')">📋 检索命中 (${{lastFilteredNodes.length}})</button>
    <button class="tab-btn active" onclick="switchTab('detail')">🔍 节点详情</button>
  </div>`;
  const domLabel = n.domain === "World Models" ? "Computing & AI › World Models" : n.domain;
  document.getElementById("inspector").innerHTML = `
    ${{tabHtml}}
    <h2>${{n.title}}</h2>
    <div>${{kindBadge}}<span class="badge b-domain">${{domLabel}}</span></div>
    ${{drillBtn}}
    ${{contribHtml}}
    <div class="kv"><b>ID:</b> ${{n.id}} · <b>发表年份:</b> ${{n.year || 'N/A'}}${{n.first_public_year && n.first_public_year !== n.year ? ` <span style="color:#38bdf8">(Online/首公开 ${{n.first_public_year}})</span>` : ''}}</div>
    ${{n.venue_issue ? `<div class="kv"><b>正式刊期:</b> ${{n.venue_issue}}</div>` : ''}}
    <div class="kv"><b>作者:</b> ${{n.authors}}</div>
    <div class="kv"><b>DOI:</b> ${{doiLink}}</div>
    <div class="kv"><b>OpenAlex 被引:</b> ${{n.cited_by_count != null ? n.cited_by_count.toLocaleString() : '待同步'}}</div>
    <div class="kv"><b>证据层级:</b> <code>${{n.evidence_tier}}</code> (Round ${{n.crawler_round ?? 0}})</div>
    <div class="kv"><b>→ 下游延伸影响 (${{outE.length}}):</b><br/>${{outE.map(e => {{ const dn = nodeById.get(e.target); return '→ ' + (dn ? (dn.year + ' ' + dn.title.slice(0, 28)) : e.target); }}).join('<br/>') || '无'}}</div>
  `;
}};

window.openModal = function(id) {{ document.getElementById(id)?.classList.add("open"); }};
window.closeModal = function(id) {{ document.getElementById(id)?.classList.remove("open"); }};
window.setAboutLang = function(lang) {{
  document.getElementById("aboutZh").style.display = lang === "zh" ? "block" : "none";
  document.getElementById("aboutEn").style.display = lang === "en" ? "block" : "none";
  document.getElementById("btnAboutZh").classList.toggle("active", lang === "zh");
  document.getElementById("btnAboutEn").classList.toggle("active", lang === "en");
}};
window.addEventListener("keydown", e => {{ if (e.key === "Escape") {{ closeModal("aboutModal"); closeModal("toolsModal"); }} }});

function onFilterChange() {{
  if (viewStack[viewStack.length - 1].mode !== "macro") {{
    viewStack = [{{ mode: "macro", title: "宏观全景" }}];
    resetView();
  }}
  render();
  renderResultsPanel();
}}

df.addEventListener("change", onFilterChange);
document.getElementById("searchScope").addEventListener("change", onFilterChange);
document.getElementById("tierFilter").addEventListener("change", onFilterChange);
document.getElementById("sortBy").addEventListener("change", onFilterChange);
document.getElementById("onlyDrillable").addEventListener("change", onFilterChange);
document.getElementById("searchBox").addEventListener("input", onFilterChange);
renderDynamicQuickChips();
resetView();
render();
renderResultsPanel();
window.addEventListener("resize", () => {{ if (viewStack.length === 1) resetView(); }});
Object.assign(window, {{resetView,zoomCenter}});
}}
loadAtlas().catch(() => {{
  document.getElementById('inspector').textContent = '图谱加载失败。请检查 atlas_data.json 与网页是否同版，或使用单文件离线版。';
}});
</script>
<script id="worker-backup" type="application/octet-stream">{base64.b64encode((Path(__file__).resolve().parents[1]/'docs/worker-release.json').read_bytes()).decode()}</script>
<script id="worker-sync">{(Path(__file__).resolve().parent / 'worker-panel.js').read_text(encoding='utf-8')}</script>
</body>
</html>"""

    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Rendered interactive Explorer v0.7 (TIC Logo + Bilingual) -> {OUT_HTML} ({os.path.getsize(OUT_HTML):,} B, micro_graphs={len(micro)})")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", action="store_true", help="Write the online explorer and its adjacent atlas_data.json")
    render(split=parser.parse_args().split)
