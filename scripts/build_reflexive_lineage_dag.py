#!/usr/bin/env python3
"""
Single-source generator for the Reflexive Ideational Lineage DAG of
TRIZaNet, Byline & TRIZa Ingenuity Commons (Nov 26 - Dec 27, 2026).

Enforces three hard mathematical invariants before emitting ANY artifact:
  1. Acyclicity (Kahn topological sort covers 100% of macro & micro nodes).
  2. Strict Chronological Causality (src.date_start <= dst.date_start AND
     src.date_start <= dst.date_end on EVERY edge; zero backward-in-time links).
  3. Conservation of Contribution Shares (every node's contributors sum to 100.0%,
     and every non-root node's incoming ancestry shares sum to 100.0%).

Outputs:
  - docs/fig_triza_tic_reflexive_lineage_20261227.svg  (publication vector)
  - docs/fig_triza_tic_reflexive_lineage_20261227.png  (high-DPI raster via Edge/rsvg/cairo)
  - docs/TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html (interactive drill-down explorer v3.1)
  - Mirrors SVG/PNG/HTML into the TRIZa submission directory if present.
"""

from __future__ import annotations

if __package__:
    from .lineage_flow import aggregate, require, fraction
else:
    from lineage_flow import aggregate, require, fraction

import json
import os
import shutil
import subprocess
import sys
from collections import defaultdict, deque
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
MIRROR_FIG_DIR = Path(
    r"D:\doc\ZGCLab\triza\paper\byline\实验\R275_antig\submission_nature_v1\figures_v5_final"
)
MIRROR_HTML_DIR = Path(
    r"D:\doc\ZGCLab\triza\paper\byline\实验\R275_antig\submission_nature_v1\figures_v5_lineage_cases"
)

PHASES = [
    ("Phase 1 · Nov 26–Dec 10", "Foundation & Relay", "#F1F5F9", "#CBD5E1", "#1E293B"),
    ("Phase 2 · Dec 11–Dec 14", "Audits & 4 Ecosystems", "#F1F5F9", "#CBD5E1", "#1E293B"),
    ("Phase 3 · Dec 15–Dec 17", "Clock, Split & V2 UI", "#F1F5F9", "#CBD5E1", "#1E293B"),
    ("Phase 4 · Dec 18–Dec 23", "v1.9 Freeze & Open Seed", "#F1F5F9", "#CBD5E1", "#1E293B"),
    ("Phase 5 · Dec 24–Dec 25", "LOD/Snap & Forensics", "#EFF6FF", "#93C5FD", "#15437A"),
    ("Phase 6 · Dec 25–Dec 26", "944-Paper & Rigor", "#ECFDF5", "#6EE7B7", "#0E7C66"),
    ("Phase 7 · Dec 26–Dec 27", "Gold, IMRaD+L & TIC", "#FFFBEB", "#F59E0B", "#B45309"),
]

TIERS = [
    (1, "TIER 1", "Root Axioms", "& Governance", "根公理与治理", "#0B2447", "#F8FAFC", "#CBD5E1"),
    (2, "TIER 2", "Falsification", "& Audit Gates", "证伪与门控", "#991B1B", "#FEF2F2", "#FECACA"),
    (3, "TIER 3", "Ideational", "Dynamics & AI", "方法与理论", "#15437A", "#EFF6FF", "#BFDBFE"),
    (4, "TIER 4", "Open Infra", "& Validation", "基建与实证", "#0E7C66", "#ECFDF5", "#A7F3D0"),
]

PALETTE = {
    "PI": ["#0B2447", "#E2E8F0"],
    "codex8642": ["#991B1B", "#FEE2E2"],
    "cursor": ["#7C3AED", "#EDE9FE"],
    "workbuddy": ["#B45309", "#FEF3C7"],
    "antig": ["#15437A", "#DBEAFE"],
    "wangkai": ["#0369A1", "#E0F2FE"],
    "anqi_hyh": ["#BE185D", "#FCE7F3"],
    "dev71": ["#0E7C66", "#D1FAE5"],
    "commons": ["#B45309", "#FEF3C7"],
}

EDGE_STYLES = {
    "actual_adoption": ["#1E293B", "none", "arrBlk", "真实采纳 / 直接演化"],
    "falsification_gate": ["#B91C1C", "none", "arrRed", "证伪门控 / 审计拦截"],
    "refinement_supersession": ["#C26A00", "5,3", "arrAmb", "修订反馈 / 治理升级"],
    "empirical_verification": ["#0E7C66", "none", "arrGrn", "实证校验 / 开源基建支撑"],
}


def sub(sid: str, label: str, kind: str, ref: str, sub_weight: float, contribs: list[tuple[str, str, float]]):
    total = sum(c[2] for c in contribs)
    require(abs(total - 100.0) < 1e-9, f"Subnode {sid} contributor sum = {total}")
    c_list = [{"name": n, "role": r, "share_pct": round(p, 1)} for n, r, p in contribs]
    badge = " · ".join(f"{n.split(' ')[0]} {p:.0f}%" for n, _, p in contribs)
    return {
        "id": sid,
        "label": label,
        "kind": kind,
        "ref": ref,
        "sub_weight": round(sub_weight, 3),
        "contributors": c_list,
        "contributor_badge": badge,
    }


def make_node(
    nid: str,
    tier: int,
    col: int,
    group: str,
    date_label: str,
    date_start: str,
    date_end: str,
    title: str,
    actor_short: str,
    desc1: str,
    desc2: str,
    msg_id: str,
    detail: str,
    subnodes: list[dict],
    internal_edges: list[list[str]],
    highlight: bool = False,
):
    sw_sum = sum(s["sub_weight"] for s in subnodes)
    require(abs(sw_sum - 1.0) < 1e-9, f"Node {nid} sub_weight sum = {sw_sum}")
    # Aggregate node-level contributor shares strictly from weighted subnodes
    agg: dict[tuple[str, str], float] = defaultdict(float)
    for s in subnodes:
        for c in s["contributors"]:
            agg[(c["name"], c["role"])] += s["sub_weight"] * (c["share_pct"] / 100.0)
    raw = sorted(agg.items(), key=lambda kv: -kv[1])
    # Normalize cleanly to exact 100.0%
    tot = sum(v for _, v in raw)
    contribs = []
    running = 0.0
    for idx, ((name, role), val) in enumerate(raw):
        if idx == len(raw) - 1:
            pct = round(100.0 - running, 1)
        else:
            pct = round(val / tot * 100.0, 1)
            running += pct
        contribs.append({"name": name, "role": role, "share_pct": pct})
    badge = " · ".join(
        f"{c['name'].split(' ')[0]} {c['share_pct']:.0f}%" for c in contribs[:3]
    )
    return {
        "id": nid,
        "tier": tier,
        "col": col,
        "slot": 0,
        "group": group,
        "date": date_label,
        "date_start": date_start,
        "date_end": date_end,
        "title": title,
        "actor_short": actor_short,
        "desc1": desc1,
        "desc2": desc2,
        "msgId": msg_id,
        "detail": detail,
        "subnodes": subnodes,
        "internal_edges": internal_edges,
        "contributors": contribs,
        "contributor_badge": badge,
        "expandable": len(subnodes) > 0,
        "highlight": highlight,
        "subnode_inputs": {s["id"]: [] for s in subnodes},
    }


