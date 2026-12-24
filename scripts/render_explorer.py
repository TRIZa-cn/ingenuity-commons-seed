"""
Ingenuity Commons — Interactive Macro-to-Micro Explorer Renderer
================================================================
Renders docs/index.html with:
1. Real double-click drill-down + breadcrumb navigation:
   - Micro-graph pillars (Relativity 21n, Transformer 18n, TLS 1.3 10n) -> Gold double-ring circle
   - Drillable lineage hubs (degree >= 2) -> Bright double-ring circle (drills into local upstream/downstream ego graph)
   - Non-drillable leaf nodes (degree <= 1 and no micro-graph) -> Distinct small dashed Diamond shape (no drill-down cursor)
2. Domain filters (including Computing & AI and Cybersecurity), search, zoom/pan, and bidirectional edge display.
"""

import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_JSON = os.path.join(REPO_ROOT, "atlas", "human_thought_atlas.json")
MICRO_DIR = os.path.join(REPO_ROOT, "atlas", "micro_graphs")
OUT_HTML = os.path.join(REPO_ROOT, "docs", "index.html")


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
        m_nodes = []
        for n in raw.get("nodes", []):
            m_nodes.append({
                "id": n["id"],
                "title": n.get("title", n["id"]),
                "sub": n.get("sub", ""),
                "date": n.get("date", ""),
                "tier": n.get("tier", ""),
                "detail": n.get("detail", ""),
                "col": n.get("col", 0),
                "slot": n.get("slot", 0),
            })
        m_edges = []
        for e in raw.get("edges", []):
            m_edges.append({
                "source": e.get("from"),
                "target": e.get("to"),
                "relation": e.get("type", "lineage"),
            })
        res[nid] = {"label": label, "nodes": m_nodes, "edges": m_edges}
    return res


