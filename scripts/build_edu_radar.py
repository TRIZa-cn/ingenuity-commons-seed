#!/usr/bin/env python3
"""
build_edu_radar.py — TIC Wave 1 App #4 Static Precomputation Generator
======================================================================
Generates lightweight, zero-server-cost `docs/edu_radar.json` (`tic.edu_radar.v1`)
for `https://triza.cn/tic/#edu` (University 15-Minute Teaching Packs + Graduate
Research-Topic Radar), drop-in compatible with the 4-panel shared on-demand
refresh cache.

Strict Epistemic & Anti-Leak Rules:
  1. Pure Python 3 standard library only (zero third-party dependencies).
  2. Reads ONLY public committed artifacts (`docs/atlas_data.json`,
     `experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json`,
     `experiments/cish_p0_p1_p2/cran_true_h1_executable_results.json`).
  3. NEVER reads or leaks `experiments/p1_gold_validation/` sealed blind-gold items.
  4. Emits deterministic `content_sha256` (excluding `generated_at_utc`) so
     on-demand refresh endpoints can detect real upstream data changes cleanly.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "tic.edu_radar.v1"
GENERATOR_VERSION = "1.0.0"
PRIORITY_DOMAINS = {"World Models", "Cybersecurity"}

E2_TIERS = {"curated_pillar", "E2_blind_consensus", "E2_community_verified"}
E1_TIERS = {
    "E1-t_fulltext_audited",
    "E1-t_auto_fulltext",
    "E1-t_curated_landmark",
    "E1-t_official_record",
    "E1-t_exec_verified",
}
E0_TIERS = {"E0_auto_citation_crawl", "E0_swarm_worker", "E0"}
R1_TIERS = {"R1_unlocated_in_preprint", "R1"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def normalize_tier_bucket(raw_tier: str | None) -> str:
    t = str(raw_tier or "E0").strip()
    if t in E2_TIERS:
        return "E2"
    if t in E1_TIERS or t.startswith("E1-"):
        return "E1"
    if t in R1_TIERS or t.startswith("R1"):
        return "R1"
    return "E0"


def build_node_url(node: dict[str, Any]) -> str | None:
    doi = node.get("doi")
    if doi:
        d = str(doi).strip()
        if d.startswith("http://") or d.startswith("https://"):
            return d
        return f"https://doi.org/{d}"
    nid = str(node.get("id") or "")
    if nid.startswith("OA_W"):
        return f"https://openalex.org/{nid[3:]}"
    return None


def build_paper_url(paper: dict[str, Any]) -> str | None:
    eco = paper.get("ecosystem")
    if eco == "ar5iv" and paper.get("arxiv_id"):
        return f"https://ar5iv.labs.arxiv.org/html/{paper['arxiv_id']}"
    if eco == "pmc_biomed" and paper.get("paper_id"):
        pid = str(paper["paper_id"])
        if pid.upper().startswith("PMC"):
            return f"https://europepmc.org/article/PMC/{pid.upper()}"
    pid = str(paper.get("paper_id") or "")
    if pid.startswith("OA_W"):
        return f"https://openalex.org/{pid[3:]}"
    return None


def build_divergence_cases(
    p1_data: dict[str, Any], ecosystem: str, limit: int = 8
) -> list[dict[str, Any]]:
    edges_by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in p1_data.get("edges", []):
        if e.get("ecosystem") == ecosystem:
            edges_by_target[str(e.get("target_id"))].append(e)

    candidates: list[tuple[float, dict[str, Any]]] = []
    for p in p1_data.get("papers", []):
        if p.get("ecosystem") != ecosystem or p.get("top1_match") is not False:
            continue
        pid = str(p.get("paper_id"))
        elist = edges_by_target.get(pid, [])
        if len(elist) < 4:
            continue
        top_e0 = max(elist, key=lambda x: (float(x.get("e0_share_pct") or 0.0), int(x.get("source_cited_by") or 0)))
        top_e1 = max(
            elist,
            key=lambda x: (
                float(x.get("e1t_share_pct") or 0.0),
                int(x.get("method_mentions") or 0),
                int(x.get("total_mentions") or 0),
            ),
        )
        if top_e0.get("source_id") == top_e1.get("source_id"):
            continue
        # Teaching clarity filter: Top-E0 is non-method background, Top-E1 is clearly method-section core
        if int(top_e0.get("method_mentions") or 0) > 0:
            continue
        if int(top_e1.get("method_mentions") or 0) < 2:
            continue
        if not top_e0.get("source_title") or not top_e1.get("source_title"):
            continue

        e0_gap = float(top_e0.get("e0_share_pct") or 0.0) - float(top_e0.get("e1t_share_pct") or 0.0)
        e1_gap = float(top_e1.get("e1t_share_pct") or 0.0) - float(top_e1.get("e0_share_pct") or 0.0)
        contrast_score = e0_gap + e1_gap + min(10.0, int(top_e1.get("method_mentions") or 0) * 1.5)

        case = {
            "case_id": f"{ecosystem}:{pid}",
            "citing_paper": {
                "paper_id": pid,
                "arxiv_id": p.get("arxiv_id"),
                "title": p.get("title"),
                "year": p.get("year"),
                "domain": p.get("domain"),
                "ecosystem": ecosystem,
                "url": build_paper_url(p),
                "located_edges": int(p.get("located_edges") or 0),
                "hollow_edges": int(p.get("hollow_edges") or 0),
                "core_method_edges": int(p.get("core_method_edges") or 0),
            },
            "top_e0_metadata_winner": {
                "source_id": top_e0.get("source_id"),
                "title": top_e0.get("source_title"),
                "year": top_e0.get("source_year"),
                "doi": top_e0.get("source_doi"),
                "cited_by_count": int(top_e0.get("source_cited_by") or 0),
                "e0_share_pct": round(float(top_e0.get("e0_share_pct") or 0.0), 2),
                "e1t_share_pct": round(float(top_e0.get("e1t_share_pct") or 0.0), 2),
                "total_mentions": int(top_e0.get("total_mentions") or 0),
                "method_mentions": int(top_e0.get("method_mentions") or 0),
                "hollow_citation": bool(top_e0.get("hollow_citation")),
            },
            "top_e1_fulltext_winner": {
                "source_id": top_e1.get("source_id"),
                "title": top_e1.get("source_title"),
                "year": top_e1.get("source_year"),
                "doi": top_e1.get("source_doi"),
                "cited_by_count": int(top_e1.get("source_cited_by") or 0),
                "e0_share_pct": round(float(top_e1.get("e0_share_pct") or 0.0), 2),
                "e1t_share_pct": round(float(top_e1.get("e1t_share_pct") or 0.0), 2),
                "total_mentions": int(top_e1.get("total_mentions") or 0),
                "method_mentions": int(top_e1.get("method_mentions") or 0),
                "substantive_mentions": int(top_e1.get("substantive_mentions") or 0),
            },
            "student_prompt_zh": (
                f"如果不读全文，只看静态引用量排名，系统会把《{top_e0['source_title']}》"
                f"（E0 占比 {round(float(top_e0.get('e0_share_pct') or 0.0), 1)}%，方法段提及 0 次）排第一；"
                f"但全文方法段实际反复使用的是《{top_e1['source_title']}》"
                f"（方法段提及 {int(top_e1.get('method_mentions') or 0)} 次，E1-text 占比 {round(float(top_e1.get('e1t_share_pct') or 0.0), 1)}%）。"
                "请点开原文链接，在 5 分钟内定位这两篇被引文献出现的章节，验证哪一篇才是真实方法源头。"
            ),
            "student_prompt_en": (
                f"Metadata ranking (E0) picks '{top_e0['source_title']}' (E0 share {round(float(top_e0.get('e0_share_pct') or 0.0), 1)}%, "
                f"0 Methods mentions), whereas full-text analysis (E1-text) points to '{top_e1['source_title']}' "
                f"({int(top_e1.get('method_mentions') or 0)} Methods mentions, E1-text share {round(float(top_e1.get('e1t_share_pct') or 0.0), 1)}%). "
                "Open the citing article and verify which paper supplied the actual method."
            ),
            "evidence_tier": "E1-text",
        }
        candidates.append((contrast_score, case))

    # Deterministic tie-breaking by case_id after contrast_score
    candidates.sort(key=lambda x: (-round(x[0], 4), x[1]["case_id"]))
    return [c for _, c in candidates[:limit]]


def build_cran_lab_cases(cran_data: dict[str, Any]) -> list[dict[str, Any]]:
    wanted_order = [
        ("raincpc", "隐蔽代码复制 + 静默接口收窄（Vendored + API Narrowing）"),
        ("pstest", "上游助手函数内联复制（Hidden Inline Vendoring）"),
        ("SimVitD", "依赖替换同时内联复制上游代码（Vendored Helper + Replacement）"),
        ("SegCorr", "干净依赖替换背后的算法语义漂移（Algorithmic Semantic Shift）"),
        ("tipa", "依赖替换触发内部函数签名破坏（Helper API Break）"),
        ("kpodclustr", "删除冗余未用依赖（Unused Dependency Dropped, 0 漂移）"),
        ("PCA4you", "上游临时归档后恢复——对照零改码（Temporary Archival Control）"),
    ]
    by_pkg = {p["package"]: p for p in cran_data.get("packages", [])}
    cases = []
    for pkg_name, label_zh in wanted_order:
        p = by_pkg.get(pkg_name)
        if not p:
            continue
        exec_res = p.get("executable_result") or {}
        cases.append(
            {
                "case_id": f"cran:{pkg_name}",
                "package": pkg_name,
                "version_transition": f"{p.get('before_version')} -> {p.get('after_version')}",
                "lost_deps": p.get("lost_deps") or [],
                "added_deps": p.get("added_deps") or [],
                "mechanism": p.get("mechanism"),
                "teaching_label_zh": label_zh,
                "exports_preserved_pct": p.get("exports_preserved_pct"),
                "e1_exec_status": exec_res.get("status"),
                "e1_exec_note": (
                    exec_res.get("algorithm_shift")
                    or exec_res.get("factor_after_error")
                    or exec_res.get("circMean_after_narm_error")
                    or exec_res.get("note")
                    or exec_res.get("boundary")
                    or "Verified exact numerical preservation on tested pure-R scope."
                ),
                "cran_url": f"https://cran.r-project.org/package={pkg_name}",
                "evidence_tier": "E1-exec",
                "student_prompt_zh": (
                    f"R 包 `{pkg_name}` 从 `{p.get('before_version')}` 升级到 `{p.get('after_version')}`："
                    f"依赖清单移除了 {p.get('lost_deps') or '无'}、新增了 {p.get('added_deps') or '无'}。"
                    f"实机执行（E1-exec）测得 `{exec_res.get('status')}`——请讨论：仅看 DESCRIPTION 静态清单会漏掉什么血脉或行为风险？"
                ),
            }
        )
    return cases


def build_evidence_ladder_examples(atlas: dict[str, Any]) -> list[dict[str, Any]]:
    nodes = {n["id"]: n for n in atlas.get("nodes", [])}
    picked: list[dict[str, Any]] = []
    targets = [
        ("curated_pillar", "E2", "专家策展支柱边（最高人工审定证据级）"),
        ("E1-t_fulltext_audited", "E1-text", "全文段落定位核查边（可独立核验正文锚点）"),
        ("E0_auto_citation_crawl", "E0", "待审静态引文候选边（仅表示书目共现，不可当方法继承）"),
        ("R1_unlocated_in_preprint", "R1", "显式拒答边（预印本全文未定位，防强行归因）"),
    ]
    for raw_tier, unified_tier, desc_zh in targets:
        matches = [
            e
            for e in atlas.get("edges", [])
            if e.get("evidence_tier") == raw_tier and e.get("source") in nodes and e.get("target") in nodes
        ]
        matches.sort(key=lambda e: (str(e.get("source")), str(e.get("target"))))
        for e in matches[:2]:
            sn, tn = nodes[e["source"]], nodes[e["target"]]
            picked.append(
                {
                    "unified_tier": unified_tier,
                    "atlas_evidence_tier": raw_tier,
                    "pedagogical_point_zh": desc_zh,
                    "source_node": {
                        "id": sn["id"],
                        "title": sn.get("title"),
                        "year": sn.get("year"),
                        "domain": sn.get("domain"),
                        "url": build_node_url(sn),
                    },
                    "target_node": {
                        "id": tn["id"],
                        "title": tn.get("title"),
                        "year": tn.get("year"),
                        "domain": tn.get("domain"),
                        "url": build_node_url(tn),
                    },
                    "relation": e.get("relation"),
                }
            )
    return picked


def build_research_radar(atlas: dict[str, Any], p1_data: dict[str, Any]) -> dict[str, Any]:
    nodes = {n["id"]: n for n in atlas.get("nodes", [])}
    edges = atlas.get("edges", [])

    # Compute directed degrees, per-tier counts, and neighbor domains
    out_edges: dict[str, list[dict[str, Any]]] = defaultdict(list)
    in_edges: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s in nodes and t in nodes:
            out_edges[s].append(e)
            in_edges[t].append(e)

    # Lens 1: High-leverage unverified hubs (high degree yet >= 75% E0 unreviewed)
    unverified_by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for nid, n in nodes.items():
        oe = out_edges.get(nid, [])
        ie = in_edges.get(nid, [])
        all_e = oe + ie
        deg = len(all_e)
        if deg < 5:
            continue
        tier_counts = Counter(normalize_tier_bucket(e.get("evidence_tier")) for e in all_e)
        e0_n = tier_counts["E0"]
        e1_n = tier_counts["E1"]
        e2_n = tier_counts["E2"]
        r1_n = tier_counts["R1"]
        unverified_ratio = e0_n / deg
        if unverified_ratio < 0.75:
            continue
        role = "foundational_ancestor_hub" if len(oe) >= len(ie) else "frontier_synthesis_hub"
        dom = str(n.get("domain") or "Unknown")
        item = {
            "node_id": nid,
            "title": n.get("title"),
            "year": n.get("year"),
            "domain": dom,
            "priority_pool": dom in PRIORITY_DOMAINS,
            "hub_role": role,
            "total_degree": deg,
            "descendant_out_degree": len(oe),
            "ancestor_in_degree": len(ie),
            "e0_unreviewed_edges": e0_n,
            "e1_verified_edges": e1_n,
            "e2_verified_edges": e2_n,
            "r1_unlocated_edges": r1_n,
            "unverified_e0_pct": round(unverified_ratio * 100.0, 1),
            "cited_by_count": n.get("cited_by_count"),
            "url": build_node_url(n),
            "suggested_thesis_action_zh": (
                "该节点在图谱中下游借用度高，但绝大多数连接仍停留在未核验 E0 候选——适合作为研究生研讨课复现审计与 E1-text / E2 盲审补全选题。"
                if role == "foundational_ancestor_hub"
                else "该前沿综合节点汇聚多条上游谱系，但大部分上游边尚未做全文方法核实——适合做系统性方法拆解与复现基线对比选题。"
            ),
        }
        unverified_by_domain[dom].append(item)

    unverified_hubs_per_domain: dict[str, list[dict[str, Any]]] = {}
    all_unverified_flat: list[dict[str, Any]] = []
    for dom in sorted(unverified_by_domain.keys()):
        items = sorted(
            unverified_by_domain[dom],
            key=lambda x: (-x["e0_unreviewed_edges"], -x["total_degree"], -(x["cited_by_count"] or 0), x["node_id"]),
        )
        unverified_hubs_per_domain[dom] = items[:5]
        all_unverified_flat.extend(items[:5])

    priority_highlights = sorted(
        [x for x in all_unverified_flat if x["priority_pool"]],
        key=lambda x: (-x["e0_unreviewed_edges"], -x["total_degree"], x["node_id"]),
    )[:10]
    global_highlights = sorted(
        all_unverified_flat,
        key=lambda x: (-x["e0_unreviewed_edges"], -x["total_degree"], x["node_id"]),
    )[:12]

    # Lens 2: Evidence friction & R1 unlocated claims + high-hollow-citation papers
    r1_cases = []
    for e in edges:
        if normalize_tier_bucket(e.get("evidence_tier")) == "R1" and e.get("source") in nodes and e.get("target") in nodes:
            sn, tn = nodes[e["source"]], nodes[e["target"]]
            r1_cases.append(
                {
                    "edge_id": f"{sn['id']}>{tn['id']}",
                    "evidence_tier": e.get("evidence_tier"),
                    "relation": e.get("relation"),
                    "source": {"id": sn["id"], "title": sn.get("title"), "year": sn.get("year"), "domain": sn.get("domain"), "url": build_node_url(sn)},
                    "target": {"id": tn["id"], "title": tn.get("title"), "year": tn.get("year"), "domain": tn.get("domain"), "url": build_node_url(tn)},
                    "student_task_zh": "自动解析器在该预印本全文中未能定位此引文（R1 拒答）：适合核查是 PDF/LaTeX 排版失配、换版删除引用还是数据库元信息噪声。",
                }
            )
    r1_cases.sort(key=lambda x: x["edge_id"])

    high_hollow_papers = []
    for p in p1_data.get("papers", []):
        loc = int(p.get("located_edges") or 0)
        hol = int(p.get("hollow_edges") or 0)
        core = int(p.get("core_method_edges") or 0)
        if loc >= 8 and hol / loc >= 0.85:
            high_hollow_papers.append(
                {
                    "paper_id": p.get("paper_id"),
                    "title": p.get("title"),
                    "year": p.get("year"),
                    "ecosystem": p.get("ecosystem"),
                    "domain": p.get("domain"),
                    "url": build_paper_url(p),
                    "located_edges": loc,
                    "hollow_edges": hol,
                    "core_method_edges": core,
                    "non_method_pct": round((hol / loc) * 100.0, 1),
                }
            )
    high_hollow_papers.sort(key=lambda x: (-x["non_method_pct"], -x["located_edges"], str(x["paper_id"])))

    # Lens 3: Cross-domain bridge hubs & structural holes
    bridge_nodes = []
    domain_pair_edges: Counter[tuple[str, str]] = Counter()
    domain_node_counts = Counter(str(n.get("domain") or "Unknown") for n in nodes.values())

    for e in edges:
        sn, tn = nodes.get(e.get("source")), nodes.get(e.get("target"))
        if not sn or not tn:
            continue
        ds, dt = str(sn.get("domain") or "Unknown"), str(tn.get("domain") or "Unknown")
        if ds != dt:
            pair = tuple(sorted((ds, dt)))
            domain_pair_edges[pair] += 1

    for nid, n in nodes.items():
        all_e = out_edges.get(nid, []) + in_edges.get(nid, [])
        if len(all_e) < 4:
            continue
        neighbor_domains: Counter[str] = Counter()
        own_dom = str(n.get("domain") or "Unknown")
        for e in all_e:
            other_id = e["target"] if e["source"] == nid else e["source"]
            od = str(nodes[other_id].get("domain") or "Unknown")
            neighbor_domains[od] += 1
        all_doms = set(neighbor_domains.keys()) | {own_dom}
        if len(all_doms) >= 3:
            bridge_nodes.append(
                {
                    "node_id": nid,
                    "title": n.get("title"),
                    "year": n.get("year"),
                    "domain": own_dom,
                    "priority_pool": own_dom in PRIORITY_DOMAINS,
                    "distinct_domains_bridged": len(all_doms),
                    "bridged_domains": sorted(all_doms),
                    "total_degree": len(all_e),
                    "cross_domain_edges": sum(c for d, c in neighbor_domains.items() if d != own_dom),
                    "url": build_node_url(n),
                }
            )
    bridge_nodes.sort(
        key=lambda x: (-x["distinct_domains_bridged"], -x["cross_domain_edges"], -x["total_degree"], x["node_id"])
    )

    # Identify under-bridged structural holes between large domains (>= 600 nodes each, <= 5 cross edges)
    major_domains = sorted(d for d, c in domain_node_counts.items() if c >= 600)
    structural_holes = []
    for i, d1 in enumerate(major_domains):
        for d2 in major_domains[i + 1 :]:
            c = domain_pair_edges.get((d1, d2), 0)
            if c <= 5:
                structural_holes.append(
                    {
                        "domain_a": d1,
                        "domain_a_nodes": domain_node_counts[d1],
                        "domain_b": d2,
                        "domain_b_nodes": domain_node_counts[d2],
                        "existing_cross_edges": c,
                        "opportunity_note_zh": f"两个大型学科群（{d1} {domain_node_counts[d1]} 节点 × {d2} {domain_node_counts[d2]} 节点）当前在 TIC 中仅有 {c} 条跨学科边，存在显著的方法迁移或知识桥接空白。",
                    }
                )
    structural_holes.sort(key=lambda x: (x["existing_cross_edges"], -(x["domain_a_nodes"] + x["domain_b_nodes"]), x["domain_a"], x["domain_b"]))

    top_connected_pairs = [
        {"domain_a": a, "domain_b": b, "cross_edges": c}
        for (a, b), c in sorted(domain_pair_edges.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    ]

    return {
        "lens1_high_leverage_unverified_hubs": {
            "title_zh": "高引用热点 · 待验血脉盲区（High-Leverage Unverified E0 Hubs）",
            "title_en": "High-Leverage Unverified E0 Hubs (Audit & Replication Targets)",
            "selection_rule": "TIC atlas nodes with degree >= 5 and >= 75% unreviewed E0 edges; top 5 per domain.",
            "priority_pool_highlights": priority_highlights,
            "global_highlights": global_highlights,
            "by_domain": unverified_hubs_per_domain,
        },
        "lens2_evidence_friction_and_r1_frontiers": {
            "title_zh": "证据分歧与 R1 未定位边界（Evidence Friction & R1 Unlocated Claims）",
            "title_en": "Evidence Friction, R1 Unlocated Preprint Links & High Non-Method Papers",
            "r1_unlocated_edges": r1_cases,
            "high_non_method_citation_papers": high_hollow_papers[:12],
        },
        "lens3_cross_domain_bridge_opportunities": {
            "title_zh": "跨学科方法桥梁与结构空白（Cross-Domain Bridges & Structural Holes）",
            "title_en": "Cross-Domain Bridge Hubs & Under-Bridged Structural Holes",
            "top_bridge_hubs": bridge_nodes[:20],
            "top_connected_domain_pairs": top_connected_pairs,
            "under_bridged_structural_holes": structural_holes[:15],
        },
    }


def generate_edu_radar(repo_root: Path, generated_at_utc: str | None = None) -> dict[str, Any]:
    atlas_path = repo_root / "docs" / "atlas_data.json"
    p1_path = repo_root / "experiments" / "cish_p0_p1_p2" / "p1_cross_ecosystem_results.json"
    cran_path = repo_root / "experiments" / "cish_p0_p1_p2" / "cran_true_h1_executable_results.json"

    for p in (atlas_path, p1_path, cran_path):
        if not p.exists():
            raise FileNotFoundError(f"Required public TIC artifact missing: {p}")

    atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
    p1_data = json.loads(p1_path.read_text(encoding="utf-8"))
    cran_data = json.loads(cran_path.read_text(encoding="utf-8"))

    domain_counts = Counter(str(n.get("domain") or "Unknown") for n in atlas.get("nodes", []))
    edge_tier_buckets = Counter(normalize_tier_bucket(e.get("evidence_tier")) for e in atlas.get("edges", []))

    arxiv_cases = build_divergence_cases(p1_data, "ar5iv", limit=8)
    pmc_cases = build_divergence_cases(p1_data, "pmc_biomed", limit=8)
    cran_cases = build_cran_lab_cases(cran_data)
    ladder_cases = build_evidence_ladder_examples(atlas)
    radar = build_research_radar(atlas, p1_data)

    source_manifest = {
        "docs/atlas_data.json": {
            "sha256": sha256_file(atlas_path),
            "nodes": len(atlas.get("nodes", [])),
            "edges": len(atlas.get("edges", [])),
            "last_updated_at": atlas.get("stats", {}).get("lastUpdatedAt"),
        },
        "experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json": {
            "sha256": sha256_file(p1_path),
            "papers": len(p1_data.get("papers", [])),
            "edges": len(p1_data.get("edges", [])),
        },
        "experiments/cish_p0_p1_p2/cran_true_h1_executable_results.json": {
            "sha256": sha256_file(cran_path),
            "packages": len(cran_data.get("packages", [])),
        },
    }

    content_body = {
        "schema": SCHEMA_VERSION,
        "generator_version": GENERATOR_VERSION,
        "data_license": "CC BY-SA 4.0",
        "anti_leak_attestation": "zero_sealed_blind_gold_items_public_committed_sources_only",
        "refresh_contract": {
            "panel_id": "edu",
            "route": "https://triza.cn/tic/#edu",
            "refresh_mode": "shared_on_demand_cache",
            "change_detection_field": "content_sha256",
            "note": "Static precomputed payload; clicking Update triggers single-flight rebuild and serves the refreshed snapshot to all subsequent readers.",
        },
        "source_manifest": source_manifest,
        "corpus_overview": {
            "atlas_nodes": len(atlas.get("nodes", [])),
            "atlas_edges": len(atlas.get("edges", [])),
            "atlas_edge_tiers": dict(sorted(edge_tier_buckets.items())),
            "p1_audited_papers": len(p1_data.get("papers", [])),
            "p1_audited_links": len(p1_data.get("edges", [])),
            "cran_s0_dissected_packages": len(cran_data.get("packages", [])),
            "priority_domains": sorted(PRIORITY_DOMAINS),
            "domains": [
                {"name": d, "nodes": c, "priority_pool": d in PRIORITY_DOMAINS}
                for d, c in sorted(domain_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ],
        },
        "teaching_packs": [
            {
                "pack_id": "e0_vs_e1_arxiv_cs_ai",
                "title_zh": "15 分钟随堂血脉剖析（理工 / AI）：高被引背景 vs 真实方法源头",
                "title_en": "15-Min Classroom Dissection (arXiv CS/Physics): Metadata Rank vs Actual Method Source",
                "duration_minutes": 15,
                "target_audience": "本科高年级 / 研究生科研方法课、AI / 计算机前沿研讨课",
                "learning_objective_zh": "用真实开放获取论文体会：仅看引用数（E0）与读全文方法段（E1-text）为何在近 4/5 论文里指向不同的第一源头。",
                "case_count": len(arxiv_cases),
                "cases": arxiv_cases,
            },
            {
                "pack_id": "e0_vs_e1_pmc_biomed",
                "title_zh": "15 分钟随堂血脉剖析（生物医学 / 交叉学科）：同行评审期刊的引用盲区",
                "title_en": "15-Min Classroom Dissection (Peer-Reviewed PMC): Citation Blind Spots in Biomedicine",
                "duration_minutes": 15,
                "target_audience": "生物医学、交叉学科研究生文献精读课",
                "learning_objective_zh": "对比同行评审期刊中的综述/背景引用与实验协议核心借用，练习从 Methods 段核实真实方法依赖。",
                "case_count": len(pmc_cases),
                "cases": pmc_cases,
            },
            {
                "pack_id": "cran_hidden_vendoring_lab",
                "title_zh": "15 分钟软件血脉实操课（CRAN 十年实证）：依赖清单隐瞒了什么？",
                "title_en": "15-Min Software Lineage Lab (10-Year CRAN Dissection): What Static Manifests Hide",
                "duration_minutes": 15,
                "target_audience": "软件工程、数据科学、计算可复现性课程",
                "learning_objective_zh": "通过 7 个真实 R 包在失去上游依赖后的演进实证（E1-exec），辨别隐蔽代码复制、接口收窄与算法语义漂移。",
                "case_count": len(cran_cases),
                "cases": cran_cases,
            },
            {
                "pack_id": "evidence_ladder_and_lineagecard_workshop",
                "title_zh": "15 分钟学术规范工作坊：TIC 证据阶梯与撰写 LineageCard (+L)",
                "title_en": "15-Min Integrity Workshop: Evidence Ladder (E0/E1/E2/R1) & Authoring LineageCard (+L)",
                "duration_minutes": 15,
                "target_audience": "全校研究生学术道德与论文写作课（可配套 triza-paper-audit 离线自查）",
                "learning_objective_zh": "区分 E0（书目候选）、E1-text（全文段落）、E1-exec（实跑证据）、E2（双盲共识）与 R1（显式拒答），并亲手给自己的课程论文生成一份 LineageCard (+L)。",
                "case_count": len(ladder_cases),
                "cases": ladder_cases,
            },
        ],
        "research_radar": radar,
    }

    content_sha256 = hashlib.sha256(canonical_json_bytes(content_body)).hexdigest()
    ts = generated_at_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "schema": SCHEMA_VERSION,
        "generated_at_utc": ts,
        "content_sha256": content_sha256,
        **content_body,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static docs/edu_radar.json for TIC #edu")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--generated-at-utc", type=str, default=None)
    args = parser.parse_args()

    out_path = args.out or (args.repo_root / "docs" / "edu_radar.json")
    payload = generate_edu_radar(args.repo_root, generated_at_utc=args.generated_at_utc)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Write clean LF UTF-8 JSON
    out_bytes = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    out_path.write_bytes(out_bytes)
    print(
        json.dumps(
            {
                "status": "OK",
                "out": str(out_path),
                "bytes": len(out_bytes),
                "content_sha256": payload["content_sha256"],
                "teaching_packs": [
                    {"pack_id": tp["pack_id"], "cases": tp["case_count"]} for tp in payload["teaching_packs"]
                ],
                "radar_counts": {
                    "priority_unverified_hubs": len(payload["research_radar"]["lens1_high_leverage_unverified_hubs"]["priority_pool_highlights"]),
                    "r1_unlocated_edges": len(payload["research_radar"]["lens2_evidence_friction_and_r1_frontiers"]["r1_unlocated_edges"]),
                    "high_non_method_papers": len(payload["research_radar"]["lens2_evidence_friction_and_r1_frontiers"]["high_non_method_citation_papers"]),
                    "bridge_hubs": len(payload["research_radar"]["lens3_cross_domain_bridge_opportunities"]["top_bridge_hubs"]),
                    "structural_holes": len(payload["research_radar"]["lens3_cross_domain_bridge_opportunities"]["under_bridged_structural_holes"]),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