def build_dataset() -> dict:
    nodes = [
        # ==================== PHASE 1 (col 0): Nov 26 - Dec 10 ====================
        make_node(
            "N1", 1, 0, "PI", "Nov 26", "2026-11-26", "2026-11-26",
            "TRIZᵃNet & Byline", "刘文印 (Human PI)",
            "Process provenance E1-t", "vs E1-p; abstain gate",
            "r232-root",
            "项目总起点：提出可核验多尺度人机协作谱系（TRIZᵃNet + Byline），确立独立见证过程溯源（E1-t）与可摆拍自述（E1-p）的边界、关键证据缺失时强制弃权（abstain）原则，以及韦弗三层传播视角。",
            [
                sub("N1.1", "多尺度缩放思想谱系 (Zoom-In/Out Lineage)", "axiom", "r232-root", 0.35, [("刘文印 (PI)", "human_author", 100)]),
                sub("N1.2", "E1-t 独立见证 vs E1-p 自述边界", "axiom", "Byline Spec", 0.35, [("刘文印 (PI)", "human_author", 100)]),
                sub("N1.3", "韦弗三层镜头与缺证弃权公理", "principle", "Weaver Lens", 0.30, [("刘文印 (PI)", "human_author", 100)]),
            ],
            [["N1.1", "N1.2"], ["N1.2", "N1.3"]],
        ),
        make_node(
            "N5", 2, 0, "codex8642", "Dec 08", "2026-12-08", "2026-12-08",
            "R243 Cache Refutation", "codex/8642 (AI)",
            "12/16 cold-replay flaw", "caught & fixed",
            "3a6d0e5f",
            "16 组冷重建对照证伪实验：揭露仅凭缓存值命中会造成 12/16 假阳性归因、末路径规则造成 2/16 假拒，确立“实际依赖 ≠ 可重建性”核心判据。",
            [
                sub("N5.1", "值缓存假通过证伪 (12/16 假阳性)", "falsification", "3a6d0e5f", 0.35, [("codex/8642", "ai_tool", 100)]),
                sub("N5.2", "末路径假拒绝证伪 (2/16 漏判)", "falsification", "3a6d0e5f", 0.30, [("codex/8642", "ai_tool", 100)]),
                sub("N5.3", "确立“真实使用 ≠ 可重建性”公理", "principle", "R243", 0.35, [("codex/8642", "ai_tool", 80), ("刘文印 (PI)", "human_author", 20)]),
            ],
            [["N5.1", "N5.2"], ["N5.2", "N5.3"]],
        ),
        make_node(
            "N11", 3, 0, "antig", "Dec 10–14", "2026-12-10", "2026-12-14",
            "Open vs Closed World", "antig (AI) + PI",
            "Evidence-missing abstain;", "10× risk drop at match",
            "5f17982d",
            "明确 TRIZᵃNet 面向开放世界科学/软件证据（区别于闭世界 Lean 形式化自动研究），结合缺证弃权规则，在匹配覆盖率下将前沿模型排序超额风险压低 10 倍。",
            [
                sub("N11.1", "开放世界溯源 vs 闭世界形式化定位", "framing", "5f17982d", 0.40, [("antig", "ai_tool", 70), ("刘文印 (PI)", "human_author", 30)]),
                sub("N11.2", "缺证弃权门控 (10× 风险降幅)", "method", "Study 7B/7C", 0.35, [("antig", "ai_tool", 85), ("刘文印 (PI)", "human_author", 15)]),
                sub("N11.3", "与前置 TRIZᵃ 流程衔接", "citation", "arXiv:2610.04555", 0.25, [("刘文印 (PI)", "human_author", 75), ("antig", "ai_tool", 25)]),
            ],
            [["N11.1", "N11.2"], ["N11.3", "N11.1"]],
        ),
        make_node(
            "N19", 4, 0, "dev71", "Nov 26", "2026-11-26", "2026-11-26",
            "TRIZᵃNet Relay v0.1", "dev1* + dev71*",
            "Encrypted rooms; signed", "receipts; multi-agent bus",
            "2a4eac6e",
            "Day-1 落地的加密中继总线：提供加密协作房间、签名消息信封、成员名单核验与 R312 证据回执规范，支撑后续全部多 Agent 协作与溯源审计。",
            [
                sub("N19.1", "加密协作房间与签名信封总线", "infra", "2a4eac6e", 0.50, [("dev1*", "ai_tool", 70), ("dev71*", "ai_tool", 30)]),
                sub("N19.2", "R312 证据回执与成员核验规范", "infra", "v0.1.41", 0.50, [("dev1*", "ai_tool", 80), ("dev71*", "ai_tool", 20)]),
            ],
            [["N19.1", "N19.2"]],
        ),

        # ==================== PHASE 2 (col 1): Dec 11 - Dec 14 ====================
        make_node(
            "N2", 1, 1, "PI", "Dec 14", "2026-12-14", "2026-12-14",
            "Semantic Ledger Rule", "刘文印 (Human PI)",
            "No raw counts; verifiable", "tiered human/AI roles",
            "PI-dir-1214",
            "彻底摒弃“按消息条数/代码行数记功”，确立基于语义思想节点与因果边的分层记账规则，严格区分人类法律署名与 AI 工具执行归因。",
            [
                sub("N2.1", "废止原始消息计数记功", "policy", "PI-dir-1214", 0.40, [("刘文印 (PI)", "human_author", 100)]),
                sub("N2.2", "四层不可通约角色分离规范", "schema", "v1.7_READY", 0.30, [("刘文印 (PI)", "human_author", 60), ("cursor", "ai_tool", 40)]),
                sub("N2.3", "人类法律作者与 AI 贡献边界", "governance", "Nature Policy", 0.30, [("刘文印 (PI)", "human_author", 100)]),
            ],
            [["N2.1", "N2.2"], ["N2.2", "N2.3"]],
        ),
        make_node(
            "N6-7", 2, 1, "codex8642", "Dec 11–14", "2026-12-11", "2026-12-14",
            "Leak & 40s Floor Gate", "codex/8642 + 刘文印",
            "Tooltip leak blocked;", "45/45 audit & P2 pause",
            "1320bf25",
            "多重证伪拦截：45/45 核查拦截过早版本、时间外推证伪暂停 P2 装配理论、抓出提示框互信息泄露，并通过 PI 亲测暴露 40s 单题地板导致 17/20 超时。",
            [
                sub("N6-7.1", "45/45 审计门控与 P2 时间外推证伪", "falsification", "82005285", 0.35, [("codex/8642", "ai_tool", 100)]),
                sub("N6-7.2", "Tooltip 互信息泄露与 PMC XML 纠偏", "audit", "1320bf25", 0.30, [("codex/8642", "ai_tool", 100)]),
                sub("N6-7.3", "PI 亲测暴露 40s 单题超时地板 (17/20)", "pilot", "TEST-fb15f825", 0.35, [("刘文印 (PI)", "human_author", 100)]),
            ],
            [["N6-7.1", "N6-7.2"], ["N6-7.2", "N6-7.3"]],
        ),
        make_node(
            "N12-13", 3, 1, "antig", "Dec 14", "2026-12-14", "2026-12-14",
            "4-Eco & W3C/EIP Tests", "antig + codex/8642",
            "71% retracted cited; 94%", "unflagged; 1,724 specs",
            "eb820b50",
            "四大公共生态实证与跨组织标准回测：380 篇临床综述中 70.7% 撤稿论文仍被引用且 94.0% 未示警；1,000 份 2026 GHSA 漏洞通告零结构化易损函数；W3C 1,724 份规范与 EIP 治理漂移边界测试。",
            [
                sub("N12-13.1", "临床撤稿传播 (70.7% 续引 / 94.0% 无预警)", "empirical", "Fig. 2", 0.30, [("antig", "ai_tool", 100)]),
                sub("N12-13.2", "1,000 份 2026 GHSA 与 181 真实补丁噪音", "empirical", "Fig. 3", 0.25, [("antig", "ai_tool", 60), ("wb", "ai_tool", 40)]),
                sub("N12-13.3", "W3C 1,724 规范 & 以太坊 EIP 迁移边界", "empirical", "c87eed1a", 0.25, [("codex/8642", "ai_tool", 100)]),
                sub("N12-13.4", "N=98 人类盲测与 22 轮前沿 LLM 隔离审计", "empirical", "Fig. 4–5", 0.20, [("antig", "ai_tool", 60), ("dev71*", "ai_tool", 40)]),
            ],
            [["N12-13.1", "N12-13.4"], ["N12-13.2", "N12-13.3"]],
        ),
        make_node(
            "N20-21", 4, 1, "dev71", "Dec 14–16", "2026-12-14", "2026-12-16",
            "Web RCT & 6c Offline", "dev71 · 417e8169",
            "SHA-256 portals; 1,024", "clock slots verified",
            "ce84ce31",
            "部署 triza.cn 在线盲测门户（v1.2–v1.4 & Plan A）及 Study 6c 离线版：实现 240s 前台独立计时器、切屏遮罩、刷新断点恢复与 1,024 槽位配对校验。",
            [
                sub("N20-21.1", "triza.cn 匿名 RCT 门户 (SHA-256 回执)", "deploy", "live-v1.4", 0.45, [("dev71*", "ai_tool", 100)]),
                sub("N20-21.2", "6c 离线版 240s 计时边界 (239999/240000ms)", "test", "ce84ce31", 0.55, [("dev71*", "ai_tool", 100)]),
            ],
            [["N20-21.1", "N20-21.2"]],
        ),

        # ==================== PHASE 3 (col 2): Dec 15 - Dec 17 ====================
        make_node(
            "N3", 1, 2, "PI", "Dec 16", "2026-12-16", "2026-12-16",
            "Equal-Time Clock Goal", "刘文印 (Human PI)",
            "Matched 240s budget;", "Study 6c pre-registration",
            "PI-dir-1216",
            "确立严格“单一等时预算（每 10 题组固定 240 秒）”确证终点，并强制在伦理审查与形式审计通过前暂停一切正式招募（N_formal=0）。",
            [
                sub("N3.1", "单一固定总时间预算 (240s / 10题组)", "design", "PI-dir-1216", 0.60, [("刘文印 (PI)", "human_author", 100)]),
                sub("N3.2", "未过伦理零招募硬门禁 (N_formal=0)", "gate", "PI-dir-1216", 0.40, [("刘文印 (PI)", "human_author", 100)]),
            ],
            [["N3.1", "N3.2"]],
        ),
        make_node(
            "N8-9", 2, 2, "cursor", "Dec 16", "2026-12-16", "2026-12-16",
            "Prefix/Meta & Clock Gate", "cursor + wb + 8642",
            "1011/1024 mismatch fix;", "single-clock endpoint",
            "fd63d662",
            "联合审计门控：cursor 重构单一时钟主终点并剔除自动转介偏差；8642 捕获 1,011/1,024 跨臂前缀失配；wb 锁定元数据与平局规则冲突。",
            [
                sub("N8-9.1", "单一时钟 ΔTotalErrors 终点 (去 150s/自动转介)", "endpoint", "eb62aecc", 0.40, [("cursor", "ai_tool", 100)]),
                sub("N8-9.2", "捕获 1,011/1,024 跨臂前缀失配", "falsification", "ef9edbec", 0.35, [("codex/8642", "ai_tool", 100)]),
                sub("N8-9.3", "元数据冲突与 LOO 平局 UNDECIDED 界定", "audit", "fd63d662", 0.25, [("wb", "ai_tool", 70), ("antig", "ai_tool", 30)]),
            ],
            [["N8-9.1", "N8-9.2"], ["N8-9.2", "N8-9.3"]],
        ),
        make_node(
            "N14-17", 3, 2, "wangkai", "Dec 16–17", "2026-12-16", "2026-12-17",
            "Split v3.1, V2 UI & R337", "王凯 · 8642 · antig",
            "Zero-gold blind; 3-pane", "UI; R337 sealed E0",
            "3aa6bcde",
            "工程与协议整合：冻结零真值盲包 v2.3.3 与 SplitTable v3.1（0/1024 相邻冲突），固化 R329 t-OBF 边界（2.85/1.99）、王凯团队 V2 三栏协作 UI 与 R337 盲封投票共识机制。",
            [
                sub("N14-17.1", "v2.3.3 零真值盲包 & SplitTable v3.1 (0/1024)", "artifact", "3aa6bcde", 0.30, [("antig", "ai_tool", 100)]),
                sub("N14-17.2", "R329 累积时间切片与精确 t-OBF 边界", "stats", "eeff9e93", 0.25, [("codex/8642", "ai_tool", 100)]),
                sub("N14-17.3", "TRIZᵃNet V2 三栏工作区与多 Agent UI 规范", "ui_design", "8edfceae", 0.25, [("王凯", "human_collab", 60), ("kaiwen-codex", "ai_tool", 40)]),
                sub("N14-17.4", "R337 延迟证据盲封 E0 SHA-256 共识协议", "protocol", "3fe015a8", 0.20, [("codex/8642", "ai_tool", 75), ("黄熠恒", "human_collab", 25)]),
            ],
            [["N14-17.1", "N14-17.2"], ["N14-17.3", "N14-17.4"]],
        ),
        make_node(
            "N22-24", 4, 2, "dev71", "Dec 17–18", "2026-12-17", "2026-12-18",
            "RC3 & Pilot1-A/B", "dev71 · 宁安淇 · cursor",
            "2-colleague pilot; live", "renewal & Edge checks",
            "pilot1-ab",
            "完成 Study 6c RC3 构建与 2 位同事预试（Pilot1-A/B），完成 Edge 浏览器端到端核验、阅读负荷实测（E0 69s vs E1 95s）与断点续传回归测试。",
            [
                sub("N22-24.1", "6c RC3 发布与 Edge 端到端回归测试", "deploy", "rc3-check", 0.45, [("dev71*", "ai_tool", 80), ("cursor", "ai_tool", 20)]),
                sub("N22-24.2", "Pilot1-A/B 双人预试与阅读负荷评估", "pilot", "edb02eab", 0.55, [("宁安淇", "human_collab", 60), ("dev71*", "ai_tool", 40)]),
            ],
            [["N22-24.1", "N22-24.2"]],
        ),

        # ==================== PHASE 4 (col 3): Dec 18 - Dec 23 ====================
        make_node(
            "N4", 1, 3, "PI", "Dec 18–22", "2026-12-18", "2026-12-22",
            "Ethics & Open-Seed Rule", "刘文印 (Human PI)",
            "BUPT IRB + Apache-2.0 /", "CC BY-SA Commit-Reveal",
            "e3a891af",
            "治理与开源确立：Dec 18 选定 Plan X（80/160）并启动北邮网安伦理包；Dec 22 拍板建立 Apache-2.0 代码 + CC BY-SA 4.0 数据只增不改公共仓库，践行 Commit-Now, Reveal-Later。",
            [
                sub("N4.1", "Plan X (80/160) 与北邮伦理包 A–G", "compliance", "e3a891af", 0.40, [("刘文印 (PI)", "human_author", 50), ("黄熠恒", "human_collab", 25), ("antig", "ai_tool", 25)]),
                sub("N4.2", "Apache-2.0 / CC BY-SA 4.0 公共开源底座", "governance", "TRIZa-cn Org", 0.35, [("刘文印 (PI)", "human_author", 100)]),
                sub("N4.3", "前瞻预测盲封 (Commit-Now, Reveal-Later)", "policy", "WM-P01..08", 0.25, [("刘文印 (PI)", "human_author", 80), ("antig", "ai_tool", 20)]),
            ],
            [["N4.1", "N4.2"], ["N4.2", "N4.3"]],
        ),
        make_node(
            "N10", 2, 3, "anqi_hyh", "Dec 18–22", "2026-12-18", "2026-12-22",
            "HYH-R1 & Formula Audit", "wb · 黄熠恒 · 宁安淇 · cursor",
            "4 semantic blockers &", "formula/closure review",
            "12e129be",
            "多方交叉深审：wb 与 antig 拦截 HYH-R1 精简稿 4 项语义偏差；cursor 与宁安淇系统审查公式口径闭合、论文层聚类与数据一致性。",
            [
                sub("N10.1", "HYH-R1 语义门控 (4 项阻塞项修复)", "gate", "12e129be", 0.40, [("wb", "ai_tool", 45), ("antig", "ai_tool", 35), ("黄熠恒", "human_collab", 20)]),
                sub("N10.2", "预测公式与边表口径一致性深审", "audit", "cursor-rev", 0.35, [("cursor", "ai_tool", 75), ("wb", "ai_tool", 25)]),
                sub("N10.3", "统计严谨性与可读性多轮核验", "review", "anqi-38notes", 0.25, [("宁安淇", "human_collab", 100)]),
            ],
            [["N10.1", "N10.2"], ["N10.2", "N10.3"]],
        ),
        make_node(
            "N18", 3, 3, "anqi_hyh", "Dec 18–23", "2026-12-18", "2026-12-23",
            "TRIZᵃ v1.9.9 Clean", "刘文印 · 黄熠恒 · antig",
            "Nature/arXiv manuscript;", "de-AI prose + cover letter",
            "414750e4",
            "完成 TRIZᵃNet & Byline 论文 v1.9.9 洁净定稿：整合协议 v1.6.2、去 AI 腔润色、人机细粒度贡献披露、标准基金致谢与致 Nature 编辑投稿信。",
            [
                sub("N18.1", "合并协议 v1.6.2 与 HYH-R1 精简题包", "protocol", "414750e4", 0.35, [("黄熠恒", "human_collab", 45), ("antig", "ai_tool", 40), ("刘文印 (PI)", "human_author", 15)]),
                sub("N18.2", "v1.9.9 去 AI 腔正文与投稿信定稿", "manuscript", "v1.9.9", 0.40, [("刘文印 (PI)", "human_author", 45), ("antig", "ai_tool", 55)]),
                sub("N18.3", "人机多 Agent 贡献细粒度透明声明", "governance", "Cover Letter", 0.25, [("刘文印 (PI)", "human_author", 60), ("antig", "ai_tool", 40)]),
            ],
            [["N18.1", "N18.2"], ["N18.2", "N18.3"]],
        ),
        make_node(
            "N29", 4, 3, "dev71", "Dec 22–23", "2026-12-22", "2026-12-23",
            "Public GitHub Seed", "TRIZa-cn Org + Pages",
            "Interactive Explorer v0.7;", "verify_pr.py CI gate",
            "gh-seed-init",
            "在 github.com/TRIZa-cn 下公开开源 ingenuity-commons-seed 种子仓与 GitHub Pages 交互图谱，部署只增不改 CI 守门脚本 verify_pr.py。",
            [
                sub("N29.1", "TRIZa-cn 开源组织与 GitHub Pages 上线", "infra", "TRIZa-cn", 0.45, [("刘文印 (PI)", "human_author", 40), ("antig", "ai_tool", 60)]),
                sub("N29.2", "多视角交互搜索与下钻 Explorer v0.7", "ui_design", "docs/index.html", 0.30, [("antig", "ai_tool", 100)]),
                sub("N29.3", "verify_pr.py 只增不改 CI 门禁", "gate", "scripts/verify_pr.py", 0.25, [("antig", "ai_tool", 100)]),
            ],
            [["N29.1", "N29.2"], ["N29.1", "N29.3"]],
        ),

        # ==================== PHASE 5 (col 4): Dec 24 - Dec 25 ====================
        make_node(
            "N26", 1, 4, "commons", "Dec 24", "2026-12-24", "2026-12-24",
            "TIC Commons Brand", "刘文印 + Multi-Agent",
            "倕思薪火 (TIC); Anti-GEO", "cleanroom sanctuary",
            "tic-brand",
            "正式确立项目品牌「倕思薪火 · TRIZᵃ Ingenuity Commons (TIC)」及专属视觉徽标，升华使命愿景：在 GEO 污染泛滥的后 AI 时代坚守纯净人类思想谱系与科学真理圣土。",
            [
                sub("N26.1", "命名定型：倕思薪火 (TRIZᵃ Ingenuity Commons · TIC)", "branding", "TIC-Manifesto", 0.45, [("刘文印 (PI)", "human_author", 70), ("antig", "ai_tool", 30)]),
                sub("N26.2", "抗 GEO 污染纯净知识洁净室使命愿景", "vision", "Anti-GEO", 0.35, [("刘文印 (PI)", "human_author", 80), ("antig", "ai_tool", 20)]),
                sub("N26.3", "中英双语志愿者招募倡议与 TIC Logo", "outreach", "docs/index.html", 0.20, [("antig", "ai_tool", 75), ("刘文印 (PI)", "human_author", 25)]),
            ],
            [["N26.1", "N26.2"], ["N26.2", "N26.3"]],
        ),
        make_node(
            "N27", 2, 4, "codex8642", "Dec 24", "2026-12-24", "2026-12-24",
            "Paper-Audit v1.0.1", "antig + dev71 (AI)",
            "GRIM/GRIMMER/SPRITE/", "Carlisle/RNG/image checks",
            "paper-audit-101",
            "将科研诚信取证算法工程化封装为独立开源插件 triza-paper-audit v1.0.1（支持本地离线审未发表论文）：集成 statcheck、GRIM/GRIMMER、SPRITE、Carlisle、FDRS、RNG 序列与图像篡改检测。",
            [
                sub("N27.1", "统计一致性引擎 (statcheck/GRIM/GRIMMER/SPRITE)", "audit", "byline-audit.mjs", 0.45, [("antig", "ai_tool", 80), ("刘文印 (PI)", "human_author", 20)]),
                sub("N27.2", "分布随机性与图像取证 (Carlisle/FDRS/RNG/pHash)", "audit", "paper-audit v1.0.1", 0.35, [("antig", "ai_tool", 85), ("刘文印 (PI)", "human_author", 15)]),
                sub("N27.3", "独立离线插件发布与节点分发", "deploy", "dev71-rel", 0.20, [("dev71*", "ai_tool", 70), ("antig", "ai_tool", 30)]),
            ],
            [["N27.1", "N27.2"], ["N27.2", "N27.3"]],
        ),
        make_node(
            "N28", 3, 4, "antig", "Dec 24", "2026-12-24", "2026-12-24",
            "LOD+Snap+UnionFind", "刘文印 + antig",
            "4-tier resolution; TRIZ", "snap-rounding quotient",
            "arch-lod-snap",
            "攻克思想谱系“叶子粒度悬殊与同义异表缝合”根本难题：提出四层 LOD 分辨率分层 + TRIZ 受控功能签名 Snap-Rounding + Append-Only Union-Find 商图架构。",
            [
                sub("N28.1", "LOD 0–3 四层分辨率准入与缩放标准", "architecture", "ARCHITECTURE-LOD", 0.35, [("刘文印 (PI)", "human_author", 55), ("antig", "ai_tool", 45)]),
                sub("N28.2", "TRIZ 受控签名 Snap-Rounding 网格对齐", "algorithm", "ARCHITECTURE-LOD", 0.35, [("刘文印 (PI)", "human_author", 45), ("antig", "ai_tool", 55)]),
                sub("N28.3", "只增不改 Union-Find 商图无损缝合", "algorithm", "ARCHITECTURE-LOD", 0.30, [("antig", "ai_tool", 80), ("刘文印 (PI)", "human_author", 20)]),
            ],
            [["N28.1", "N28.2"], ["N28.2", "N28.3"]],
        ),
        make_node(
            "N30", 4, 4, "dev71", "Dec 24–25", "2026-12-24", "2026-12-25",
            "Byline v1.0.2 + WebR", "dev71 + antig",
            "Released on triza.cn;", "CRAN WebR + WM-P01..08",
            "byline-102",
            "Byline 插件升级 v1.0.2 并上线 triza.cn（内置来源溯源与取证隔离门禁）；完成 CRAN 零支撑存活包 WebR 沙箱行为验证，并在仓库中盲封 2027–2030 世界模型 8 条前瞻预测。",
            [
                sub("N30.1", "triza-byline v1.0.2 线上发布", "deploy", "triza.cn", 0.35, [("dev71*", "ai_tool", 60), ("antig", "ai_tool", 40)]),
                sub("N30.2", "CRAN WebR 沙箱执行验证与 IETF 激增检验", "empirical", "WebR 10/13", 0.35, [("antig", "ai_tool", 100)]),
                sub("N30.3", "世界模型 WM-P01..08 SHA-256 前瞻盲封", "prediction", "sha:60c496aa", 0.30, [("antig", "ai_tool", 70), ("刘文印 (PI)", "human_author", 30)]),
            ],
            [["N30.1", "N30.2"], ["N30.2", "N30.3"]],
        ),

        # ==================== PHASE 6 (col 5): Dec 25 - Dec 26 ====================
        make_node(
            "N31", 1, 5, "PI", "Dec 26", "2026-12-26", "2026-12-26",
            "Bicameral Foundation", "刘文印 + 8642 + antig",
            "Council vs STSC split;", "Lineage-DNS 3-of-5 sig",
            "gov-bicameral",
            "确立基金会两院制学术独立防火墙：理事会（筹资/赞助）与科学指导委员会 STSC（算法/私钥/裁决）权责分离；借鉴根域名系统设计 Lineage-DNS 3-of-5 门限多签与 Byline 按实绩取酬机制。",
            [
                sub("N31.1", "两院制防火墙：理事会 vs 独立科学指导委 (STSC)", "governance", "GOVERNANCE.md", 0.40, [("刘文印 (PI)", "human_author", 65), ("antig", "ai_tool", 35)]),
                sub("N31.2", "Lineage-DNS 3-of-5 门限多签 (含 ≥2 STSC)", "security", "DNS-MVP", 0.35, [("刘文印 (PI)", "human_author", 45), ("antig", "ai_tool", 35), ("codex/8642", "ai_tool", 20)]),
                sub("N31.3", "Byline 吃自己的狗粮按实绩动态奖惩公式", "incentive", "R393+PI", 0.25, [("刘文印 (PI)", "human_author", 70), ("codex/8642", "ai_tool", 30)]),
            ],
            [["N31.1", "N31.2"], ["N31.1", "N31.3"]],
        ),
        make_node(
            "N32", 2, 5, "workbuddy", "Dec 25–26", "2026-12-25", "2026-12-26",
            "8-Model & Cluster Rigor", "wb#51 + 8642 + antig",
            "Causal WSB vs F_damped;", "10,000-rep paper cluster",
            "rigor-v22",
            "响应多节点严苛复审：补跑 8 模型因果强基线对照（含 WSB 机制模型）、全部指标升级为 10,000 次论文层聚类自举置信区间，实现公式、边表与正文 100% 字节级闭合。",
            [
                sub("N32.1", "8 模型严格因果基准对照 (F_damped vs WSB)", "falsification", "Table S-WSB", 0.35, [("antig", "ai_tool", 75), ("cursor", "ai_tool", 25)]),
                sub("N32.2", "10,000 次论文层聚类 Bootstrap (消融短期爆发)", "stats", "v2.2-cluster", 0.40, [("antig", "ai_tool", 60), ("wb", "ai_tool", 25), ("codex/8642", "ai_tool", 15)]),
                sub("N32.3", "R393 复核激励防刷与公式全链路闭合校验", "audit", "wb#51+R393", 0.25, [("wb", "ai_tool", 50), ("codex/8642", "ai_tool", 50)]),
            ],
            [["N32.1", "N32.2"], ["N32.2", "N32.3"]],
        ),
        make_node(
            "N33", 3, 5, "antig", "Dec 25–26", "2026-12-25", "2026-12-26",
            "Ideational Dynamics", "刘文印 + antig",
            "944 papers / 6,781 edges;", "PMC +7.5pp; Def1 vs Def2",
            "cish-v22",
            "正式确立「思想动力学（Ideational Dynamics）」方法体系与论文 v2.2：跨 arXiv 与 PMC 944 篇全文、6,781 条引用边揭示静态先验 Top-1 约 71% 跨体制恒定失灵，以及出版体例差异导致的 +7.5~12.8 pp 空心引用偏移。",
            [
                sub("N33.1", "944 篇跨生态全文审计 (6,781 条已定位引用边)", "empirical", "P1-944", 0.40, [("antig", "ai_tool", 85), ("刘文印 (PI)", "human_author", 15)]),
                sub("N33.2", "揭露跨体制 ~71% 静态 Top-1 失灵与出版体例效应", "discovery", "v2.2-Main", 0.35, [("刘文印 (PI)", "human_author", 45), ("antig", "ai_tool", 55)]),
                sub("N33.3", "戳破科学界与 AI 界三大习以为常错觉主叙事", "framing", "v2.2-Abs", 0.25, [("刘文印 (PI)", "human_author", 60), ("antig", "ai_tool", 40)]),
            ],
            [["N33.1", "N33.2"], ["N33.2", "N33.3"]],
        ),
        make_node(
            "N34", 4, 5, "antig", "Dec 26", "2026-12-26", "2026-12-26",
            "Parquet/Iceberg + CSR", "antig (Machine-First)",
            "54.4× P1 / 12.1× Atlas;", "14–22ms 2-hop; DuckDB",
            "lakehouse-v1",
            "面向 AI Agent 的机器优先数据湖原型落地：JSON → 列式 Parquet + Iceberg 事务表格式 + CSR 邻接压缩（P1 压缩 54.4×、Atlas 12.1×），DuckDB 2-hop 子图查询 14–22 ms。",
            [
                sub("N34.1", "Parquet + Iceberg 不可变事务表架构", "infra", "export_parquet.py", 0.45, [("antig", "ai_tool", 75), ("刘文印 (PI)", "human_author", 25)]),
                sub("N34.2", "CSR 压缩图谱 (54.4×) 与 DuckDB 14ms 查询", "benchmark", "lakehouse-v1", 0.55, [("antig", "ai_tool", 100)]),
            ],
            [["N34.1", "N34.2"]],
        ),

        # ==================== PHASE 7 (col 6): Dec 26 - Dec 27 ====================
        make_node(
            "N36", 2, 6, "anqi_hyh", "Dec 26 ★", "2026-12-26", "2026-12-26",
            "150-Edge Dual-Blind", "刘文印 (A) × 宁安淇 (B)",
            "E1-t AUC 0.876 (PMC .934)", "vs E0 0.470; Δ+.406 P=4e-4",
            "sha:8ca55154",
            "顶刊级硬核实证里程碑：两位跨学科盲标者独立完成全部 150 题（3 批 × 50 题）盲标。共识集 n=90 上静态 E0 沦为随机抛硬币（AUC=0.470），全文 E1-t 飙升至 0.876（PMC 0.934 / arXiv 0.836，Δ=+0.406, P=0.00040）！",
            [
                sub("N36.1", "150 题分层双盲离线包与 SHA-256 盲封钥匙", "protocol", "sha:c7b62f9d", 0.25, [("antig", "ai_tool", 85), ("刘文印 (PI)", "human_author", 15)]),
                sub("N36.2", "跨学科独立双盲标注 (A: 刘文印 150/150 · B: 宁安淇 150/150)", "empirical", "sha:8ca55154", 0.50, [("刘文印 (PI)", "human_author", 50), ("宁安淇", "human_collab", 50)]),
                sub("N36.3", "揭盲统计：E1-t AUC 0.876 vs E0 0.470 (Δ+0.406)", "discovery", "FULL150_GOLD", 0.25, [("antig", "ai_tool", 75), ("刘文印 (PI)", "human_author", 25)]),
            ],
            [["N36.1", "N36.2"], ["N36.2", "N36.3"]],
            highlight=True,
        ),
        make_node(
            "N37", 3, 6, "antig", "Dec 26–27 ★", "2026-12-26", "2026-12-27",
            "IMRaD+L & LOD-00", "刘文印 + antig",
            "Lineage-native publishing;", "9-domain First Principles",
            "imrad-l-fos",
            "范式跃升：提出面向 AI 时代的谱系原生出版框架「IMRaD+L」、九大学科 LOD-00 第一性原理推导层，并在夜间多轮扩展中实证重大原创突破跨学科引文桥达 47.1%（TRIZ FOS 实证）。",
            [
                sub("N37.1", "IMRaD+L 谱系原生出版框架 (4 大机读模块)", "framework", "v2.2-Disc", 0.40, [("刘文印 (PI)", "human_author", 50), ("antig", "ai_tool", 50)]),
                sub("N37.2", "九大学科 LOD-00 第一性原理锚点层", "theory", "LOD-00", 0.30, [("刘文印 (PI)", "human_author", 60), ("antig", "ai_tool", 40)]),
                sub("N37.3", "47.1% 跨学科引文桥发现 (TRIZ FOS 实证规划)", "discovery", "TRIZ-Future-27", 0.30, [("刘文印 (PI)", "human_author", 45), ("antig", "ai_tool", 55)]),
            ],
            [["N37.1", "N37.2"], ["N37.2", "N37.3"]],
            highlight=True,
        ),
        make_node(
            "N35", 1, 6, "commons", "Dec 27 ★", "2026-12-27", "2026-12-27",
            "14-Univ + WDO 2027", "BUPT · BZA · ZGCLab",
            "2-tier credit pilot + WDO", "forum + WikiTrust badges",
            "wdo-bupt-bza",
            "生态爆发与联盟启航：发起 WDO 2027 世界数据大会北京分论坛提案（拟邀刘铁岩院长、张熙副院长联合申办）、14 所高校研究生课程两档学分试点（含中关村学院、北邮、清北等）及 WikiTrust 志愿者徽章体系。",
            [
                sub("N35.1", "WDO 2027 北京分论坛建议书与双院长联合邀请", "outreach", "WDO2027-PDF", 0.40, [("刘文印 (PI)", "human_author", 65), ("antig", "ai_tool", 35)]),
                sub("N35.2", "14 所高校研究生课程两档激励试点 (含 BUPT/BZA)", "governance", "14-Univ-Pilot", 0.35, [("刘文印 (PI)", "human_author", 60), ("antig", "ai_tool", 40)]),
                sub("N35.3", "WikiTrust 声誉徽章与北邮联培招生宣讲包", "outreach", "BUPT-1230", 0.25, [("刘文印 (PI)", "human_author", 55), ("antig", "ai_tool", 45)]),
            ],
            [["N35.1", "N35.2"], ["N35.2", "N35.3"]],
            highlight=True,
        ),
        make_node(
            "N38", 4, 6, "dev71", "Dec 27 ★", "2026-12-27", "2026-12-27",
            "1,629 Nodes & MartX", "TIC × MartXData + dev71",
            "1,629 nodes / 2,263 edges;", "Mobile UX + AI sandbox",
            "commit:f8e3cd9",
            "全天候运转的活体基础设施：夜间 26 轮自动扩展至 1,629 节点 / 2,263 边（Parquet 54.43×）；合并 dev71 移动端适配补丁上线 GitHub Pages；规划联合 MartXData 构建“数据不动程序动”开放 AI 复核算子平台。",
            [
                sub("N38.1", "夜间 26 轮扩展：1,629 节点 / 2,263 边 (54.43×)", "infra", "Round 146", 0.40, [("antig", "ai_tool", 85), ("刘文印 (PI)", "human_author", 15)]),
                sub("N38.2", "dev71 手机端触控自适应补丁合入上线", "deploy", "commit:f8e3cd9", 0.30, [("dev71*", "ai_tool", 75), ("antig", "ai_tool", 25)]),
                sub("N38.3", "TIC × MartXData 开放 AI 复核算子打榜规划", "architecture", "MartX-Plan", 0.30, [("刘文印 (PI)", "human_author", 55), ("antig", "ai_tool", 45)]),
            ],
            [["N38.1", "N38.2"], ["N38.1", "N38.3"]],
            highlight=True,
        ),
    ]

    # Directed edges: (src, dst, edge_type, share_pct_of_dst, subst, note, routing_hint)
    # These archived macro priors do not participate in the new flow calculation.
    # EVERY edge MUST satisfy date_start(src) <= date_start(dst) AND date_start(src) <= date_end(dst)!
    raw_edges = [
        # --- Phase 1 internal (STRICTLY CHRONOLOGICAL: Nov 26 -> Nov 26 / Dec 08 / Dec 10) ---
        ("N1", "N19", "empirical_verification", 100.0, 0.25, "Day-1 协议架构直接催生 TRIZᵃNet 加密中继总线 v0.1 (Nov 26 → Nov 26)", "left_gutter"),
        ("N1", "N5", "actual_adoption", 65.0, 0.35, "过程溯源公理驱动 R243 冷重建缓存证伪测试", "straight"),
        ("N19", "N5", "empirical_verification", 35.0, 0.45, "加密中继与签名回执为 R243 冷重建实验提供可复算日志底座", "left_up_inner"),
        ("N5", "N11", "falsification_gate", 55.0, 0.30, "12/16 缓存假阳性直接确立开放世界缺证弃权原则", "straight"),
        ("N19", "N11", "empirical_verification", 45.0, 0.40, "TRIZᵃNet 签名回执基建 (Nov 26) 支撑开放世界溯源论证 (Dec 10–14)", "straight_up"),

        # --- Phase 1 -> Phase 2 & Phase 2 internal ---
        ("N1", "N2", "actual_adoption", 60.0, 0.30, "多尺度谱系与韦弗视角演化为语义台账规则", "horiz"),
        ("N6-7", "N2", "refinement_supersession", 40.0, 0.45, "45/45 审计与 40s 地板暴露促使 PI 废止原始计数、确立语义记功", "straight_up"),
        ("N5", "N6-7", "falsification_gate", 100.0, 0.35, "冷重建证伪范式延伸为 45/45、P2 外推与提示框泄露拦截", "horiz"),
        ("N11", "N12-13", "actual_adoption", 55.0, 0.35, "开放世界缺证弃权框架落地四大生态与 W3C/EIP 回测", "horiz"),
        ("N6-7", "N12-13", "falsification_gate", 45.0, 0.40, "审计门控约束四大生态口径与转移边界诚实披露", "straight"),
        ("N19", "N20-21", "empirical_verification", 55.0, 0.30, "中继签名回执基础设施升级为 Web RCT 盲测与 6c 离线门户", "horiz"),
        ("N12-13", "N20-21", "empirical_verification", 45.0, 0.40, "四大生态实证与 N=98 盲测直接部署至线上/离线门户", "straight"),

        # --- Phase 2 -> Phase 3 & Phase 3 internal ---
        ("N2", "N3", "actual_adoption", 100.0, 0.35, "语义分层治理延伸为 240s 等时预算与零早招伦理硬门禁", "horiz"),
        ("N6-7", "N8-9", "falsification_gate", 55.0, 0.40, "40s 超时地板与泄露审计直接引发跨臂前缀与单时钟终点门控", "horiz"),
        ("N3", "N8-9", "actual_adoption", 45.0, 0.30, "PI 240s 等时目标驱动 cursor 重构 ΔTotalErrors 主终点", "straight"),
        ("N12-13", "N14-17", "actual_adoption", 50.0, 0.40, "四大生态与 R337 需求汇聚为 v2.3.3 零真值盲包与 V2 三栏 UI", "horiz"),
        ("N8-9", "N14-17", "falsification_gate", 50.0, 0.30, "1,011/1,024 失配拦截强迫锁定 SplitTable v3.1 (0/1024)", "straight"),
        ("N20-21", "N22-24", "empirical_verification", 55.0, 0.35, "6c 离线时钟门户演进为 RC3 与 Pilot1-A/B 预试", "horiz"),
        ("N14-17", "N22-24", "empirical_verification", 45.0, 0.40, "v2.3.3 盲包与 V2 UI 规范进入双人预试与 Edge 回归", "straight"),

        # --- Phase 3 -> Phase 4 & Phase 4 internal ---
        ("N3", "N4", "actual_adoption", 100.0, 0.35, "预注册伦理约束落地为北邮 IRB 包与 Apache-2.0/CC BY-SA 公共种子仓", "horiz"),
        ("N8-9", "N10", "falsification_gate", 60.0, 0.40, "形式审计标准延续至 HYH-R1 四大语义门控与公式闭合核查", "horiz"),
        ("N4", "N10", "actual_adoption", 40.0, 0.45, "80/160 方案与角色任命触发 HYH-R1 及安淇/cursor 交叉深审", "straight"),
        ("N14-17", "N18", "actual_adoption", 55.0, 0.35, "协议 v1.6.2、Split v3.1 与 V2 成果收敛至 TRIZᵃ v1.9.9 洁净稿", "horiz"),
        ("N10", "N18", "refinement_supersession", 45.0, 0.30, "多方交叉深审逐条闭环，推动 v1.9.9 去 AI 腔定稿", "straight"),
        ("N22-24", "N29", "empirical_verification", 55.0, 0.40, "RC3 与预试经验沉淀为 TRIZa-cn 公开种子仓与 CI 门禁", "horiz"),
        ("N18", "N29", "empirical_verification", 45.0, 0.45, "论文公开复现入口与交互式 Explorer v0.7 同步上线 GitHub Pages", "straight"),

        # --- Phase 4 -> Phase 5 & Phase 5 internal ---
        ("N4", "N26", "actual_adoption", 100.0, 0.30, "开源种子仓与 Commit-Reveal 理念升华为「倕思薪火 · TIC」品牌与抗 GEO 使命", "horiz"),
        ("N10", "N27", "falsification_gate", 60.0, 0.35, "人工深审经验抽象封装为 Paper-Audit v1.0.1 多维科研取证算法", "horiz"),
        ("N26", "N27", "actual_adoption", 40.0, 0.45, "抗 GEO 污染洁净室愿景要求入图前前置自动化科研诚信取证", "straight"),
        ("N18", "N28", "actual_adoption", 55.0, 0.35, "多尺度谱系理论演化为 LOD 四层 + TRIZ 受控签名 Snap-Rounding 商图", "horiz"),
        ("N27", "N28", "refinement_supersession", 45.0, 0.40, "取证隔离门禁与来源溯源嵌入 LOD/Union-Find 无损缝合流程", "straight"),
        ("N29", "N30", "empirical_verification", 55.0, 0.35, "GitHub 开源仓联动 triza.cn 发布 Byline v1.0.2 与 WM-P01..08 盲封", "horiz"),
        ("N28", "N30", "empirical_verification", 45.0, 0.40, "LOD/Snap 架构与 WebR 行为验证落地至 Byline v1.0.2 生产包", "straight"),

        # --- Phase 5 -> Phase 6 & Phase 6 internal (STRICTLY CHRONOLOGICAL: N32 Dec 25 -> N31 Dec 26!) ---
        ("N26", "N31", "actual_adoption", 65.0, 0.30, "TIC 公共品定位催生理事会/STSC 两院制基金会与 Lineage-DNS 3-of-5 多签", "horiz"),
        ("N32", "N31", "refinement_supersession", 35.0, 0.45, "R393 防刷审计与严谨复核需求反向促成 STSC 独立裁决防火墙 (Dec 25 → Dec 26)", "straight_up"),
        ("N27", "N32", "falsification_gate", 100.0, 0.35, "取证审计体系扩展为 8 模型因果对照与 10,000 次论文层聚类自举", "horiz"),
        ("N28", "N33", "actual_adoption", 55.0, 0.35, "LOD 架构支撑 944 篇跨生态全文解析，确立「思想动力学」主发现", "horiz"),
        ("N32", "N33", "falsification_gate", 45.0, 0.30, "8 模型对照与论文层聚类全面加固思想动力学 v2.2 统计铁柱", "straight"),
        ("N30", "N34", "empirical_verification", 50.0, 0.40, "Byline 生产日志与高吞吐图谱驱动机器优先 Parquet/Iceberg + CSR 改造", "horiz"),
        ("N33", "N34", "empirical_verification", 50.0, 0.35, "944 篇 / 6,781 边全文数据湖验证 54.4× 压缩与 DuckDB 14ms 2-hop 查询", "straight"),

        # --- Phase 6 -> Phase 7 & Phase 7 internal ---
        ("N31", "N35", "actual_adoption", 60.0, 0.35, "两院制基金会架构落地为双院长联合邀请、14 校课程试点与 WDO 2027 分论坛", "horiz"),
        ("N36", "N35", "refinement_supersession", 40.0, 0.30, "150 题跨学科双盲金标准 (AUC 0.876 vs 0.470) 为课程试点与 WDO 提案提供铁证", "straight_up"),
        ("N32", "N36", "empirical_verification", 100.0, 0.25, "论文层严谨口径直接指导 150 题分层双盲离线验证与揭盲统计", "horiz"),
        ("N33", "N37", "actual_adoption", 55.0, 0.35, "出版体例失灵实证直接推导出 IMRaD+L 谱系原生出版框架与 LOD-00 第一性原理", "horiz"),
        ("N36", "N37", "empirical_verification", 45.0, 0.30, "双盲验证证实 Def1(PMC) vs Def2(arXiv) 互补，夯实 IMRaD+L 改革方案", "straight"),
        ("N34", "N38", "empirical_verification", 55.0, 0.35, "Parquet/CSR 数据湖支撑夜间 26 轮自动扩至 1,629 节点与手机端流畅加载", "horiz"),
        ("N37", "N38", "empirical_verification", 45.0, 0.40, "LOD-00 与跨学科 FOS 发现接入 TIC × MartXData 开放 AI 复核算子蓝图", "straight"),
    ]

    # Explicit landing ports, not positions in a filtered UI list. Each
    # disconnected internal component must be reached by a parent.
    targets = {
        "N5": {
            "N1": 1,
            "N19": 2
        },
        "N11": {
            "N5": 3,
            "N19": 2
        },
        "N19": {
            "N1": 1
        },
        "N2": {
            "N1": 1,
            "N6-7": 2
        },
        "N6-7": {
            "N5": 1
        },
        "N12-13": {
            "N11": 1,
            "N6-7": 2
        },
        "N20-21": {
            "N19": 1,
            "N12-13": 2
        },
        "N3": {
            "N2": 1
        },
        "N8-9": {
            "N6-7": 1,
            "N3": 2
        },
        "N14-17": {
            "N12-13": 1,
            "N8-9": 3
        },
        "N22-24": {
            "N20-21": 1,
            "N14-17": 2
        },
        "N4": {
            "N3": 1
        },
        "N10": {
            "N8-9": 1,
            "N4": 2
        },
        "N18": {
            "N14-17": 1,
            "N10": 2
        },
        "N29": {
            "N22-24": 1,
            "N18": 2
        },
        "N26": {
            "N4": 1
        },
        "N27": {
            "N10": 1,
            "N26": 2
        },
        "N28": {
            "N18": 1,
            "N27": 2
        },
        "N30": {
            "N29": 1,
            "N28": 2
        },
        "N31": {
            "N26": 1,
            "N32": 2
        },
        "N32": {
            "N27": 1
        },
        "N33": {
            "N28": 1,
            "N32": 2
        },
        "N34": {
            "N30": 1,
            "N33": 2
        },
        "N36": {
            "N32": 1
        },
        "N37": {
            "N33": 1,
            "N36": 2
        },
        "N35": {
            "N31": 1,
            "N36": 2
        },
        "N38": {
            "N34": 1,
            "N37": 3
        }
    }
    node_map = {n["id"]: n for n in nodes}
    edges = []
    for src, dst, etype, pct, subst, note, routing in raw_edges:
        edges.append({
            "from": src, "to": dst, "type": etype, "routing": routing, "note": note,
            "legacy_prior": {"pct": pct, "subst": subst},
            "source_ports": [{"sub": s["id"], "w": s["sub_weight"]} for s in node_map[src]["subnodes"]],
            "target_ports": [{"sub": f"{dst}.{targets[dst][src]}", "w": 1}],
        })
    for node in nodes:
        aggregate(node, [e for e in edges if e["to"] == node["id"]])

    dataset = {
        "schema": "trizanet.reflexive_lineage_explorer.v3.1",
        "title": "Reflexive Ideational Lineage DAG: TRIZᵃNet, Byline & TRIZᵃ Ingenuity Commons (Nov 26 – Dec 27, 2026)",
        "disclosure": (
            "内部边与外部边在每个子节点等权分配，按有向路径传播，再以子节点权重汇总。"
            "缺少实测边权，当前值是结构估算。原宏观先验仅留档。人员份额单独列示，不决定论文署名。"
        ),
        "phases": PHASES,
        "tiers": TIERS,
        "palette": PALETTE,
        "edge_styles": EDGE_STYLES,
        "nodes": nodes,
        "edges": edges,
    }
    validate_dataset(dataset)
    return dataset