def render():
    atlas = json.load(open(ATLAS_JSON, "r", encoding="utf-8"))
    micro = load_micro_graphs()
    atlas_js = json.dumps(atlas, ensure_ascii=False)
    micro_js = json.dumps(micro, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>Ingenuity Commons — 人类思想谱系交互全图 (可下钻版)</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #0a0f1c; color: #e2e8f0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif; overflow: hidden; height: 100vh; display: flex; flex-direction: column; }}
  header {{ padding: 10px 18px; background: #111827; border-bottom: 1px solid #1e293b; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
  header h1 {{ font-size: 16px; color: #38bdf8; letter-spacing: 0.3px; }}
  .stats {{ font-size: 12px; color: #94a3b8; margin-top: 2px; }}
  .controls {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  .controls select, .controls button, .controls input {{ background: #1e293b; color: #e2e8f0; border: 1px solid #334155; border-radius: 6px; padding: 5px 10px; font-size: 12px; cursor: pointer; }}
  .controls button:hover {{ background: #334155; }}
  .controls label {{ font-size: 12px; color: #cbd5e1; display: flex; align-items: center; gap: 4px; cursor: pointer; }}
  #breadcrumbBar {{ padding: 6px 18px; background: #0f172a; border-bottom: 1px solid #1e293b; font-size: 12px; color: #94a3b8; display: flex; align-items: center; justify-content: space-between; }}
  .crumb-btn {{ background: #0284c7; color: #fff; border: none; border-radius: 5px; padding: 3px 10px; font-size: 12px; cursor: pointer; }}
  .crumb-btn:hover {{ background: #0369a1; }}
  main {{ flex: 1; display: flex; position: relative; overflow: hidden; }}
  #canvasWrap {{ flex: 1; position: relative; overflow: hidden; cursor: grab; }}
  #canvasWrap:active {{ cursor: grabbing; }}
  svg {{ width: 100%; height: 100%; }}
  aside {{ width: 350px; background: #111827; border-left: 1px solid #1e293b; padding: 16px; overflow-y: auto; font-size: 13px; line-height: 1.55; }}
  aside h2 {{ font-size: 15px; color: #f8fafc; margin-bottom: 8px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; margin-right: 5px; margin-bottom: 6px; }}
  .b-micro {{ background: #d97706; color: #fff; }}
  .b-hub {{ background: #0284c7; color: #fff; }}
  .b-leaf {{ background: #334155; color: #94a3b8; border: 1px dashed #64748b; }}
  .b-domain {{ background: #312e81; color: #c7d2fe; }}
  .kv {{ margin: 6px 0; color: #cbd5e1; }}
  .kv b {{ color: #94a3b8; font-weight: 600; }}
  .drill-cta {{ width: 100%; margin: 10px 0; padding: 8px 12px; border-radius: 6px; border: none; font-size: 13px; font-weight: 600; cursor: pointer; background: #0284c7; color: #fff; }}
  .drill-cta:hover {{ background: #0369a1; }}
  .drill-disabled {{ width: 100%; margin: 10px 0; padding: 8px 12px; border-radius: 6px; border: 1px dashed #475569; font-size: 12px; background: #0f172a; color: #64748b; text-align: center; }}
  .legend {{ position: absolute; left: 14px; bottom: 14px; background: rgba(15,23,42,0.94); border: 1px solid #334155; border-radius: 8px; padding: 9px 13px; font-size: 11px; color: #cbd5e1; pointer-events: none; line-height: 1.7; }}
  .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }}
  .shape-icon {{ display: inline-block; font-weight: 700; margin-right: 3px; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Ingenuity Commons · 人类思想谱系交互全图（Macro-to-Micro Drilldown）</h1>
    <div class="stats" id="statsBar"></div>
  </div>
  <div class="controls">
    <select id="domainFilter"><option value="ALL">全部学科领域</option></select>
    <label><input type="checkbox" id="onlyDrillable" /> 仅看可下钻节点</label>
    <input id="searchBox" type="text" placeholder="搜索论文/作者/年份..." style="width:165px;cursor:text;" />
    <button onclick="resetView()">复位全景</button>
  </div>
</header>
<div id="breadcrumbBar">
  <span id="crumbText">当前视图：<b>宏观全景</b>（双击 <b>◎ 双环圆</b> 下钻；<b>◆ 虚线菱形</b> 为叶子终点，不可下钻）</span>
  <button id="backBtn" class="crumb-btn" style="display:none" onclick="goBack()">← 返回上一层</button>
</div>
<main>
  <div id="canvasWrap"><svg id="svg"></svg>
    <div class="legend">
      <div>
        <span class="shape-icon" style="color:#fbbf24">◎</span><b>金色双环圆</b> = 含已挂接微图谱（双击进入深层微观谱系） &nbsp;
        <span class="shape-icon" style="color:#38bdf8">◎</span><b>双环实心圆</b> = 可下钻枢纽（双击看上下游子图） &nbsp;
        <span class="shape-icon" style="color:#64748b">◆</span><b>虚线小菱形</b> = <b>叶子节点（无法下钻，无需双击）</b>
      </div>
      <div>
        <span class="dot" style="background:#a78bfa"></span>Computing &amp; AI &nbsp;
        <span class="dot" style="background:#f97316"></span>Cybersecurity &nbsp;
        <span class="dot" style="background:#38bdf8"></span>Physics &nbsp;
        <span class="dot" style="background:#34d399"></span>Biology &amp; Med &nbsp;
        <span class="dot" style="background:#fbbf24"></span>Math &amp; GameTheory &nbsp;
        <span class="dot" style="background:#fb7185"></span>Systems &amp; Standards &nbsp;
        <span class="dot" style="background:#94a3b8"></span>Hardware
      </div>
    </div>
  </div>
  <aside id="inspector">
    <h2>节点详情 &amp; 下钻控制</h2>
    <p style="color:#94a3b8">单击任意节点查看被引数、DOI、上游前驱与下游延伸；<b>双击双环圆节点（◎）</b>即可下钻展开子谱系；<b>虚线小菱形（◆）</b>表示当前无法下钻的叶子终点。</p>
  </aside>
</main>
<script>
const ATLAS = {atlas_js};
const MICRO = {micro_js};
const DOMAIN_COLORS = {{
  "Computing & AI": "#a78bfa",
  "Cybersecurity": "#f97316",
  "Physics": "#38bdf8",
  "Biology & Medicine": "#34d399",
  "Math & GameTheory": "#fbbf24",
  "Systems & Standards": "#fb7185",
  "Engineering & Hardware": "#94a3b8"
}};

// Precompute degree & drillability for every macro node
const inMap = new Map(), outMap = new Map();
ATLAS.nodes.forEach(n => {{ inMap.set(n.id, []); outMap.set(n.id, []); }});
ATLAS.edges.forEach(e => {{
  if (outMap.has(e.source)) outMap.get(e.source).push(e);
  if (inMap.has(e.target)) inMap.get(e.target).push(e);
}});

function getNodeKind(n) {{
  if (MICRO[n.id]) return "micro"; // Gold double-ring: has dedicated micro-graph
  const deg = (inMap.get(n.id)?.length || 0) + (outMap.get(n.id)?.length || 0);
  if (deg >= 2) return "hub";      // Bright double-ring: drillable local subgraph
  return "leaf";                   // Dashed diamond: non-drillable leaf
}}

const drillableCount = ATLAS.nodes.filter(n => getNodeKind(n) !== "leaf").length;
const leafCount = ATLAS.nodes.length - drillableCount;
document.getElementById("statsBar").textContent =
  `总节点: ${{ATLAS.nodes.length}}（可下钻 ◎ ${{drillableCount}} · 叶子终点 ◆ ${{leafCount}}）| 有向边: ${{ATLAS.edges.length}} | 已完成轮次: Round ${{ATLAS.stats.completedRounds || 3}} | 数据许可: ${{ATLAS.dataLicense}}`;

const allDomains = Array.from(new Set(ATLAS.nodes.map(n => n.domain))).sort();
const df = document.getElementById("domainFilter");
allDomains.forEach(d => {{ const o = document.createElement("option"); o.value = d; o.textContent = d; df.appendChild(o); }});

// View stack: each item is {{ mode: "macro" | "micro" | "ego", nodeId?: string, title: string }}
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

function applyTf() {{ const g = document.getElementById("viewport"); if (g) g.setAttribute("transform", `translate(${{tx}},${{ty}}) scale(${{scale}})`); }}
function resetView() {{
  const cur = viewStack[viewStack.length - 1];
  if (cur.mode === "macro") {{ tx = 40; ty = 20; scale = 0.62; }}
  else {{ tx = 50; ty = 40; scale = 0.92; }}
  applyTf();
}}

function updateBreadcrumb() {{
  const bar = document.getElementById("crumbText");
  const back = document.getElementById("backBtn");
  bar.innerHTML = "当前位置：" + viewStack.map((v, i) => i === viewStack.length - 1 ? `<b style="color:#38bdf8">${{v.title}}</b>` : v.title).join(" › ");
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
  const n = ATLAS.nodes.find(x => x.id === id);
  if (!n) return;
  const kind = getNodeKind(n);
  if (kind === "leaf") return; // Leaf cannot drill down
  if (kind === "micro") {{
    viewStack.push({{ mode: "micro", nodeId: id, title: `微图谱：${{n.title.slice(0, 28)}}` }});
  }} else {{
    viewStack.push({{ mode: "ego", nodeId: id, title: `子谱系：${{n.title.slice(0, 28)}}` }});
  }}
  resetView();
  render();
}};

function drawNodeShape(x, y, col, kind, isPillar) {{
  if (kind === "leaf") {{
    // Distinct small dashed diamond (non-drillable leaf)
    const d = 7;
    return `<polygon points="${{x}},${{y-d}} ${{x+d}},${{y}} ${{x}},${{y+d}} ${{x-d}},${{y}}" fill="#0f172a" stroke="#64748b" stroke-width="1.6" stroke-dasharray="2.5,1.5"/>`;
  }}
  if (kind === "micro") {{
    // Gold double-ring circle (deep micro-graph available)
    return `<circle cx="${{x}}" cy="${{y}}" r="17" fill="none" stroke="#fbbf24" stroke-width="2" stroke-dasharray="4,2"/>
            <circle cx="${{x}}" cy="${{y}}" r="12" fill="${{col}}" stroke="#fbbf24" stroke-width="2.2"/>
            <text x="${{x}}" y="${{y+4}}" text-anchor="middle" fill="#0a0f1c" font-size="11" font-weight="800">★</text>`;
  }}
  // Drillable hub: bright double-ring circle
  const r = isPillar ? 12 : 9;
  return `<circle cx="${{x}}" cy="${{y}}" r="${{r+4}}" fill="none" stroke="${{col}}" stroke-width="1.3" opacity="0.7"/>
          <circle cx="${{x}}" cy="${{y}}" r="${{r}}" fill="${{isPillar ? col : '#1e293b'}}" stroke="${{col}}" stroke-width="2.2"/>`;
}}

function renderMacro() {{
  const dom = df.value;
  const onlyD = document.getElementById("onlyDrillable").checked;
  const q = document.getElementById("searchBox").value.trim().toLowerCase();
  const visNodes = ATLAS.nodes.filter(n =>
    (dom === "ALL" || n.domain === dom) &&
    (!onlyD || getNodeKind(n) !== "leaf") &&
    (!q || (n.title + " " + n.authors + " " + n.year + " " + n.id).toLowerCase().includes(q))
  );
  const visSet = new Set(visNodes.map(n => n.id));
  const visEdges = ATLAS.edges.filter(e => visSet.has(e.source) && visSet.has(e.target));

  const domList = Array.from(new Set(visNodes.map(n => n.domain))).sort();
  const years = visNodes.map(n => n.year || 1980);
  const maxY = Math.max(2025, ...years);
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

  let out = `<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/></marker></defs><g id="viewport" transform="translate(${{tx}},${{ty}}) scale(${{scale}})">`;
  [1900,1940,1960,1980,1995,2005,2012,2018,2024].forEach(yr => {{
    const gx = 160 + ((yr - 1900) / Math.max(1, (maxY - 1900))) * 2400;
    out += `<line x1="${{gx}}" y1="25" x2="${{gx}}" y2="${{Math.max(1400, domList.length*300)}}" stroke="#1e293b" stroke-dasharray="4,4"/><text x="${{gx+4}}" y="40" fill="#475569" font-size="13">${{yr}}</text>`;
  }});
  visEdges.forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const isAuto = e.evidence_tier === "E0_auto_citation_crawl";
    const mx = (a.x + b.x) / 2;
    out += `<path d="M ${{a.x}} ${{a.y}} C ${{mx}} ${{a.y}}, ${{mx}} ${{b.y}}, ${{b.x}} ${{b.y}}" fill="none" stroke="${{isAuto ? '#475569' : '#38bdf8'}}" stroke-width="${{isAuto ? 1.2 : 2.1}}" stroke-dasharray="${{isAuto ? '5,4' : ''}}" opacity="${{isAuto ? 0.6 : 0.85}}" marker-end="url(#arr)"/>`;
  }});
  visNodes.forEach(n => {{
    const p = pos.get(n.id);
    const col = DOMAIN_COLORS[n.domain] || "#94a3b8";
    const kind = getNodeKind(n);
    const isPillar = n.evidence_tier === "curated_pillar";
    const label = (n.title.length > 32 ? n.title.slice(0, 31) + "…" : n.title);
    const cursor = kind === "leaf" ? "default" : "pointer";
    const dbl = kind === "leaf" ? "" : `ondblclick="drillInto('${{n.id}}')"`;
    const titleTip = kind === "leaf" ? "叶子终点（无法下钻）" : (kind === "micro" ? "双击进入微图谱" : "双击查看上下游子谱系");
    out += `<g style="cursor:${{cursor}}" onclick="selectNode('${{n.id}}')" ${{dbl}}>
      <title>${{titleTip}}：${{n.title.replace(/"/g,'&quot;')}}</title>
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
    const x = 120 + (n.col != null ? n.col : (idx % 5)) * 270;
    const y = 100 + (n.slot != null ? n.slot : Math.floor(idx / 5)) * 115;
    pos.set(n.id, {{ x, y }});
  }});
  let out = `<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24"/></marker></defs><g id="viewport" transform="translate(${{tx}},${{ty}}) scale(${{scale}})">`;
  mg.edges.forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const mx = (a.x + b.x) / 2;
    out += `<path d="M ${{a.x+100}} ${{a.y}} C ${{mx}} ${{a.y}}, ${{mx}} ${{b.y}}, ${{b.x-100}} ${{b.y}}" fill="none" stroke="#fbbf24" stroke-width="1.8" opacity="0.8" marker-end="url(#arr)"/>`;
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
  const center = ATLAS.nodes.find(x => x.id === centerId);
  if (!center) return;
  const incE = inMap.get(centerId) || [];
  const outE = outMap.get(centerId) || [];
  const upNodes = incE.map(e => ATLAS.nodes.find(x => x.id === e.source)).filter(Boolean);
  const dnNodes = outE.map(e => ATLAS.nodes.find(x => x.id === e.target)).filter(Boolean);

  const pos = new Map();
  const cy = Math.max(260, Math.max(upNodes.length, dnNodes.length) * 45);
  pos.set(centerId, {{ x: 560, y: cy }});
  upNodes.forEach((n, i) => pos.set(n.id, {{ x: 140, y: 90 + i * 85 }}));
  dnNodes.forEach((n, i) => pos.set(n.id, {{ x: 980, y: 90 + i * 85 }}));

  let out = `<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/></marker></defs><g id="viewport" transform="translate(${{tx}},${{ty}}) scale(${{scale}})">`;
  out += `<text x="140" y="45" fill="#94a3b8" font-size="13" font-weight="700">← 上游思想前驱 (${{upNodes.length}})</text>`;
  out += `<text x="510" y="45" fill="#38bdf8" font-size="13" font-weight="700">当前焦点节点</text>`;
  out += `<text x="950" y="45" fill="#34d399" font-size="13" font-weight="700">下游延伸影响 (${{dnNodes.length}}) →</text>`;

  [...incE, ...outE].forEach(e => {{
    const a = pos.get(e.source), b = pos.get(e.target);
    if (!a || !b) return;
    const mx = (a.x + b.x) / 2;
    out += `<path d="M ${{a.x}} ${{a.y}} C ${{mx}} ${{a.y}}, ${{mx}} ${{b.y}}, ${{b.x}} ${{b.y}}" fill="none" stroke="#38bdf8" stroke-width="1.8" opacity="0.8" marker-end="url(#arr)"/>`;
  }});

  [center, ...upNodes, ...dnNodes].forEach(n => {{
    const p = pos.get(n.id);
    const col = DOMAIN_COLORS[n.domain] || "#94a3b8";
    const kind = getNodeKind(n);
    const cursor = (kind === "leaf" || n.id === centerId) ? "default" : "pointer";
    const dbl = (kind === "leaf" || n.id === centerId) ? "" : `ondblclick="drillInto('${{n.id}}')"`;
    const lbl = (n.title.length > 36 ? n.title.slice(0, 35) + "…" : n.title);
    out += `<g style="cursor:${{cursor}}" onclick="selectNode('${{n.id}}')" ${{dbl}}>
      ${{drawNodeShape(p.x, p.y, col, kind, n.id === centerId)}}
      <text x="${{p.x + 18}}" y="${{p.y + 4}}" fill="#f8fafc" font-size="12" font-weight="${{n.id===centerId?'700':'500'}}">${{n.year || ''}} · ${{lbl.replace(/</g,'&lt;')}}</text>
    </g>`;
  }});
  out += `</g>`;
  svg.innerHTML = out;
}}

function render() {{
  updateBreadcrumb();
  const cur = viewStack[viewStack.length - 1];
  if (cur.mode === "macro") renderMacro();
  else if (cur.mode === "micro") renderMicro(cur.nodeId);
  else if (cur.mode === "ego") renderEgo(cur.nodeId);
}}

window.selectMicroNode = function(parentId, mid) {{
  const mg = MICRO[parentId];
  const n = mg?.nodes.find(x => x.id === mid);
  if (!n) return;
  document.getElementById("inspector").innerHTML = `
    <h2>${{n.title}}</h2>
    <div><span class="badge b-micro">微图谱节点 · ${{n.id}}</span><span class="badge b-domain">${{n.date || ''}}</span></div>
    <div class="kv"><b>层级:</b> ${{n.tier || 'N/A'}}</div>
    <div class="kv"><b>摘要:</b> ${{n.sub || ''}}</div>
    <div class="kv"><b>详情:</b> ${{n.detail || '暂无补充'}}</div>
  `;
}};

window.selectNode = function(id) {{
  const n = ATLAS.nodes.find(x => x.id === id);
  if (!n) return;
  const kind = getNodeKind(n);
  const inc = inMap.get(id) || [];
  const outE = outMap.get(id) || [];
  const doiLink = n.doi ? `<a href="https://doi.org/${{n.doi}}" target="_blank" style="color:#38bdf8">${{n.doi}}</a>` : "历史经典 / 无 DOI";
  const kindBadge = kind === "micro"
    ? `<span class="badge b-micro">★ 含深层微图谱（可下钻）</span>`
    : (kind === "hub" ? `<span class="badge b-hub">◎ 可下钻枢纽（度数 ${{inc.length+outE.length}}）</span>` : `<span class="badge b-leaf">◆ 叶子终点（无法下钻）</span>`);
  const drillBtn = kind === "leaf"
    ? `<div class="drill-disabled">◆ 当前为叶子终点（无下级可下钻，无需双击）</div>`
    : `<button class="drill-cta" onclick="drillInto('${{n.id}}')">🔍 下钻展开该节点${{kind==='micro' ? '微图谱' : '上下游子谱系'}}</button>`;

  document.getElementById("inspector").innerHTML = `
    <h2>${{n.title}}</h2>
    <div>${{kindBadge}}<span class="badge b-domain">${{n.domain}}</span></div>
    ${{drillBtn}}
    <div class="kv"><b>ID:</b> ${{n.id}} · <b>年份:</b> ${{n.year || 'N/A'}}</div>
    <div class="kv"><b>作者:</b> ${{n.authors}}</div>
    <div class="kv"><b>DOI:</b> ${{doiLink}}</div>
    <div class="kv"><b>OpenAlex 被引:</b> ${{n.cited_by_count != null ? n.cited_by_count.toLocaleString() : '待同步'}}</div>
    <div class="kv"><b>证据层级:</b> <code>${{n.evidence_tier}}</code> (Round ${{n.crawler_round ?? 0}})</div>
    <div class="kv"><b>摘要:</b> ${{n.summary || ''}}</div>
    <div class="kv"><b>← 上游思想前驱 (${{inc.length}}):</b><br/>${{inc.map(e => '← ' + e.source + ' (' + e.relation + ')').join('<br/>') || '无'}}</div>
    <div class="kv"><b>→ 下游延伸影响 (${{outE.length}}):</b><br/>${{outE.map(e => '→ ' + e.target + ' (' + e.relation + ')').join('<br/>') || '无'}}</div>
  `;
}};

df.addEventListener("change", render);
document.getElementById("onlyDrillable").addEventListener("change", render);
document.getElementById("searchBox").addEventListener("input", render);
render();
</script>
</body>
</html>"""

    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Rendered interactive Explorer -> {OUT_HTML} ({os.path.getsize(OUT_HTML):,} B, micro_graphs={len(micro)})")


if __name__ == "__main__":
    render()
