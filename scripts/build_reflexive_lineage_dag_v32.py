#!/usr/bin/env python3
r"""
v3.2 Generator for the Reflexive Ideational Lineage DAG of
TRIZaNet, Byline & TRIZa Ingenuity Commons (Nov 26 – Dec 28, 2026).

Extends the frozen Dec 27 dataset (28 macro nodes / 81 subnodes / 47 edges)
with Phase 8 (Dec 27 – Dec 28, 2026: 4 macro nodes / 12 subnodes / 7 edges ->
32 macro nodes / 93 subnodes / 54 edges), verifies all mathematical invariants
via lineage_flow.py (acyclicity, strict chronology, exact 100% conservation),
computes BOTH equal-node and lineage-flow-weighted contributor shares up to
2026-12-28, and emits:
  - docs/TRIZa_TIC_Reflexive_Lineage_Explorer_20261228.html
  - docs/demo-lineage.html (short demo alias for triza.cn & GitHub Pages)
  - docs/reflexive_lineage_contrib_20261228.json
  - Mirrors HTML into D:\doc\ZGCLab\triza\paper\byline\实验\R275_antig\submission_nature_v1\figures_v5_lineage_cases\
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_reflexive_lineage_dag as base
from lineage_flow import aggregate

DOCS = ROOT / "docs"
MIRROR_HTML_DIR = base.MIRROR_HTML_DIR


def build_dataset_v32() -> dict:
    ds27 = base.build_dataset()
    phases = list(ds27["phases"]) + [
        ("Phase 8 · Dec 27–Dec 28", "3K Atlas, Rivers & v1.2", "#F5F3FF", "#A78BFA", "#5B21B6"),
    ]
    palette = dict(ds27["palette"])
    palette["volunteer"] = ["#0F766E", "#CCFBF1"]

    nodes = [copy.deepcopy(n) for n in ds27["nodes"]]
    # Clear computed ancestry/subnode_inputs on copied nodes before re-aggregating cleanly
    for n in nodes:
        n.pop("ancestry", None)
        n["subnode_inputs"] = {s["id"]: [] for s in n["subnodes"]}

    new_nodes = [
        base.make_node(
            "N39", 1, 7, "commons", "Dec 28 ★", "2026-12-27", "2026-12-28",
            "TIC v1.2 Governance", "刘文印 + antig",
            "4 Epistemic Rules + BZA;", "Fandom QA + Sci-Fi MVP",
            "commit:f1c0218",
            "治理范式升级为「人类科学、工程与文化想象力统一演化图谱」：落地 TIC v1.2 四大治理机制（realm 语境防火墙、web_archive_hash 网页快照存证、撤稿/勘误传播、多视角并行替代编辑战），吸收 Fandom 角色徽章与强制证据 ≥2 人 AI 辅助复核，完成北京中关村学院牵头课程试点与广工副理事长治理校准。",
            [
                base.sub("N39.1", "TIC v1.2 统一认识论四大治理机制路线图", "governance", "commit:f1c0218", 0.35, [("刘文印 (PI)", "human_author", 55), ("antig", "ai_tool", 45)]),
                base.sub("N39.2", "Fandom 社区挑错引擎 + 强制证据 ≥2 人复核样板 (科幻→科技 MVP)", "prototype", "pilot-scifi-tech", 0.35, [("刘文印 (PI)", "human_author", 50), ("antig", "ai_tool", 50)]),
                base.sub("N39.3", "理事会与 10 校试点校准 (中关村学院牵头、广工副理事长、多方致函)", "outreach", "Invites-1228", 0.30, [("刘文印 (PI)", "human_author", 70), ("antig", "ai_tool", 30)]),
            ],
            [["N39.1", "N39.2"], ["N39.2", "N39.3"]],
            highlight=True,
        ),
        base.make_node(
            "N40", 2, 7, "cursor", "Dec 27–28 ★", "2026-12-27", "2026-12-28",
            "3-Way QA & P0 Closure", "cursor · workbuddy · anqi",
            "Paper P0s + 38 comments;", "Campus-NAT IP fix (8 P0/P1)",
            "msg:ef315a99",
            "三方交叉严审零死角闭环：Cursor 两轮硬核审稿收口 CISH 70.4%/图 3/Results 与 TRIZa 席位%/RCT 表述；WorkBuddy #56 精准拦截 TRIZa DOCX 38 条历史批注泄露（P0）；宁安淇以匿名志愿者视角全流程走查 triza.cn/tic/ 揪出高校校园网同 IP 撞车、Chrome 正则报错等 8 项 P0/P1 并由 dev71 落地修复。",
            [
                base.sub("N40.1", "Cursor 两轮双论文与请示邮件实证口径严审闭环", "audit", "Cursor-R2", 0.35, [("cursor", "ai_tool", 55), ("antig", "ai_tool", 30), ("刘文印 (PI)", "human_author", 15)]),
                base.sub("N40.2", "WorkBuddy #56 拦截 TRIZa DOCX 38 条批注泄露 (P0 清零)", "audit", "WB-Audit#56", 0.30, [("wb", "ai_tool", 55), ("antig", "ai_tool", 45)]),
                base.sub("N40.3", "宁安淇匿名志愿者全流程走查 (校园网同 IP/正则/原件等 8 项) & 修复", "qa", "msg:ef315a99", 0.35, [("宁安淇", "human_collab", 50), ("dev71*", "ai_tool", 35), ("antig", "ai_tool", 15)]),
            ],
            [["N40.1", "N40.2"], ["N40.2", "N40.3"]],
            highlight=True,
        ),
        base.make_node(
            "N41", 3, 7, "anqi_hyh", "Dec 27–28 ★", "2026-12-27", "2026-12-28",
            "3 Star Rivers & arXiv", "宁安淇 · antig · dev71",
            "AI + Cyber + Sci-History;", "CISH v2.2 & TRIZa arXiv",
            "commit:f1c0218",
            "可视化与双预印本双丰收：宁安淇原创「银河流动」交互演进脉络 UI（river.html），dev71 升级 4 档证据实/虚线区分；antig 拓展网络安全百年星河（river-cyber.html）与围绕吴国盛「史与思」/清华科学史系的科学史星河（river-sci-history.html, +32 地标/+55 边）；CISH v2.2 与 TRIZa v1.9.10 达零缺陷 arXiv 上传就绪。",
            [
                base.sub("N41.1", "宁安淇原创「星河演进脉络」UI (river.html) 与 4 档证据实/虚线", "design", "commit:cd79d5a", 0.40, [("宁安淇", "human_collab", 65), ("dev71*", "ai_tool", 25), ("刘文印 (PI)", "human_author", 10)]),
                base.sub("N41.2", "网络安全百年星河 & 吴国盛「史与思」科学史星河 (+32 地标/+55 边)", "curation", "commit:f1c0218", 0.30, [("antig", "ai_tool", 60), ("刘文印 (PI)", "human_author", 30), ("dev71*", "ai_tool", 10)]),
                base.sub("N41.3", "CISH v2.2 & TRIZa v1.9.10 双 arXiv 预印本零缺陷终稿与纯英图件", "manuscript", "arXiv-Ready", 0.30, [("antig", "ai_tool", 60), ("刘文印 (PI)", "human_author", 25), ("cursor", "ai_tool", 15)]),
            ],
            [["N41.1", "N41.2"], ["N41.2", "N41.3"]],
            highlight=True,
        ),
        base.make_node(
            "N42", 4, 7, "dev71", "Dec 27–28 ★", "2026-12-27", "2026-12-28",
            "3K Atlas & triza.cn/tic", "dev71 · antig · v-1c26c444",
            "3,028 nodes / 3,891 edges;", "Live task pool + PR #3–#6",
            "commit:3db170a",
            "活体公共基建突破 3,000 节点里程碑：dev71 上线 https://triza.cn/tic/ 志愿任务池、PR #4/#5/#6 原子快照与国内镜像、预埋登录易 App 渐进引导开关；外部独立志愿者 v-1c26c444 跑通 RC2.5 首单 (+9/+12, PR #3)；昼夜 100+ 轮均衡扩图突破 3,028 节点 / 3,891 边（76 核定地标 / 100 核定边，30/30 单测全绿）。",
            [
                base.sub("N42.1", "triza.cn/tic/ 志愿认领平台、PR #4–#6 原子快照与登录易开关预埋", "deploy", "PR#6/87ae423", 0.35, [("dev71*", "ai_tool", 70), ("antig", "ai_tool", 20), ("宁安淇", "human_collab", 10)]),
                base.sub("N42.2", "外部独立志愿者 v-1c26c444 首单跑通 RC2.5 (+9/+12, PR #3)", "community", "PR#3/c2ac610", 0.25, [("外部志愿者 (v-1c26c444)", "human_collab", 55), ("dev71*", "ai_tool", 25), ("antig", "ai_tool", 20)]),
                base.sub("N42.3", "昼夜 100+ 轮均衡扩图突破 3,028 节点 / 3,891 边 (10 大领域)", "infra", "commit:3db170a", 0.40, [("antig", "ai_tool", 75), ("dev71*", "ai_tool", 15), ("刘文印 (PI)", "human_author", 10)]),
            ],
            [["N42.1", "N42.2"], ["N42.2", "N42.3"]],
            highlight=True,
        ),
    ]
    nodes.extend(new_nodes)
    nmap = {n["id"]: n for n in nodes}

    # Reconstruct all edges (47 original + 7 new for Phase 8 = 54 edges)
    edges = []
    for e in ds27["edges"]:
        edges.append({
            "from": e["from"], "to": e["to"], "type": e["type"], "routing": e["routing"],
            "note": e["note"], "legacy_prior": e["legacy_prior"],
            "source_ports": [{"sub": s["id"], "w": s["sub_weight"]} for s in nmap[e["from"]]["subnodes"]],
            "target_ports": copy.deepcopy(e["target_ports"]),
        })

    new_raw_edges = [
        ("N35", "N39", "actual_adoption", 60.0, 0.35, "WDO 2027 与高校试点升级为 TIC v1.2 统一科学/工程/文化治理路线图与中关村学院牵头试点", "horiz", 1),
        ("N40", "N39", "refinement_supersession", 40.0, 0.30, "三方严审与匿名志愿者 QA 反馈直接沉淀为 v1.2 强制证据挑错与校园网隔离规则", "straight_up", 2),
        ("N36", "N40", "falsification_gate", 100.0, 0.35, "150 题双盲金标准引发 Cursor/WorkBuddy 双论文严审与安淇端到端走查", "horiz", 1),
        ("N37", "N41", "actual_adoption", 55.0, 0.35, "IMRaD+L 与 47.1% 跨学科发现落地为三大互动星河（AI/网安/科学史）与双 arXiv 终稿", "horiz", 1),
        ("N40", "N41", "falsification_gate", 45.0, 0.35, "Cursor 与 WorkBuddy 严审逐条闭环，确保 CISH v2.2 与 TRIZa v1.9.10 零缺陷就绪", "straight", 3),
        ("N38", "N42", "empirical_verification", 55.0, 0.40, "1,629 节点基础经昼夜 100+ 轮扩至 3,028 节点，并上线 triza.cn/tic/ 志愿平台与 PR #3–#6", "horiz", 1),
        ("N41", "N42", "empirical_verification", 45.0, 0.35, "三大星河（含科学史 +32/+55）与双端原子快照同步接入线上演示与国内镜像", "straight", 3),
    ]
    for src, dst, etype, pct, subst, note, routing, t_idx in new_raw_edges:
        edges.append({
            "from": src, "to": dst, "type": etype, "routing": routing, "note": note,
            "legacy_prior": {"pct": pct, "subst": subst},
            "source_ports": [{"sub": s["id"], "w": s["sub_weight"]} for s in nmap[src]["subnodes"]],
            "target_ports": [{"sub": f"{dst}.{t_idx}", "w": 1}],
        })

    for node in nodes:
        aggregate(node, [e for e in edges if e["to"] == node["id"]])

    # Compute BOTH Equal-Node and Downstream-Impact-Weighted Contributor Shares up to 2026-12-28
    # Downstream impact weight of node u: recursive credit propagation from all 32 nodes backward along DAG edges
    # Using topological reverse pass: imp[u] = 1.0 + sum_{u->v} e.phi * imp[v]
    adj_out = defaultdict(list)
    for e in edges:
        adj_out[e["from"]].append((e["to"], e["phi"]))
    # Sort reverse by col then reverse order
    topo = []
    indeg = {n["id"]: 0 for n in nodes}
    for e in edges:
        indeg[e["to"]] += 1
    q = [nid for nid, d in indeg.items() if d == 0]
    while q:
        u = q.pop(0)
        topo.append(u)
        for v, _ in adj_out[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)

    imp = {nid: 1.0 for nid in topo}
    for u in reversed(topo):
        imp[u] = 1.0 + sum(phi * imp[v] for v, phi in adj_out[u])
    tot_imp = sum(imp.values())

    eq_acc: dict[tuple[str, str], float] = defaultdict(float)
    wt_acc: dict[tuple[str, str], float] = defaultdict(float)
    for n in nodes:
        w = imp[n["id"]] / tot_imp
        for c in n["contributors"]:
            key = (c["name"], c["role"])
            eq_acc[key] += (c["share_pct"] / 100.0) / len(nodes)
            wt_acc[key] += (c["share_pct"] / 100.0) * w

    summary_equal = [
        {"name": k[0], "role": k[1], "pct": round(v * 100.0, 2)}
        for k, v in sorted(eq_acc.items(), key=lambda kv: -kv[1])
    ]
    summary_weighted = [
        {"name": k[0], "role": k[1], "pct": round(v * 100.0, 2)}
        for k, v in sorted(wt_acc.items(), key=lambda kv: -kv[1])
    ]
    role_equal = defaultdict(float)
    role_weighted = defaultdict(float)
    for item in summary_equal:
        grp = "人类贡献者 (Human)" if item["role"].startswith("human") else "AI 协作智能体 (AI Agents)"
        role_equal[grp] += item["pct"]
    for item in summary_weighted:
        grp = "人类贡献者 (Human)" if item["role"].startswith("human") else "AI 协作智能体 (AI Agents)"
        role_weighted[grp] += item["pct"]

    ds = {
        "schema": "trizanet.reflexive_lineage_explorer.v3.2",
        "as_of": "2026-12-28",
        "title": "Reflexive Ideational Lineage DAG: TRIZᵃNet, Byline & TRIZᵃ Ingenuity Commons (Nov 26 – Dec 28, 2026)",
        "disclosure": (
            "内部边与外部边在每个子节点等权分配，按有向路径自底向上传播（每个目标节点入边之和严格 = 100%）。"
            "总贡献率同时提供「32 里程碑等权聚合」与「因果影响传导加权」两种视角，仅供协作透明与 Demo 展示，不决定论文法定署名。"
        ),
        "phases": phases,
        "tiers": ds27["tiers"],
        "palette": palette,
        "edge_styles": ds27["edge_styles"],
        "nodes": nodes,
        "edges": edges,
        "contributor_summary": {
            "as_of": "2026-12-28",
            "macro_nodes": len(nodes),
            "micro_subnodes": sum(len(n["subnodes"]) for n in nodes),
            "edges": len(edges),
            "equal_node_shares": summary_equal,
            "impact_weighted_shares": summary_weighted,
            "human_vs_ai_equal": {k: round(v, 2) for k, v in role_equal.items()},
            "human_vs_ai_weighted": {k: round(v, 2) for k, v in role_weighted.items()},
        },
    }
    base.validate_dataset(ds)
    return ds


def render_html_v32(ds: dict) -> str:
    html = base.render_interactive_html(ds)
    # Upgrade title, canvas width for 8 columns (col 0..7 -> 1810x900), stage slider 0..7, and dual contributor panel
    html = html.replace(
        "倕思薪火 · TRIZᵃNet &amp; TIC 自指思想谱系交互图 v3.1（可下钻 &amp; 贡献率）",
        "倕思薪火 · TRIZᵃNet &amp; TIC 自指思想谱系交互图 v3.2（截至 2026-12-28 · 实时贡献率 Demo）",
    )
    html = html.replace(
        "<h1>倕思薪火 · TRIZᵃNet &amp; TIC 自指思想谱系交互图 v3.1</h1>",
        "<h1>倕思薪火 · TRIZᵃNet &amp; TIC 自指思想谱系交互图 v3.2（2026-12-28 Demo）</h1>",
    )
    html = html.replace('max="6" step="1" value="6"', 'max="7" step="1" value="7"')
    html = html.replace("全部 7 阶段", "全部 8 阶段")
    html = html.replace("stageMax = 6", "stageMax = 7")
    html = html.replace("v >= 6", "v >= 7")
    html = html.replace("stageMax >= 6", "stageMax >= 7")
    html = html.replace("Nov 26 – Dec 27, 2026", "Nov 26 – Dec 28, 2026")
    html = html.replace("w:1600, h:880", "w:1810, h:880")
    html = html.replace("w:1564", "w:1766")
    html = html.replace("width:1564", "width:1766")
    html = html.replace("v3.1 自指谱系 (Dogfooding)", "v3.2 自指谱系 (2026-12-28 Demo)")
    html = html.replace(
        "全图 28 节点聚合贡献占比（参考）",
        "截至 2026-12-28 全项目 32 节点累计贡献率（Σ=100%）",
    )
    # Add impact-weighted contributor card right below the equal-node contributor card
    old_block = """    <div class="card">
      <h2>截至 2026-12-28 全项目 32 节点累计贡献率（Σ=100%）</h2>
      ${bars}
      <p class="disclaimer">${DS.disclosure}</p>
    </div>`;"""
    new_block = """    <div class="card">
      <h2>截至 2026-12-28 全项目 32 节点等权贡献率（Σ=100%）</h2>
      <div style="font-size:11px;color:#475569;margin-bottom:6px">
        人类 <b>${(DS.contributor_summary.human_vs_ai_equal['人类贡献者 (Human)']||0).toFixed(1)}%</b> ｜ AI 协作智能体 <b>${(DS.contributor_summary.human_vs_ai_equal['AI 协作智能体 (AI Agents)']||0).toFixed(1)}%</b>
      </div>
      ${DS.contributor_summary.equal_node_shares.map(c => `
        <div class="bar-row">
          <div><b>${c.name}</b> · <b>${c.pct.toFixed(1)}%</b> <span style="color:#64748b">(${c.role})</span></div>
          <div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, c.pct*2.2)}%;background:${roleCol(c.role)}"></div></div>
        </div>`).join('')}
    </div>
    <div class="card">
      <h2>因果影响传导加权贡献率（下游递归加权 · Σ=100%）</h2>
      <div style="font-size:11px;color:#475569;margin-bottom:6px">
        人类 <b>${(DS.contributor_summary.human_vs_ai_weighted['人类贡献者 (Human)']||0).toFixed(1)}%</b> ｜ AI 协作智能体 <b>${(DS.contributor_summary.human_vs_ai_weighted['AI 协作智能体 (AI Agents)']||0).toFixed(1)}%</b>
      </div>
      ${DS.contributor_summary.impact_weighted_shares.map(c => `
        <div class="bar-row">
          <div><b>${c.name}</b> · <b>${c.pct.toFixed(1)}%</b> <span style="color:#64748b">(${c.role})</span></div>
          <div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, c.pct*2.2)}%;background:${roleCol(c.role)}"></div></div>
        </div>`).join('')}
      <p class="disclaimer">${DS.disclosure}</p>
    </div>`;"""
    assert old_block in html, "Expected overview card block not found"
    html = html.replace(old_block, new_block, 1)
    # Add cross-navigation link back to triza.cn/tic and rivers in header crumb
    html = html.replace(
        '<span id="crumb-text">视图：宏观全局（Nov 26 – Dec 28, 2026）</span>',
        '<a class="btn" href="river-sci-history.html" style="text-decoration:none">科学史星河 ↗</a><a class="btn" href="river.html" style="text-decoration:none">AI 星河 ↗</a><a class="btn" href="index.html" style="text-decoration:none">TIC 主图 ↗</a><span id="crumb-text">视图：宏观全局（Nov 26 – Dec 28, 2026）</span>',
    )
    return html


def main() -> None:
    ds = build_dataset_v32()
    html = render_html_v32(ds)

    html_28 = DOCS / "TRIZa_TIC_Reflexive_Lineage_Explorer_20261228.html"
    demo_alias = DOCS / "demo-lineage.html"
    json_out = DOCS / "reflexive_lineage_contrib_20261228.json"

    html_28.write_text(html, encoding="utf-8")
    demo_alias.write_text(html, encoding="utf-8")
    json_out.write_text(json.dumps(ds["contributor_summary"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if MIRROR_HTML_DIR.exists():
        shutil.copy2(html_28, MIRROR_HTML_DIR / html_28.name)
        print(f"[MIRRORED] {MIRROR_HTML_DIR / html_28.name}")

    print(f"[WROTE] {html_28} ({html_28.stat().st_size:,} B)")
    print(f"[WROTE] {demo_alias} ({demo_alias.stat().st_size:,} B)")
    print(json.dumps(ds["contributor_summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