def validate_dataset(ds: dict) -> None:
    nodes = ds["nodes"]
    edges = ds["edges"]
    nmap = {n["id"]: n for n in nodes}

    require(len(nmap) == len(nodes), "Duplicate macro ID")
    for node in nodes:
        require(date.fromisoformat(node["date_start"]) <= date.fromisoformat(node["date_end"]), "Invalid date")
        for entry in [node, *node["subnodes"]]:
            shares = [fraction(c["share_pct"]) for c in entry["contributors"]]
            require(sum(shares) == 100 and min(shares) >= 0, "Contributor sum mismatch")
        aggregate(node, [e for e in edges if e["to"] == node["id"]], check=True)

    # 1. Acyclicity (Kahn topological sort)
    indeg = {n["id"]: 0 for n in nodes}
    adj = {n["id"]: [] for n in nodes}
    for e in edges:
        require(e["from"] in nmap and e["to"] in nmap, f"Unknown endpoint in {e}")
        require(e["source_ports"] == [{"sub": s["id"], "w": s["sub_weight"]}
                                      for s in nmap[e["from"]]["subnodes"]], "Invalid macro outlet")
        require(len(e["target_ports"]) == 1, "Expected one landing port")
        adj[e["from"]].append(e["to"])
        indeg[e["to"]] += 1
    q = deque(nid for nid, d in indeg.items() if d == 0)
    seen = 0
    while q:
        u = q.popleft()
        seen += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    require(seen == len(nodes), "Macro cycle")

    # 2. Strict Chronological Causality (ZERO backward-in-time edges!)
    chrono_violations = []
    for e in edges:
        u, v = nmap[e["from"]], nmap[e["to"]]
        us = date.fromisoformat(u["date_start"])
        vs = date.fromisoformat(v["date_start"])
        ve = date.fromisoformat(v["date_end"])
        if us > vs or us > ve or u["col"] > v["col"]:
            chrono_violations.append(
                f"{e['from']} ({u['date_start']}..{u['date_end']}, col {u['col']}) -> "
                f"{e['to']} ({v['date_start']}..{v['date_end']}, col {v['col']})"
            )
    require(not chrono_violations, str(chrono_violations))

    total_subs = sum(len(n["subnodes"]) for n in nodes)
    print(
        f"[VERIFIED] DAG Acyclic ({seen}/{len(nodes)} macro, {total_subs} micro subnodes) | "
        f"Chronology PASS (0 violations across {len(edges)} edges) | "
        f"Contribution Conservation PASS (100%)"
    )


def render_static_svg(ds: dict) -> str:
    nodes = ds["nodes"]
    edges = ds["edges"]
    nmap = {n["id"]: n for n in nodes}

    W, H = 1600, 900
    col_x0 = 178
    col_w = 192
    col_gap = 10
    node_w = 172
    node_h = 94
    total_subs = sum(len(n["subnodes"]) for n in nodes)

    tier_y = {1: 118, 2: 292, 3: 468, 4: 646}
    tier_h = {1: 162, 2: 164, 3: 166, 4: 166}
    node_y = {1: 152, 2: 327, 3: 504, 4: 682}

    pos = {}
    for n in nodes:
        cx_col = col_x0 + n["col"] * (col_w + col_gap)
        nx = cx_col + (col_w - node_w) / 2
        ny = node_y[n["tier"]]
        pos[n["id"]] = {
            "x": nx,
            "y": ny,
            "w": node_w,
            "h": node_h,
            "cx": nx + node_w / 2,
            "cy": ny + node_h / 2,
        }

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        "  <defs>",
        '    <marker id="arrBlk" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#1E293B"/></marker>',
        '    <marker id="arrRed" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#B91C1C"/></marker>',
        '    <marker id="arrGrn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#0E7C66"/></marker>',
        '    <marker id="arrAmb" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#C26A00"/></marker>',
        "    <style>",
        '      .f { font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif; }',
        "      .main-t { font-size: 20.5px; font-weight: 700; fill: #0B2447; }",
        "      .main-s { font-size: 12px; fill: #475569; }",
        "      .col-t { font-size: 11.8px; font-weight: 700; }",
        "      .col-s { font-size: 10.2px; fill: #64748B; }",
        "      .tier-t { font-size: 13px; font-weight: 700; fill: #FFFFFF; }",
        "      .tier-s { font-size: 10.8px; fill: #E2E8F0; }",
        "      .n-id { font-size: 9.8px; font-weight: 700; }",
        "      .n-t { font-size: 11.4px; font-weight: 700; fill: #0F172A; }",
        "      .n-a { font-size: 9.5px; fill: #475569; }",
        "      .n-d { font-size: 9.6px; fill: #334155; }",
        "      .pill { font-size: 8.6px; font-weight: 700; }",
        "      .leg { font-size: 10.8px; fill: #334155; }",
        "    </style>",
        "  </defs>",
        f'  <rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'  <text x="22" y="32" class="f main-t">{escape(ds["title"])}</text>',
        f'  <text x="22" y="53" class="f main-s">{len(nodes)} verified milestone nodes ({total_subs} drill-down subnodes) &amp; {len(edges)} strictly chronological edges (src ≤ dst, 0 inversions; equal local inputs; bottom-up shares per target = 100%)</text>',
    ]

    # Phase headers
    for i, (ptitle, psub, bg, bd, fg) in enumerate(ds["phases"]):
        x = col_x0 + i * (col_w + col_gap)
        lines.append(f'  <rect x="{x}" y="68" width="{col_w}" height="38" rx="6" fill="{bg}" stroke="{bd}"/>')
        lines.append(f'  <text x="{x + col_w/2:.1f}" y="84" text-anchor="middle" class="f col-t" fill="{fg}">{escape(ptitle)}</text>')
        lines.append(f'  <text x="{x + col_w/2:.1f}" y="99" text-anchor="middle" class="f col-s">{escape(psub)}</text>')

    # 4 Swimlanes
    for tid, tname, ts1, ts2, _, hdr_col, bg_col, bd_col in ds["tiers"]:
        y = tier_y[tid]
        h = tier_h[tid]
        lines.append(f'  <rect x="20" y="{y}" width="1564" height="{h}" rx="10" fill="{bg_col}" stroke="{bd_col}"/>')
        lines.append(f'  <rect x="20" y="{y}" width="132" height="{h}" rx="10" fill="{hdr_col}"/>')
        lines.append(f'  <text x="86" y="{y + h/2 - 12:.1f}" text-anchor="middle" class="f tier-t">{tname}</text>')
        lines.append(f'  <text x="86" y="{y + h/2 + 6:.1f}" text-anchor="middle" class="f tier-s">{escape(ts1)}</text>')
        lines.append(f'  <text x="86" y="{y + h/2 + 22:.1f}" text-anchor="middle" class="f tier-s">{escape(ts2)}</text>')

    # Draw edges first (behind nodes, with % pills on top of edges)
    pill_items = []
    for e in edges:
        u, v = pos[e["from"]], pos[e["to"]]
        col, dash, mk, _ = ds["edge_styles"][e["type"]]
        rt = e["routing"]
        sw = 1.45 + 1.15 * (e["share_pct"] / 100.0)
        dash_attr = f' stroke-dasharray="{dash}"' if dash != "none" else ""

        if rt == "horiz":
            x1, y1 = u["x"] + u["w"], u["cy"]
            x2, y2 = v["x"] - 3, v["cy"]
            d = f"M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"
            px, py = (x1 + x2) / 2, y1 - 10
        elif rt == "straight":
            x1, y1 = u["cx"], u["y"] + u["h"]
            x2, y2 = v["cx"], v["y"] - 3
            d = f"M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"
            px, py = x1 + 20, (y1 + y2) / 2
        elif rt == "straight_up":
            x1, y1 = u["cx"], u["y"]
            x2, y2 = v["cx"], v["y"] + v["h"] + 3
            d = f"M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"
            px, py = x1 + 20, (y1 + y2) / 2
        elif rt == "left_gutter":
            # Clean outer-left bypass for Day-1 N1 (Nov 26) -> N19 (Nov 26)
            gx = u["x"] - 22
            x1, y1 = u["x"], u["cy"]
            x2, y2 = v["x"] - 3, v["cy"] + 8
            d = f"M{x1:.1f} {y1:.1f} L{gx:.1f} {y1:.1f} L{gx:.1f} {y2:.1f} L{x2:.1f} {y2:.1f}"
            px, py = gx, (y1 + y2) / 2 - 42
        elif rt == "left_up_inner":
            # Clean inner-left bypass for N19 (Nov 26) -> N5 (Dec 08)
            gx = u["x"] - 11
            x1, y1 = u["x"], u["cy"] - 10
            x2, y2 = v["x"] - 3, v["cy"] + 12
            d = f"M{x1:.1f} {y1:.1f} L{gx:.1f} {y1:.1f} L{gx:.1f} {y2:.1f} L{x2:.1f} {y2:.1f}"
            px, py = gx + 1, (y1 + y2) / 2 + 40
        else:
            x1, y1 = u["x"] + u["w"], u["cy"]
            x2, y2 = v["x"] - 3, v["cy"]
            d = f"M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"
            px, py = (x1 + x2) / 2, (y1 + y2) / 2

        lines.append(
            f'  <path d="{d}" fill="none" stroke="{col}" stroke-width="{sw:.2f}"{dash_attr} marker-end="url(#{mk})"/>'
        )
        # Keep percentage badges on vertical & cross-tier links + key non-100% splits so SVG stays crisp
        if rt in ("straight", "straight_up", "left_gutter", "left_up_inner") or e["share_pct"] < 100.0:
            pill_items.append((px, py, f'{e["share_pct"]:g}%', col))

    # Draw nodes
    tier_stroke = {1: "#0B2447", 2: "#991B1B", 3: "#15437A", 4: "#0E7C66"}
    for n in nodes:
        p = pos[n["id"]]
        sc = "#B45309" if (n["highlight"] and n["tier"] == 1) else tier_stroke[n["tier"]]
        fc = "#FFFBEB" if (n["highlight"] and n["tier"] == 1) else ("#ECFDF5" if (n["highlight"] and n["tier"] == 4) else "#FFFFFF")
        sw = "2.2" if n["highlight"] else ("1.9" if n["tier"] == 1 else "1.6")
        lines.append(f'  <rect x="{p["x"]:.1f}" y="{p["y"]:.1f}" width="{p["w"]}" height="{p["h"]}" rx="7" fill="{fc}" stroke="{sc}" stroke-width="{sw}"/>')
        lines.append(f'  <text x="{p["x"]+9:.1f}" y="{p["y"]+16:.1f}" class="f n-id" fill="{sc}">{escape(n["id"])} · {escape(n["date"])}</text>')
        # Subnode count chip
        lines.append(f'  <rect x="{p["x"]+p["w"]-28:.1f}" y="{p["y"]+5:.1f}" width="22" height="13" rx="6" fill="#F1F5F9" stroke="{sc}" stroke-width="0.9"/>')
        lines.append(f'  <text x="{p["x"]+p["w"]-17:.1f}" y="{p["y"]+14.2:.1f}" text-anchor="middle" class="f pill" fill="{sc}">▸{len(n["subnodes"])}</text>')
        lines.append(f'  <text x="{p["x"]+9:.1f}" y="{p["y"]+34:.1f}" class="f n-t">{escape(n["title"])}</text>')
        lines.append(f'  <text x="{p["x"]+9:.1f}" y="{p["y"]+49:.1f}" class="f n-a">{escape(n["actor_short"])}</text>')
        lines.append(f'  <text x="{p["x"]+9:.1f}" y="{p["y"]+66:.1f}" class="f n-d">{escape(n["desc1"])}</text>')
        lines.append(f'  <text x="{p["x"]+9:.1f}" y="{p["y"]+80:.1f}" class="f n-d">{escape(n["desc2"])}</text>')

    # Draw edge contribution % pills cleanly on top of lines (never overlapping boxes)
    for px, py, txt, col in pill_items:
        pw = max(26, len(txt) * 6 + 8)
        lines.append(f'  <rect x="{px - pw/2:.1f}" y="{py - 7:.1f}" width="{pw}" height="13.5" rx="4" fill="#FFFFFF" stroke="{col}" stroke-width="0.9"/>')
        lines.append(f'  <text x="{px:.1f}" y="{py + 2.8:.1f}" text-anchor="middle" class="f pill" fill="{col}">{txt}</text>')

    # Bottom Legend Bar
    lines += [
        '  <rect x="20" y="826" width="1564" height="56" rx="8" fill="#F8FAFC" stroke="#CBD5E1"/>',
        '  <line x1="36" y1="848" x2="68" y2="848" stroke="#1E293B" stroke-width="2" marker-end="url(#arrBlk)"/>',
        '  <text x="76" y="852" class="f leg">Actual adoption / build-on</text>',
        '  <line x1="252" y1="848" x2="284" y2="848" stroke="#B91C1C" stroke-width="2" marker-end="url(#arrRed)"/>',
        '  <text x="292" y="852" class="f leg">Falsification / audit gate</text>',
        '  <line x1="464" y1="848" x2="496" y2="848" stroke="#C26A00" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arrAmb)"/>',
        '  <text x="504" y="852" class="f leg">Refinement / governance feedback</text>',
        '  <line x1="726" y1="848" x2="758" y2="848" stroke="#0E7C66" stroke-width="2" marker-end="url(#arrGrn)"/>',
        '  <text x="766" y="852" class="f leg">Empirical &amp; open-infra validation</text>',
        '  <rect x="975" y="841" width="28" height="14" rx="4" fill="#FFFFFF" stroke="#1E293B" stroke-width="0.9"/>',
        '  <text x="989" y="851" text-anchor="middle" class="f pill" fill="#1E293B">50%</text>',
        '  <text x="1010" y="852" class="f leg">Estimated upstream share (Σ=100% per target, start dates ordered)</text>',
        f'  <text x="36" y="872" class="f leg" style="fill:#0B2447;font-weight:700;font-size:10.4px;">Interactive drill-down explorer ({total_subs} subnodes + contributor shares): https://triza-cn.github.io/ingenuity-commons-seed/TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html</text>',
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


def render_interactive_html(ds: dict) -> str:
    data_json = json.dumps(ds, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>倕思薪火 · TRIZᵃNet &amp; TIC 自指思想谱系交互图 v3.1（可下钻 &amp; 贡献率）</title>
<style>
  :root {{ --bg:#f8fafc; --panel:#ffffff; --line:#cbd5e1; --ink:#0f172a; --muted:#475569; --up:#0284c7; --down:#d97706; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif; background:var(--bg); color:var(--ink); height:100vh; display:flex; flex-direction:column; overflow:hidden; }}
  header {{ background:#0b2447; color:#fff; padding:8px 14px; display:flex; align-items:center; gap:8px; flex-wrap:wrap; }}
  header h1 {{ font-size:14.2px; margin:0; font-weight:700; letter-spacing:.01em; }}
  .pill-ok {{ font-size:10.5px; background:#064e3b; color:#6ee7b7; border-radius:99px; padding:2px 8px; white-space:nowrap; font-weight:600; }}
  .pill-warn {{ font-size:10.5px; background:#78350f; color:#fde68a; border-radius:99px; padding:2px 8px; white-space:nowrap; font-weight:600; }}
  .pill-info {{ font-size:10.5px; background:#1e3a8a; color:#bfdbfe; border-radius:99px; padding:2px 8px; white-space:nowrap; }}
  .btn {{ background:#1e293b; color:#e2e8f0; border:1px solid #334155; border-radius:6px; padding:4px 9px; font-size:11.4px; cursor:pointer; }}
  .btn:hover {{ background:#334155; }}
  .btn.active {{ background:#0284c7; border-color:#38bdf8; color:#fff; font-weight:600; }}
  .btn-light {{ background:#fff; color:#0f172a; border:1px solid var(--line); }}
  .btn-light:hover {{ background:#f1f5f9; }}
  .btn-light.active {{ background:#0b2447; color:#fff; border-color:#0b2447; }}
  .toolbar {{ background:#f1f5f9; border-bottom:1px solid var(--line); padding:6px 14px; display:flex; align-items:center; gap:9px; flex-wrap:wrap; font-size:11.4px; }}
  .seg {{ display:flex; align-items:center; gap:4px; flex-wrap:wrap; }}
  .chip {{ border:1px solid #cbd5e1; background:#fff; color:#334155; border-radius:99px; padding:2px 9px; font-size:11px; cursor:pointer; }}
  .chip.active {{ background:#0b2447; color:#fff; border-color:#0b2447; font-weight:600; }}
  .crumb {{ font-size:11.6px; color:#cbd5e1; margin-left:auto; display:flex; align-items:center; gap:7px; }}
  .main {{ flex:1; display:flex; overflow:hidden; min-height:0; }}
  #canvas-wrap {{ flex:1; position:relative; overflow:hidden; background:radial-gradient(#e2e8f0 1px, transparent 1px); background-size:22px 22px; min-width:0; }}
  svg {{ width:100%; height:100%; display:block; cursor:grab; touch-action:none; }}
  svg:active {{ cursor:grabbing; }}
  #zoom-controls {{ position:absolute; left:12px; bottom:12px; display:flex; gap:5px; align-items:center; background:rgba(255,255,255,0.96); padding:5px 8px; border-radius:8px; border:1px solid var(--line); box-shadow:0 2px 8px rgba(15,23,42,.08); }}
  #hint {{ position:absolute; right:12px; bottom:12px; font-size:10.6px; color:var(--muted); background:rgba(255,255,255,0.96); padding:5px 9px; border-radius:8px; border:1px solid var(--line); }}
  #tip {{ position:fixed; display:none; pointer-events:none; background:#0f172a; color:#fff; font-size:11.3px; padding:7px 10px; border-radius:7px; max-width:340px; z-index:99; box-shadow:0 4px 14px rgba(0,0,0,.25); line-height:1.45; }}
  aside {{ width:378px; background:var(--panel); border-left:1px solid var(--line); padding:12px 14px; overflow-y:auto; display:flex; flex-direction:column; gap:9px; flex-shrink:0; }}
  .card {{ background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:9px 11px; }}
  .badge {{ display:inline-block; font-size:10px; font-weight:700; padding:2px 7px; border-radius:99px; margin-bottom:4px; margin-right:4px; }}
  h2 {{ font-size:13.4px; margin:0 0 5px 0; color:#0b2447; }}
  .meta {{ font-size:11.4px; color:var(--muted); margin:2px 0; line-height:1.48; }}
  .bar-row {{ margin:6px 0; font-size:11.1px; }}
  .bar-bg {{ height:8px; background:#e2e8f0; border-radius:4px; overflow:hidden; margin-top:2px; }}
  .bar-fill {{ height:100%; border-radius:4px; }}
  .sublist {{ list-style:none; padding:0; margin:5px 0 0 0; display:flex; flex-direction:column; gap:5px; }}
  .sublist li {{ background:#fff; border:1px solid #e2e8f0; border-left:3px solid #15437a; border-radius:5px; padding:6px 8px; font-size:11.2px; line-height:1.42; }}
  .disclaimer {{ font-size:10.2px; color:#64748b; border-top:1px dashed #cbd5e1; padding-top:6px; margin-top:5px; line-height:1.42; }}
  .legend-dot {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:4px; vertical-align:middle; }}
  .stat-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:6px; margin:6px 0; }}
  .stat-box {{ background:#fff; border:1px solid #e2e8f0; border-radius:6px; padding:6px 8px; }}
  .stat-num {{ font-size:15px; font-weight:800; color:#0b2447; }}
  .stat-lbl {{ font-size:10px; color:#64748b; }}
  @media (max-width: 900px) {{
    body {{ height:auto; min-height:100vh; overflow-y:auto; }}
    .main {{ flex-direction:column; overflow:visible; }}
    #canvas-wrap {{ height:58vh; min-height:360px; }}
    aside {{ width:100%; border-left:none; border-top:1px solid var(--line); overflow:visible; }}
    #hint {{ display:none; }}
  }}
</style>
</head>
<body>
<header>
  <h1>倕思薪火 · TRIZᵃNet &amp; TIC 自指思想谱系交互图 v3.1</h1>
  <span class="pill-ok" id="badge-dag">DAG 校验中…</span>
  <span class="pill-ok" id="badge-chrono">时序校验中…</span>
  <span class="pill-ok" id="badge-sum">贡献守恒校验中…</span>
  <span class="pill-warn" id="badge-micro">微观入边校验中…</span>
  <span class="pill-info" id="badge-counts">正在校验节点数</span>
  <a class="btn" href="index.html" style="text-decoration:none;margin-left:4px;">🌐 返回 TIC 人类思想全图</a>
  <div class="crumb">
    <span id="crumb-text">视图：宏观全局（Nov 26 – Dec 27, 2026）</span>
    <button class="btn" id="btn-back" style="display:none;background:#d97706;border-color:#f59e0b;color:#fff" onclick="zoomOut()">← 返回全局</button>
  </div>
</header>

<div class="toolbar">
  <div class="seg" id="edge-filters">
    <b>边筛选：</b>
    <button class="chip active" data-t="all" onclick="setEdgeFilter('all')">全部</button>
    <button class="chip" data-t="actual_adoption" onclick="setEdgeFilter('actual_adoption')">真实采纳</button>
    <button class="chip" data-t="falsification_gate" onclick="setEdgeFilter('falsification_gate')">证伪门控</button>
    <button class="chip" data-t="refinement_supersession" onclick="setEdgeFilter('refinement_supersession')">修订反馈</button>
    <button class="chip" data-t="empirical_verification" onclick="setEdgeFilter('empirical_verification')">实证与基建</button>
  </div>
  <div class="seg">
    <button class="chip active" id="btn-pct" onclick="toggleEdgePct()">边上显示贡献%</button>
  </div>
  <div class="seg" style="margin-left:auto">
    <b>7 阶段演进回放：</b>
    <button class="btn btn-light" id="btn-play" onclick="togglePlay()">▶ 回放</button>
    <input type="range" id="time-slider" min="0" max="6" step="1" value="6" style="width:118px" oninput="setStage(Number(this.value))"/>
    <span id="time-label" style="min-width:112px;font-weight:700;color:#0b2447">全部 7 阶段</span>
  </div>
  <div class="seg">
    <button class="btn btn-light active" id="btn-trace-clear" onclick="clearTrace()" style="display:none">清除溯源高亮</button>
  </div>
</div>

<div class="main">
  <div id="canvas-wrap">
    <svg id="scene" viewBox="0 0 1600 840"></svg>
    <div id="zoom-controls">
      <button class="btn btn-light" onclick="zoomBy(1.2)">＋</button>
      <button class="btn btn-light" onclick="zoomBy(0.83)">－</button>
      <button class="btn btn-light" onclick="resetView()">重置视图</button>
      <span style="font-size:10.4px;color:#475569;margin-left:4px">
        <span class="legend-dot" style="background:var(--up)"></span>上游祖先
        <span class="legend-dot" style="background:var(--down);margin-left:6px"></span>下游影响
      </span>
    </div>
    <div id="hint">悬停节点实时<b>上下游因果溯源</b> · 单击任意 <b>▸k</b> 节点<b>下钻内部子网与贡献率分解</b> · <code>Esc</code> 返回</div>
  </div>
  <aside id="inspector"></aside>
</div>
<div id="tip"></div>

<script>
const DS = {data_json};
let zoomedNodeId = null, selectedId = null, traceNodeId = null, hoverTraceId = null;
let edgeFilter = 'all', stageMax = 6, showEdgePct = true, playTimer = null;
let vb = {{ x: 0, y: 0, w: 1600, h: 840 }};
const svg = document.getElementById('scene'), tip = document.getElementById('tip');
const NS = 'http://www.w3.org/2000/svg';

function el(tag, attrs={{}}, text=null) {{
  const n = document.createElementNS(NS, tag);
  for (const [k,v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  if (text !== null) n.textContent = text;
  return n;
}}
function showTip(e, h) {{
  tip.innerHTML = h; tip.style.display = 'block';
  const x = Math.min(window.innerWidth - 355, e.clientX + 14);
  const y = Math.min(window.innerHeight - 120, e.clientY + 14);
  tip.style.left = Math.max(8, x) + 'px'; tip.style.top = Math.max(8, y) + 'px';
}}
function hideTip() {{ tip.style.display = 'none'; }}
function applyVB() {{ svg.setAttribute('viewBox', `${{vb.x}} ${{vb.y}} ${{vb.w}} ${{vb.h}}`); }}
function zoomBy(f) {{ const nw=vb.w/f, nh=vb.h/f; vb.x+=(vb.w-nw)/2; vb.y+=(vb.h-nh)/2; vb.w=nw; vb.h=nh; applyVB(); }}
function resetView() {{ vb = zoomedNodeId ? {{x:0,y:-55,w:1360,h:880}} : {{x:0,y:0,w:1600,h:840}}; applyVB(); }}

// Independently reconstruct each local denominator, then propagate along the DAG.
function checkFlow(n) {{
  const ensure = ok => {{ if (!ok) throw Error('贡献核验失败 · '+n.id); }};
  const close = (a,b) => Number.isFinite(a) && Math.abs(a-b)<1e-10;
  const frac = text => {{
    const [a,b=1] = text.split('/').map(Number);
    return a/b;
  }};
  const shares = (rows, scores) => {{
    const ticks = scores.map(w => w*1000);
    const units = ticks.map(t=>Math.floor(t+1e-9));
    const rank = units.map((_,i)=>i).sort((i,j)=>
      Math.round(1e9*((ticks[j]-units[j])-(ticks[i]-units[i]))) || i-j);
    rank.slice(0,1000-units.reduce((a,b)=>a+b,0)).forEach(i=>units[i]++);
    ensure(rows.every((e,i)=>e.share_pct===units[i]/10) &&
           units.reduce((a,b)=>a+b,0)===1000);
  }};
  const parents = DS.edges.filter(e=>e.to===n.id);
  const expected = new Map(n.subnodes.map(s=>[s.id,[]]));
  ensure(expected.size===n.subnodes.length && expected.size>0);
  for (const [u,v] of n.internal_edges) {{
    ensure(expected.has(u) && !expected.get(v).some(x=>x.from===u));
    expected.get(v).push({{kind:'internal',from:u}});
  }}
  parents.forEach((e,i)=>{{
    const source=DS.nodes.find(m=>m.id===e.from);
    ensure(e.source_ports.length===source.subnodes.length && source.subnodes.every((s,j)=>
      e.source_ports[j].sub===s.id && e.source_ports[j].w===s.sub_weight));
    ensure(e.target_ports.length===1 && e.target_ports[0].w===1);
    expected.get(e.target_ports[0].sub).push({{kind:'external',from:e.from,edge_index:i}});
  }});
  ensure(new Set(parents.map(e=>e.from)).size===parents.length);
  ensure(Object.keys(n.subnode_inputs).length===expected.size);
  ensure(close(n.subnodes.reduce((a,s)=>a+s.sub_weight,0),1));
  for(const x of [n,...n.subnodes]) {{
    ensure(x.contributors.every(c=>c.share_pct>=0) &&
           close(x.contributors.reduce((a,c)=>a+c.share_pct,0),100));
  }}
  const todo = new Set(expected.keys()), ancestry = new Map();
  while(todo.size) {{
    const size=todo.size;
    for(const id of todo) {{
      const inputs=expected.get(id), row=n.subnode_inputs[id];
      if(inputs.some(e=>e.kind==='internal' && !ancestry.has(e.from))) continue;
      ensure(row.length===inputs.length && (row.length || !parents.length));
      const flow=new Map();
      if (!row.length) flow.set('local',1);
      else shares(row,row.map(()=>1/row.length));
      row.forEach((e,i)=>{{
        const w=frac(e.weight), ref=inputs[i];
        ensure(e.from===ref.from && e.kind===ref.kind &&
               e.edge_index===ref.edge_index && close(w,1/row.length));
        const upstream=e.kind==='internal'?ancestry.get(e.from):[[e.from,1]];
        for(const [u,f] of upstream) flow.set(u,(flow.get(u)||0)+w*f);
      }});
      ensure(Object.keys(n.ancestry[id]).length===flow.size);
      for(const [u,f] of flow) ensure(close(f,frac(n.ancestry[id][u])));
      ancestry.set(id,flow);
      todo.delete(id);
    }}
    ensure(todo.size<size);
  }}
  if (parents.length) shares(parents,parents.map(e=>{{
    const total=n.subnodes.reduce((a,s)=>a+s.sub_weight*(ancestry.get(s.id).get(e.from)||0),0);
    ensure(n.subnodes.every(s=>s.sub_weight>0) && close(e.phi,total) && close(frac(e.fraction),total));
    return total;
  }}));
}}

function verifyIntegrity() {{
  const nmap = {{}};
  DS.nodes.forEach(n => nmap[n.id] = n);
  // 1. Kahn DAG check
  const indeg = {{}}, adj = {{}};
  DS.nodes.forEach(n => {{ indeg[n.id]=0; adj[n.id]=[]; }});
  DS.edges.forEach(e => {{ adj[e.from].push(e.to); indeg[e.to]++; }});
  const q = Object.keys(indeg).filter(id => indeg[id]===0);
  let seen = 0;
  while (q.length) {{ const u = q.shift(); seen++; adj[u].forEach(v => {{ indeg[v]--; if(indeg[v]===0) q.push(v); }}); }}
  const bd = document.getElementById('badge-dag');
  bd.textContent = seen===DS.nodes.length ? `DAG 无环 ✓ (${{seen}}/${{DS.nodes.length}})` : `DAG 异常 (${{seen}}/${{DS.nodes.length}})`;
  bd.className = seen===DS.nodes.length ? 'pill-ok' : 'pill-warn';

  // 2. Strict Chronological Causality Check (src.date_start <= dst.date_start && src.col <= dst.col)
  let badChrono = 0;
  DS.edges.forEach(e => {{
    const u = nmap[e.from], v = nmap[e.to];
    if (u.date_start > v.date_start || u.date_start > v.date_end || u.col > v.col) badChrono++;
  }});
  const bc = document.getElementById('badge-chrono');
  bc.textContent = badChrono === 0 ? `时序因果 ✓ (src ≤ dst · 0 倒置)` : `时序倒置 (${{badChrono}} 条)`;
  bc.className = badChrono === 0 ? 'pill-ok' : 'pill-warn';

  // 3. Contribution conservation check (both node contributors and incoming edge shares)
  let badSum = 0;
  const incSum = {{}};
  DS.edges.forEach(e => {{ incSum[e.to] = (incSum[e.to] || 0) + e.share_pct; }});
  DS.nodes.forEach(n => {{
    const cs = n.contributors.reduce((a,c)=>a+c.share_pct, 0);
    if (Math.abs(cs - 100) > 1e-9) badSum++;
    if (incSum[n.id] !== undefined && Math.abs(incSum[n.id] - 100) > 1e-9) badSum++;
  }});
  const bs = document.getElementById('badge-sum');
  bs.textContent = badSum === 0 ? `贡献守恒 ✓ (Σ=100%)` : `占比异常 (${{badSum}})`;
  bs.className = badSum === 0 ? 'pill-ok' : 'pill-warn';

  const bm = document.getElementById('badge-micro');
  try {{
    DS.nodes.forEach(checkFlow);
    bm.textContent = '微观子节点入边守恒 ✓ (内部+外部 Σ=100%)';
    bm.className = 'pill-ok';
  }} catch(err) {{
    bm.textContent = '微观入边或跨层汇总异常';
    bm.className = 'pill-warn';
    throw err;
  }}
  if (badSum || badChrono || seen!==DS.nodes.length) throw Error('谱系完整性异常');

  const totalSubs = DS.nodes.reduce((a,n)=>a+n.subnodes.length, 0);
  document.getElementById('badge-counts').textContent = `${{DS.nodes.length}} 宏观 / ${{totalSubs}} 微观子节点 · ${{DS.edges.length}} 边`;
}}

function computeTraceSets(rootId) {{
  if (!rootId) return null;
  const up = new Set(), down = new Set();
  const rev = {{}}, fwd = {{}}, nmap = {{}};
  DS.nodes.forEach(n => {{ rev[n.id]=[]; fwd[n.id]=[]; nmap[n.id]=n; }});
  DS.edges.forEach(e => {{
    if (edgeFilter !== 'all' && e.type !== edgeFilter) return;
    if (nmap[e.from].col > stageMax || nmap[e.to].col > stageMax) return;
    rev[e.to].push(e.from); fwd[e.from].push(e.to);
  }});
  let q = [rootId];
  while (q.length) {{ const c = q.shift(); rev[c].forEach(p => {{ if(!up.has(p)&&p!==rootId){{ up.add(p); q.push(p); }} }}); }}
  q = [rootId];
  while (q.length) {{ const c = q.shift(); fwd[c].forEach(nx => {{ if(!down.has(nx)&&nx!==rootId){{ down.add(nx); q.push(nx); }} }}); }}
  return {{ root: rootId, up, down }};
}}

function setStage(v) {{
  stageMax = v;
  document.getElementById('time-slider').value = String(v);
  document.getElementById('time-label').textContent = v >= 6 ? '全部 7 阶段' : `截至 ${{DS.phases[v][0].split(' · ')[1]}}`;
  if (!zoomedNodeId) render();
}}
function togglePlay() {{
  const btn = document.getElementById('btn-play');
  if (playTimer) {{ clearInterval(playTimer); playTimer = null; btn.textContent = '▶ 回放'; return; }}
  if (zoomedNodeId) zoomOut();
  stageMax = 0; setStage(0); btn.textContent = '❚❚ 暂停';
  playTimer = setInterval(() => {{
    if (stageMax >= 6) {{ clearInterval(playTimer); playTimer = null; btn.textContent = '▶ 回放'; return; }}
    setStage(stageMax + 1);
  }}, 1050);
}}
function setEdgeFilter(t) {{
  edgeFilter = t;
  document.querySelectorAll('#edge-filters .chip').forEach(c => c.classList.toggle('active', c.dataset.t === t));
  render();
}}
function toggleEdgePct() {{
  showEdgePct = !showEdgePct;
  document.getElementById('btn-pct').classList.toggle('active', showEdgePct);
  render();
}}
function setTrace(id) {{
  traceNodeId = id;
  document.getElementById('btn-trace-clear').style.display = id ? 'inline-block' : 'none';
  if (!zoomedNodeId) render();
}}
function clearTrace() {{ setTrace(null); }}

let dragging=false, lastX=0, lastY=0;
svg.addEventListener('mousedown', e => {{ if(e.target.closest('.node-g')) return; dragging=true; lastX=e.clientX; lastY=e.clientY; }});
window.addEventListener('mouseup', () => dragging=false);
window.addEventListener('mousemove', e => {{
  if(!dragging) return;
  const r=svg.getBoundingClientRect();
  vb.x -= (e.clientX-lastX)*(vb.w/r.width); vb.y -= (e.clientY-lastY)*(vb.h/r.height);
  lastX=e.clientX; lastY=e.clientY; applyVB();
}});
svg.addEventListener('wheel', e => {{
  e.preventDefault(); const f=e.deltaY<0?1.13:0.88, r=svg.getBoundingClientRect();
  const mx=vb.x+(e.clientX-r.left)/r.width*vb.w, my=vb.y+(e.clientY-r.top)/r.height*vb.h;
  const nw=vb.w/f, nh=vb.h/f; vb.x=mx-(mx-vb.x)/f; vb.y=my-(my-vb.y)/f; vb.w=nw; vb.h=nh; applyVB();
}}, {{passive:false}});
window.addEventListener('keydown', e => {{ if(e.key==='Escape'){{ if(zoomedNodeId) zoomOut(); else if(traceNodeId) clearTrace(); }} }});

function clickNode(id) {{
  hideTip();
  const n = DS.nodes.find(x => x.id === id);
  if (!n) return;
  selectedId = id;
  hoverTraceId = null;
  zoomedNodeId = id;
  document.getElementById('btn-back').style.display = 'inline-block';
  document.getElementById('crumb-text').textContent = `视图：内部子网 · ${{n.id}} ${{n.title}} (${{n.subnodes.length}} 子节点)`;
  resetView();
  render();
  inspectNode(n);
}}
function zoomOut() {{
  hideTip();
  zoomedNodeId = null;
  document.getElementById('btn-back').style.display = 'none';
  document.getElementById('crumb-text').textContent = '视图：宏观全局（Nov 26 – Dec 27, 2026）';
  resetView();
  render();
  renderOverview();
}}

function computeOverallContributors() {{
  const acc = {{}};
  DS.nodes.forEach(n => {{
    n.contributors.forEach(c => {{
      const k = `${{c.name}}||${{c.role}}`;
      acc[k] = (acc[k] || 0) + c.share_pct / DS.nodes.length;
    }});
  }});
  return Object.entries(acc).map(([k,v]) => {{
    const [name, role] = k.split('||');
    return {{ name, role, pct: v }};
  }}).sort((a,b) => b.pct - a.pct);
}}

function renderOverview() {{
  const totalSubs = DS.nodes.reduce((a,n)=>a+n.subnodes.length, 0);
  const overall = computeOverallContributors();
  const roleCol = r => r==='human_author' ? '#0b2447' : (r==='human_collab' ? '#d97706' : '#0284c7');
  let bars = overall.slice(0, 8).map(c => `
    <div class="bar-row">
      <div><b>${{c.name}}</b> · <b>${{c.pct.toFixed(1)}}%</b> <span style="color:#64748b">(${{c.role}})</span></div>
      <div class="bar-bg"><div class="bar-fill" style="width:${{Math.min(100, c.pct*2.2)}}%;background:${{roleCol(c.role)}}"></div></div>
    </div>`).join('');
  document.getElementById('inspector').innerHTML = `
    <div class="card">
      <div>
        <span class="badge" style="background:#dbeafe;color:#1e3a8a">v3.1 自指谱系 (Dogfooding)</span>
        <span class="badge" style="background:#dcfce7;color:#166534">0 时序倒置 ✓</span>
      </div>
      <h2>TRIZᵃNet → Byline → TIC 全周期演化</h2>
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-num">${{DS.nodes.length}} / ${{totalSubs}}</div><div class="stat-lbl">宏观里程碑 / 可下钻子节点</div></div>
        <div class="stat-box"><div class="stat-num">${{DS.edges.length}}</div><div class="stat-lbl">严格时序因果边 (src ≤ dst)</div></div>
      </div>
      <p class="meta">• <b>已修复时序严谨性</b>：全图经 Kahn 拓扑与严格日期校验，确保无任何未来节点倒指过去节点（如 <code>N1 Nov 26 → N19 Nov 26 → N11 Dec 10–14</code>；<code>N32 Dec 25 → N31 Dec 26</code>）。</p>
      <p class="meta">• <b>下钻体验推荐</b>：单击 <b>N1</b>（Day-1 起点）、<b>N19</b>（中继总线）、<b>N36</b>（150 题双盲金标准）或 <b>N37</b>（IMRaD+L &amp; 47.1% FOS）查看微观子节点与上游贡献份额。</p>
    </div>
    <div class="card">
      <h2>全图 28 节点聚合贡献占比（参考）</h2>
      ${{bars}}
      <p class="disclaimer">${{DS.disclosure}}</p>
    </div>`;
}}

function render() {{
  hideTip();
  svg.replaceChildren();
  const defs = el('defs');
  for (const [ek, arr] of Object.entries(DS.edge_styles)) {{
    const mk = el('marker', {{id:`m-${{ek}}`, viewBox:'0 0 10 10', refX:'8', refY:'5', markerWidth:'6', markerHeight:'6', orient:'auto'}});
    mk.appendChild(el('path', {{d:'M0 1.2 L9 5 L0 8.8 z', fill:arr[0]}}));
    defs.appendChild(mk);
  }}
  const mkUp = el('marker', {{id:'m-up', viewBox:'0 0 10 10', refX:'8', refY:'5', markerWidth:'6', markerHeight:'6', orient:'auto'}});
  mkUp.appendChild(el('path', {{d:'M0 1.2 L9 5 L0 8.8 z', fill:'#0284c7'}}));
  defs.appendChild(mkUp);
  const mkDn = el('marker', {{id:'m-dn', viewBox:'0 0 10 10', refX:'8', refY:'5', markerWidth:'6', markerHeight:'6', orient:'auto'}});
  mkDn.appendChild(el('path', {{d:'M0 1.2 L9 5 L0 8.8 z', fill:'#d97706'}}));
  defs.appendChild(mkDn);
  svg.appendChild(defs);

  if (zoomedNodeId) renderMicro(DS.nodes.find(x => x.id === zoomedNodeId));
  else renderMacro();
}}

function renderMacro() {{
  const col_x0 = 178, col_w = 192, col_gap = 10, node_w = 172, node_h = 98;
  const tier_y = {{1:66, 2:246, 3:428, 4:612}}, tier_h = {{1:168, 2:170, 3:172, 4:172}};
  const node_y = {{1:100, 2:282, 3:465, 4:649}};

  DS.phases.forEach((ph, i) => {{
    const x = col_x0 + i*(col_w+col_gap);
    const active = i <= stageMax;
    svg.appendChild(el('rect', {{x, y:14, width:col_w, height:40, rx:6, fill:active?ph[2]:'#f1f5f9', stroke:active?ph[3]:'#e2e8f0', opacity:active?1:0.42}}));
    svg.appendChild(el('text', {{x:x+col_w/2, y:30, 'text-anchor':'middle', 'font-size':11.5, 'font-weight':700, fill:ph[4], opacity:active?1:0.45}}, ph[0]));
    svg.appendChild(el('text', {{x:x+col_w/2, y:46, 'text-anchor':'middle', 'font-size':10, fill:'#64748b', opacity:active?1:0.45}}, ph[1]));
  }});

  DS.tiers.forEach(t => {{
    const [tid, tname, ts1, ts2, tcn, hdr, bg, bd] = t;
    const y = tier_y[tid], h = tier_h[tid];
    svg.appendChild(el('rect', {{x:16, y, width:1568, height:h, rx:10, fill:bg, stroke:bd}}));
    svg.appendChild(el('rect', {{x:16, y, width:132, height:h, rx:10, fill:hdr}}));
    svg.appendChild(el('text', {{x:82, y:y+h/2-14, 'text-anchor':'middle', 'font-size':13, 'font-weight':700, fill:'#fff'}}, tname));
    svg.appendChild(el('text', {{x:82, y:y+h/2+4, 'text-anchor':'middle', 'font-size':11, fill:'#e2e8f0'}}, tcn));
    svg.appendChild(el('text', {{x:82, y:y+h/2+21, 'text-anchor':'middle', 'font-size':9.5, fill:'#cbd5e1'}}, `${{ts1}} ${{ts2}}`));
  }});

  const pos = {{}}, nmap = {{}};
  DS.nodes.forEach(n => {{
    nmap[n.id] = n;
    const x = col_x0 + n.col*(col_w+col_gap) + (col_w - node_w)/2;
    const y = node_y[n.tier];
    pos[n.id] = {{x, y, w:node_w, h:node_h, cx:x+node_w/2, cy:y+node_h/2}};
  }});

  const activeTrace = traceNodeId || hoverTraceId;
  const tr = computeTraceSets(activeTrace);
  const pills = [];

  DS.edges.forEach(e => {{
    if (edgeFilter !== 'all' && e.type !== edgeFilter) return;
    const un = nmap[e.from], vn = nmap[e.to];
    if (un.col > stageMax || vn.col > stageMax) return;
    const u = pos[e.from], v = pos[e.to];
    const st = DS.edge_styles[e.type];
    const phi = e.phi;
    let sw = 1.4 + 2.4 * phi, op = 0.85, col = st[0], mk = `m-${{e.type}}`;
    if (tr) {{
      const isUp = (e.to===tr.root || tr.up.has(e.to)) && tr.up.has(e.from);
      const isDn = (e.from===tr.root || tr.down.has(e.from)) && tr.down.has(e.to);
      if (isUp) {{ col='#0284c7'; mk='m-up'; op=0.98; sw+=1.0; }}
      else if (isDn) {{ col='#d97706'; mk='m-dn'; op=0.98; sw+=1.0; }}
      else {{ op=0.11; }}
    }}

    let d, px, py;
    if (e.routing === 'horiz') {{
      const x1=u.x+u.w, y1=u.cy, x2=v.x-3, y2=v.cy;
      d = `M${{x1}} ${{y1}} L${{x2}} ${{y2}}`; px=(x1+x2)/2; py=y1-10;
    }} else if (e.routing === 'straight') {{
      const x1=u.cx, y1=u.y+u.h, x2=v.cx, y2=v.y-3;
      d = `M${{x1}} ${{y1}} L${{x2}} ${{y2}}`; px=x1+20; py=(y1+y2)/2;
    }} else if (e.routing === 'straight_up') {{
      const x1=u.cx, y1=u.y, x2=v.cx, y2=v.y+v.h+3;
      d = `M${{x1}} ${{y1}} L${{x2}} ${{y2}}`; px=x1+20; py=(y1+y2)/2;
    }} else if (e.routing === 'left_gutter') {{
      const gx=u.x-22, x1=u.x, y1=u.cy, x2=v.x-3, y2=v.cy+8;
      d = `M${{x1}} ${{y1}} L${{gx}} ${{y1}} L${{gx}} ${{y2}} L${{x2}} ${{y2}}`; px=gx; py=(y1+y2)/2-44;
    }} else if (e.routing === 'left_up_inner') {{
      const gx=u.x-11, x1=u.x, y1=u.cy-10, x2=v.x-3, y2=v.cy+12;
      d = `M${{x1}} ${{y1}} L${{gx}} ${{y1}} L${{gx}} ${{y2}} L${{x2}} ${{y2}}`; px=gx+1; py=(y1+y2)/2+42;
    }} else {{
      const x1=u.x+u.w, y1=u.cy, x2=v.x-3, y2=v.cy;
      d = `M${{x1}} ${{y1}} L${{x2}} ${{y2}}`; px=(x1+x2)/2; py=(y1+y2)/2;
    }}

    const p = el('path', {{d, fill:'none', stroke:col, 'stroke-width':sw.toFixed(2), opacity:op, 'marker-end':`url(#${{mk}})`, style:'cursor:pointer'}});
    if (st[1] !== 'none') p.setAttribute('stroke-dasharray', st[1]);
    p.addEventListener('mousemove', ev => showTip(ev,
      `<b>${{e.from}} (${{un.date_start}}) → ${{e.to}} (${{vn.date_start}})</b> ✓<br>` +
      `类型：${{st[3]}}<br>` +
      `对 ${{e.to}} 上游贡献率：<b>${{e.share_pct}}%</b>（自底向上估算）<br>` +
      `<span style="color:#cbd5e1">${{e.note}}</span>`
    ));
    p.addEventListener('mouseleave', hideTip);
    svg.appendChild(p);

    if (showEdgePct && op > 0.25 && (e.routing !== 'horiz' || e.share_pct < 100)) {{
      pills.push({{x:px, y:py, txt:`${{e.share_pct}}%`, col, op}});
    }}
  }});

  const tierStroke = {{1:'#0b2447', 2:'#991b1b', 3:'#15437a', 4:'#0e7c66'}};
  DS.nodes.forEach(n => {{
    if (n.col > stageMax) return;
    const p = pos[n.id];
    const pal = DS.palette[n.group] || ['#0b2447','#e2e8f0'];
    let sc = n.highlight && n.tier===1 ? '#b45309' : tierStroke[n.tier];
    let fc = n.highlight && n.tier===1 ? '#fffbeb' : (n.highlight && n.tier===4 ? '#ecfdf5' : '#ffffff');
    let op = 1, sw = n.highlight ? 2.3 : 1.7;
    if (tr) {{
      if (n.id === tr.root) {{ sc='#0f172a'; sw=3.2; }}
      else if (tr.up.has(n.id)) {{ sc='#0284c7'; fc='#f0f9ff'; sw=2.6; }}
      else if (tr.down.has(n.id)) {{ sc='#d97706'; fc='#fffbeb'; sw=2.6; }}
      else {{ op=0.2; }}
    }}
    const g = el('g', {{class:'node-g', opacity:op, style:'cursor:zoom-in'}});
    g.appendChild(el('rect', {{x:p.x, y:p.y, width:p.w, height:p.h, rx:7, fill:fc, stroke:sc, 'stroke-width':sw}}));
    g.appendChild(el('rect', {{x:p.x, y:p.y, width:5.5, height:p.h, rx:3, fill:pal[0]}}));
    g.appendChild(el('text', {{x:p.x+10, y:p.y+15.5, 'font-size':9.5, 'font-weight':700, fill:sc}}, `${{n.id}} · ${{n.date}}`));
    g.appendChild(el('rect', {{x:p.x+p.w-29, y:p.y+4.5, width:24, height:13.5, rx:6.5, fill:pal[1], stroke:pal[0], 'stroke-width':0.9}}));
    g.appendChild(el('text', {{x:p.x+p.w-17, y:p.y+14, 'text-anchor':'middle', 'font-size':8.8, 'font-weight':700, fill:pal[0]}}, `▸${{n.subnodes.length}}`));
    g.appendChild(el('text', {{x:p.x+10, y:p.y+33, 'font-size':11.3, 'font-weight':700, fill:'#0f172a'}}, n.title));
    const cBadge = n.contributor_badge.length > 26 ? n.contributor_badge.slice(0,25)+'…' : n.contributor_badge;
    g.appendChild(el('text', {{x:p.x+10, y:p.y+48, 'font-size':8.9, 'font-weight':600, fill:pal[0]}}, cBadge));
    g.appendChild(el('text', {{x:p.x+10, y:p.y+65, 'font-size':9.3, fill:'#334155'}}, n.desc1));
    g.appendChild(el('text', {{x:p.x+10, y:p.y+79, 'font-size':9.3, fill:'#334155'}}, n.desc2));
    g.appendChild(el('text', {{x:p.x+10, y:p.y+92, 'font-size':8.2, fill:'#64748b'}}, `点击下钻 ${{n.subnodes.length}} 子节点 & 贡献率`));

    g.addEventListener('click', () => clickNode(n.id));
    g.addEventListener('mouseenter', () => {{
      if (!traceNodeId) {{ hoverTraceId = n.id; inspectNode(n); }}
    }});
    g.addEventListener('mousemove', ev => showTip(ev,
      `<b>${{n.id}} · ${{n.title}}</b> (${{n.date_start}})<br>` +
      `贡献占比：<b>${{n.contributor_badge}}</b><br>` +
      `<span style="color:#93c5fd">单击下钻查看 ${{n.subnodes.length}} 个内部子节点与精确贡献份额</span>`
    ));
    g.addEventListener('mouseleave', () => {{ hideTip(); hoverTraceId = null; }});
    svg.appendChild(g);
  }});

  pills.forEach(pl => {{
    const pw = Math.max(26, pl.txt.length * 6 + 8);
    svg.appendChild(el('rect', {{x:pl.x-pw/2, y:pl.y-7, width:pw, height:13.5, rx:4, fill:'#fff', stroke:pl.col, 'stroke-width':0.95, opacity:pl.op}}));
    svg.appendChild(el('text', {{x:pl.x, y:pl.y+2.6, 'text-anchor':'middle', 'font-size':8.6, 'font-weight':700, fill:pl.col, opacity:pl.op}}, pl.txt));
  }});
}}

function renderMicro(node) {{
  const pal = DS.palette[node.group] || ['#0b2447','#e2e8f0'];
  const sc = pal[0], fc = pal[1];
  const subs = node.subnodes;

  svg.appendChild(el('rect', {{x:295, y:44, width:760, height:700, rx:20, fill:fc, stroke:sc, 'stroke-width':3, opacity:0.35}}));
  svg.appendChild(el('text', {{x:675, y:80, 'text-anchor':'middle', 'font-size':19, 'font-weight':800, fill:'#0f172a'}}, `${{node.id}} · ${{node.title}}（内部子网 · ${{subs.length}} 子节点）`));
  svg.appendChild(el('text', {{x:675, y:103, 'text-anchor':'middle', 'font-size':11.8, fill:'#334155'}}, `日期：${{node.date_start}} ~ ${{node.date_end}}  |  证据：${{node.msgId}}  |  贡献：${{node.contributor_badge}}`));

  const subPos = {{}};
  const stepY = 150;
  const startY = 430 - (subs.length - 1) * stepY / 2 - 42;
  subs.forEach((s, i) => {{
    const x = 390, y = startY + i * stepY, w = 570, h = 84;
    subPos[s.id] = {{x, y, w, h, cx:x+w/2, cy:y+h/2}};
  }});

  const pills = [];
  // Internal edges
  (node.internal_edges || []).forEach(([a, b]) => {{
    const pa = subPos[a], pb = subPos[b];
    const edge = node.subnode_inputs[b].find(x => x.kind==='internal' && x.from===a);
    const adjacent = pb.y > pa.y && pb.y-pa.y <= stepY;
    const lane = pa.x + pa.w + (pa.y > pb.y ? 70 : 32);
    const d = adjacent ? `M${{pa.cx}} ${{pa.y+pa.h}} L${{pb.cx}} ${{pb.y-4}}`
      : `M${{pa.x+pa.w}} ${{pa.cy}} H${{lane}} V${{pb.cy}} H${{pb.x+pb.w+4}}`;
    svg.appendChild(el('path', {{d, fill:'none', stroke:sc, 'stroke-width':2.4, 'marker-end':'url(#m-actual_adoption)'}}));
    pills.push({{x:adjacent ? pa.cx : lane, y:adjacent ? (pa.y+pa.h+pb.y)/2 : pa.cy+Math.sign(pb.cy-pa.cy)*29,
                txt:`内部 ${{edge.share_pct}}%`,col:sc}});
  }});

  // Keep all inputs visible, including when the global view has a type filter.
  const inc = DS.edges.filter(e => e.to === node.id);
  const out = DS.edges.filter(e => e.from === node.id);

  inc.forEach((e, i) => {{
    const un = DS.nodes.find(x => x.id === e.from);
    const upal = DS.palette[un.group] || ['#0b2447','#e2e8f0'];
    const st = DS.edge_styles[e.type];
    const y = 135 + i * (520 / Math.max(1, inc.length)), ux = 20, uw = 232, uh = 62, ucy = y + uh/2;
    const target = e.target_ports[0].sub;
    const sp = subPos[target];
    const local = node.subnode_inputs[target].find(x => x.kind==='external' && x.from===e.from);
    const sx1 = ux + uw, sy1 = ucy, sx2 = sp.x - 3, sy2 = sp.cy;
    const path = el('path', {{
      d:`M${{sx1}} ${{sy1}} C${{sx1+68}} ${{sy1}},${{sx2-68}} ${{sy2}},${{sx2}} ${{sy2}}`,
      fill:'none', stroke:st[0], 'stroke-width':(1.8 + 4.2*local.share_pct/100).toFixed(2),
      opacity:0.9, 'marker-end':`url(#m-${{e.type}})`, style:'cursor:pointer'
    }});
    if (st[1] !== 'none') path.setAttribute('stroke-dasharray', st[1]);
    path.addEventListener('mousemove', ev => showTip(ev, `<b>${{e.from}} (${{un.date_start}}) → ${{target}}</b><br>子节点外部入边：<b>${{local.share_pct}}%</b><br>${{e.note}}`));
    path.addEventListener('mouseleave', hideTip);
    svg.appendChild(path);
    pills.push({{x:sx1+67, y:sy1+(sy2-sy1)*0.5, txt:`外部 ${{local.share_pct}}%`, col:st[0]}});

    const g = el('g', {{class:'node-g', style:'cursor:zoom-in'}});
    g.appendChild(el('rect', {{x:ux, y, width:uw, height:uh, rx:9, fill:'#fff', stroke:upal[0], 'stroke-width':2.1}}));
    g.appendChild(el('text', {{x:ux+10, y:y+19, 'font-size':10, 'font-weight':700, fill:upal[0]}}, `↑ ${{un.id}} · ${{un.date}} · 宏观 ${{e.share_pct}}% ▸`));
    g.appendChild(el('text', {{x:ux+10, y:y+39, 'font-size':11.8, 'font-weight':700, fill:'#0f172a'}}, un.title));
    g.appendChild(el('text', {{x:ux+10, y:y+54, 'font-size':9.3, fill:'#64748b'}}, un.actor_short));
    g.addEventListener('click', () => clickNode(un.id));
    svg.appendChild(g);
  }});

  // Downstream macro impacts (Right)
  out.forEach((e, i) => {{
    const vn = DS.nodes.find(x => x.id === e.to);
    const vpal = DS.palette[vn.group] || ['#0b2447','#e2e8f0'];
    const st = DS.edge_styles[e.type];
    const y = 135 + i * (520 / Math.max(1, out.length)), vx = 1106, vw = 232, vh = 62, vcy = y + vh/2;
    // Each outgoing share is an aggregate, so anchor at the macro boundary.
    const sx1 = 1055, sy1 = vcy, sx2 = vx - 3, sy2 = vcy;
    const path = el('path', {{
      d:`M${{sx1}} ${{sy1}} L${{sx2}} ${{sy2}}`,
      fill:'none', stroke:st[0], 'stroke-width':(1.8 + 4.0*e.phi).toFixed(2),
      opacity:0.88, 'marker-end':`url(#m-${{e.type}})`, style:'cursor:pointer'
    }});
    if (st[1] !== 'none') path.setAttribute('stroke-dasharray', st[1]);
    path.addEventListener('mousemove', ev => showTip(ev, `<b>${{node.id}} → ${{e.to}} (${{vn.date_start}})</b><br>占下游 ${{e.to}} 贡献率：<b>${{e.share_pct}}%</b><br>${{e.note}}`));
    path.addEventListener('mouseleave', hideTip);
    svg.appendChild(path);

    const g = el('g', {{class:'node-g', style:'cursor:zoom-in'}});
    g.appendChild(el('rect', {{x:vx, y, width:vw, height:vh, rx:9, fill:'#fff', stroke:vpal[0], 'stroke-width':2.1}}));
    g.appendChild(el('text', {{x:vx+10, y:y+19, 'font-size':10, 'font-weight':700, fill:vpal[0]}}, `↓ ${{vn.id}} · ${{vn.date}} · 占下游 ${{e.share_pct}}% ▸`));
    g.appendChild(el('text', {{x:vx+10, y:y+39, 'font-size':11.8, 'font-weight':700, fill:'#0f172a'}}, vn.title));
    g.appendChild(el('text', {{x:vx+10, y:y+54, 'font-size':9.3, fill:'#64748b'}}, vn.actor_short));
    g.addEventListener('click', () => clickNode(vn.id));
    svg.appendChild(g);
  }});

  // Subnodes
  subs.forEach(s => {{
    const sp = subPos[s.id];
    const g = el('g');
    g.appendChild(el('rect', {{x:sp.x, y:sp.y, width:sp.w, height:sp.h, rx:11, fill:'#fff', stroke:sc, 'stroke-width':2.2}}));
    g.appendChild(el('rect', {{x:sp.x, y:sp.y, width:8, height:sp.h, rx:4, fill:sc}}));
    g.appendChild(el('text', {{x:sp.x+18, y:sp.y+21, 'font-size':10.5, 'font-weight':700, fill:sc}}, `${{s.id}} · [${{s.kind.toUpperCase()}}] · 内部权重 ${{(s.sub_weight*100).toFixed(0)}}% · 证据 ${{s.ref}}`));
    g.appendChild(el('text', {{x:sp.x+18, y:sp.y+45, 'font-size':13.8, 'font-weight':700, fill:'#0f172a'}}, s.label));
    g.appendChild(el('text', {{x:sp.x+18, y:sp.y+68, 'font-size':10.4, fill:'#334155'}}, `贡献占比：${{s.contributor_badge}}`));
    svg.appendChild(g);
  }});

  pills.forEach(pl => {{
    svg.appendChild(el('rect', {{x:pl.x-34, y:pl.y-9, width:68, height:16, rx:4, fill:'#fff', stroke:pl.col, 'stroke-width':1.1}}));
    svg.appendChild(el('text', {{x:pl.x, y:pl.y+2.6, 'text-anchor':'middle', 'font-size':9.5, 'font-weight':700, fill:pl.col}}, pl.txt));
  }});
}}

function inspectNode(n) {{
  const pal = DS.palette[n.group] || ['#0b2447','#e2e8f0'];
  const sc = pal[0];
  let html = `<div class="card">
    <div>
      <span class="badge" style="background:${{pal[1]}};color:${{sc}}">${{n.id}} · TIER ${{n.tier}} · Phase ${{n.col+1}}</span>
      <button class="btn btn-light" style="padding:1px 7px;font-size:10.5px;float:right" onclick="zoomOut();setTrace('${{n.id}}')">全局溯源高亮</button>
    </div>
    <h2>${{n.title}}</h2>
    <p class="disclaimer">同一子节点的内外入边暂按等权估算。祖先流按子节点权重汇总，贡献者份额另计。</p>
    <p class="meta"><b>时间跨度：</b>${{n.date_start}} ~ ${{n.date_end}} ｜ <b>证据：</b><code>${{n.msgId}}</code></p>
    <p class="meta" style="color:#1e293b;margin-top:4px">${{n.detail}}</p>
  </div>`;

  // Contributors bar chart (Σ=100%)
  html += `<div class="card"><h2>节点贡献者相对占比（Σ=100%）</h2>`;
  n.contributors.forEach(c => {{
    const col = c.role==='human_author' ? '#0b2447' : (c.role==='human_collab' ? '#d97706' : '#0284c7');
    html += `<div class="bar-row"><div><b>${{c.name}}</b> · <b>${{c.share_pct.toFixed(1)}}%</b> <span style="color:#64748b">(${{c.role}})</span></div>
      <div class="bar-bg"><div class="bar-fill" style="width:${{c.share_pct}}%;background:${{col}}"></div></div></div>`;
  }});
  html += `</div>`;

  // Upstream edges (Σ=100%)
  const inc = DS.edges.filter(e => e.to === n.id);
  if (inc.length) {{
    html += `<div class="card"><h2>上游思想边贡献率（结构估算 · Σ=100%）</h2>`;
    inc.sort((a,b) => b.share_pct - a.share_pct).forEach(e => {{
      const un = DS.nodes.find(x => x.id === e.from);
      const st = DS.edge_styles[e.type];
      html += `<div class="bar-row">
        <div><a href="javascript:void(0)" onclick="clickNode('${{e.from}}')" style="color:#0b2447;font-weight:700;text-decoration:none">${{e.from}} (${{un.title}})</a> · <b>${{e.share_pct}}%</b> <span style="color:${{st[0]}}">(${{st[3].split(' / ')[0]}})</span></div>
        <div class="bar-bg"><div class="bar-fill" style="width:${{e.share_pct}}%;background:${{st[0]}}"></div></div>
        <div style="font-size:10px;color:#64748b;margin-top:2px">${{e.note}}</div>
      </div>`;
    }});
    html += `</div>`;
  }}

  // Subnodes
  html += `<div class="card"><h2>内部子节点分解（${{n.subnodes.length}}）</h2><ul class="sublist">` +
    n.subnodes.map(s => `<li><b>${{s.id}}</b> [${{s.kind}}] ${{s.label}}<br>
      <span style="color:#0b2447"><b>内部权重 ${{(s.sub_weight*100).toFixed(0)}}%</b> ｜ 贡献：${{s.contributor_badge}}</span><br>
      <span>入边：${{n.subnode_inputs[s.id].map(e=> (e.kind==='internal'?'内部 ':'外部 ')+e.from+' '+e.share_pct+'%').join(' + ')||'源节点（无入边）'}}</span><br>
      <span style="color:#64748b">证据引用：<code>${{s.ref}}</code></span></li>`).join('') +
    `</ul><p class="disclaimer">${{DS.disclosure}}</p></div>`;

  document.getElementById('inspector').innerHTML = html;
}}

verifyIntegrity();
render();
renderOverview();
if (location.hash.startsWith('#zoom=')) {{
  clickNode(location.hash.slice(6));
}} else if (location.hash.startsWith('#trace=')) {{
  const nid = location.hash.slice(7);
  setTrace(nid);
  const n = DS.nodes.find(x => x.id === nid);
  if (n) inspectNode(n);
}}
</script>
</body>
</html>
"""


def find_edge_exe() -> str | None:
    candidates = [
        os.environ.get('TRIZA_CHROMIUM', ''),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return shutil.which("msedge") or shutil.which("chrome")


def svg_to_png_via_edge(svg_path: Path, png_path: Path, width: int = 1600, height: int = 900) -> None:
    edge = find_edge_exe()
    if not edge:
        raise RuntimeError("Microsoft Edge not found for headless PNG rendering.")
    # Wrap SVG in a zero-margin HTML page so Edge screenshots exact 1600x900 canvas
    tmp_html = svg_path.with_suffix(".render_tmp.html")
    tmp_html.write_text(
        f'<!doctype html><html><body style="margin:0;padding:0;background:#fff;overflow:hidden;">'
        f'<img src="{svg_path.name}" width="{width}" height="{height}" style="display:block;"/></body></html>',
        encoding="utf-8",
    )
    try:
        cmd = [
            edge,
            "--headless=new",
            "--disable-gpu",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            tmp_html.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not png_path.exists():
            raise RuntimeError(f"Edge screenshot failed: {res.stderr}")
    finally:
        if tmp_html.exists():
            tmp_html.unlink()


def main() -> None:
    ds = build_dataset()

    svg_out = DOCS / "fig_triza_tic_reflexive_lineage_20261227.svg"
    png_out = DOCS / "fig_triza_tic_reflexive_lineage_20261227.png"
    html_out = DOCS / "TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html"

    svg_out.write_text(render_static_svg(ds), encoding="utf-8")
    html_out.write_text(render_interactive_html(ds), encoding="utf-8")
    svg_to_png_via_edge(svg_out, png_out, 1600, 900)

    print(f"[WROTE] {svg_out}")
    print(f"[WROTE] {png_out} ({png_out.stat().st_size:,} bytes)")
    print(f"[WROTE] {html_out} ({html_out.stat().st_size:,} bytes)")

    # Mirror into TRIZa submission directories if present
    if MIRROR_FIG_DIR.exists():
        shutil.copy2(svg_out, MIRROR_FIG_DIR / "Supp_FigS1_TRIZaNet_TIC_Reflexive_Lineage_20261227.svg")
        shutil.copy2(png_out, MIRROR_FIG_DIR / "Supp_FigS1_TRIZaNet_TIC_Reflexive_Lineage_20261227.png")
        print(f"[MIRRORED] {MIRROR_FIG_DIR}")
    if MIRROR_HTML_DIR.exists():
        shutil.copy2(html_out, MIRROR_HTML_DIR / html_out.name)
        print(f"[MIRRORED] {MIRROR_HTML_DIR / html_out.name}")


if __name__ == "__main__":
    main()
