"""
Ingenuity Commons — Incremental Append-Only OpenAlex Crawl Round Runner
=======================================================================
Executes ONE clean, append-only crawl round in a rotating high-impact domain:
1. Loads existing shards from atlas/shards/*.jsonl (NEVER mutates/deletes existing lines).
2. Selects the next high-impact domain in rotation (or --domain override).
3. Resolves curated high-impact seed DOIs for that domain if not yet in atlas,
   AND picks unexpanded high-cited frontier papers in that domain.
4. Queries OpenAlex API (batched, polite rate limit) for backward referenced_works,
   filtering to strictly earlier/same-year high-cited foundational ancestors.
5. APPENDS only new nodes/edges to the corresponding JSONL shard files.
6. Rebuilds atlas/index.json, atlas/human_thought_atlas.json, and docs/index.html.
7. Runs scripts/verify_pr.py to confirm 100% schema/chronology/append-only PASS.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_DIR = os.path.join(REPO_ROOT, "atlas")
SHARDS_DIR = os.path.join(ATLAS_DIR, "shards")
HISTORY_PATH = os.path.join(ATLAS_DIR, "crawl_history.jsonl")
DOCS_HTML = os.path.join(REPO_ROOT, "docs", "index.html")
VERIFY_SCRIPT = os.path.join(REPO_ROOT, "scripts", "verify_pr.py")

HEADERS = {"User-Agent": "IngenuityCommonsAtlas/0.2 (https://triza.cn; mailto:liuwy@zgclab.edu.cn)"}

# Rotating high-impact domains + iconic landmark seed DOIs to inject gradually across rounds
DOMAIN_ROTATION = [
    (
        "Computing & AI",
        [
            ("10.1038/nature16961", "AlphaGo: Mastering the game of Go with deep neural networks"),
            ("10.1145/3065386", "ImageNet Classification with Deep Convolutional Neural Networks (AlexNet)"),
            ("10.1038/nature14236", "Human-level control through deep reinforcement learning (DQN)"),
            ("10.18653/v1/N19-1423", "BERT: Pre-training of Deep Bidirectional Transformers"),
        ],
    ),
    (
        "Physics",
        [
            ("10.1103/PhysRevLett.116.061102", "Observation of Gravitational Waves from a Binary Black Hole Merger (LIGO)"),
            ("10.1016/j.physletb.2012.08.020", "Observation of a new particle in the search for the Standard Model Higgs boson (ATLAS)"),
            ("10.1103/PhysRev.47.777", "Can Quantum-Mechanical Description of Physical Reality Be Considered Complete? (EPR)"),
            ("10.1103/PhysRevLett.13.508", "Broken Symmetries and the Masses of Gauge Bosons (Higgs 1964)"),
        ],
    ),
    (
        "Biology & Medicine",
        [
            ("10.1038/nature09266", "1000 Genomes Project / Human Genetic Variation"),
            ("10.1056/NEJMoa2034577", "Safety and Efficacy of the BNT162b2 mRNA Covid-19 Vaccine"),
            ("10.1016/j.cell.2006.07.024", "Induction of Pluripotent Stem Cells (Yamanaka iPSC)"),
            ("10.1126/science.291.5507.1304", "The Sequence of the Human Genome (Venter et al.)"),
        ],
    ),
    (
        "Systems & Standards",
        [
            ("10.1145/1327452.1327492", "MapReduce: Simplified Data Processing on Large Clusters"),
            ("10.1145/1165389.945450", "The Google File System (GFS)"),
            ("10.1145/2901318.2901341", "Kubernetes / Borg Large-Scale Cluster Management"),
            ("10.1145/359340.359342", "A Method for Obtaining Digital Signatures and Public-Key Cryptosystems (RSA)"),
        ],
    ),
    (
        "Math & GameTheory",
        [
            ("10.2307/1914185", "Prospect Theory: An Analysis of Decision under Risk (Kahneman & Tversky)"),
            ("10.1126/science.185.4157.1124", "Judgment under Uncertainty: Heuristics and Biases"),
            ("10.1016/S0169-7552(98)00110-X", "The Anatomy of a Large-Scale Hypertextual Web Search Engine (PageRank)"),
            ("10.2307/1907266", "The Bargaining Problem (Nash 1950)"),
        ],
    ),
    (
        "Engineering & Hardware",
        [
            ("10.1038/35104644", "Issues and challenges facing rechargeable lithium batteries (Tarascon & Armand)"),
            ("10.1109/JPROC.1998.658762", "Cramming More Components onto Integrated Circuits (Moore's Law)"),
            ("10.1038/s41586-019-1666-5", "Quantum supremacy using a programmable superconducting processor"),
            ("10.1126/science.1102896", "Electric Field Effect in Atomically Thin Carbon Films (Graphene)"),
        ],
    ),
]


def domain_slug(domain):
    return domain.lower().replace(" & ", "_").replace(" ", "_")


def openalex_get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=14) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_by_doi(doi):
    q = urllib.parse.quote(f"https://doi.org/{doi}", safe="")
    url = f"https://api.openalex.org/works/{q}?select=id,doi,title,publication_year,cited_by_count,authorships,referenced_works"
    try:
        return openalex_get(url)
    except Exception as e:
        print(f"  [WARN] DOI fetch failed ({doi}): {e}")
        return None


def fetch_batch(oa_ids):
    if not oa_ids:
        return []
    short = [x.split("/")[-1] for x in oa_ids[:40]]
    url = f"https://api.openalex.org/works?filter=openalex:{'|'.join(short)}&per-page=40&select=id,doi,title,publication_year,cited_by_count,authorships,referenced_works"
    try:
        return openalex_get(url).get("results", [])
    except Exception as e:
        print(f"  [WARN] Batch fetch failed: {e}")
        return []


def fmt_authors(authorships):
    names = []
    for a in (authorships or [])[:3]:
        au = a.get("author") or {}
        if au.get("display_name"):
            names.append(au["display_name"])
    if not names:
        return "Unknown"
    return "; ".join(names) + (" et al." if len(authorships or []) > 3 else "")


def load_existing():
    nodes = {}
    edges = {}
    oa_to_id = {}
    doi_to_id = {}
    for fn in sorted(os.listdir(SHARDS_DIR)):
        fp = os.path.join(SHARDS_DIR, fn)
        if fn.startswith("nodes_") and fn.endswith(".jsonl"):
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    n = json.loads(line)
                    nodes[n["id"]] = n
                    if n.get("openalex_id"):
                        oa_to_id[n["openalex_id"]] = n["id"]
                    if n.get("doi"):
                        doi_to_id[n["doi"].lower()] = n["id"]
        elif fn == "edges_all.jsonl":
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    e = json.loads(line)
                    edges[(e["source"], e["target"])] = e
    return nodes, edges, oa_to_id, doi_to_id


def next_round_info(domain_override=None):
    prev_rounds = []
    if os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    prev_rounds.append(json.loads(line))
    # Initial v0.2 had 3 rounds; incremental rounds start at Round 4
    round_num = (prev_rounds[-1]["round"] + 1) if prev_rounds else 4
    rot_idx = len(prev_rounds) % len(DOMAIN_ROTATION)
    if domain_override:
        for d, seeds in DOMAIN_ROTATION:
            if d.lower() == domain_override.lower():
                return round_num, d, seeds
    d, seeds = DOMAIN_ROTATION[rot_idx]
    return round_num, d, seeds


def append_jsonl(path, objs):
    if not objs:
        return
    with open(path, "a", encoding="utf-8") as f:
        for o in objs:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")


def rebuild_index_and_explorer(nodes, edges, history_rows):
    node_list = sorted(nodes.values(), key=lambda x: (x.get("year") or 9999, x["id"]))
    edge_list = list(edges.values())

    shard_manifest = {}
    for fn in sorted(os.listdir(SHARDS_DIR)):
        if not fn.endswith(".jsonl"):
            continue
        fp = os.path.join(SHARDS_DIR, fn)
        with open(fp, "r", encoding="utf-8") as f:
            cnt = sum(1 for ln in f if ln.strip())
        shard_manifest[f"shards/{fn}"] = {
            "count": cnt,
            "bytes": os.path.getsize(fp),
            "sha256": hashlib.sha256(open(fp, "rb").read()).hexdigest()[:16],
        }

    stats = {
        "totalNodes": len(node_list),
        "totalEdges": len(edge_list),
        "curatedPillars": sum(1 for n in node_list if n["evidence_tier"] == "curated_pillar"),
        "autoCrawledNodes": sum(1 for n in node_list if n["evidence_tier"] == "E0_auto_citation_crawl"),
        "completedRounds": 3 + len(history_rows),
        "lastUpdatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    full_obj = {
        "schema": "triza.ingenuity.atlas.v0.2",
        "dataLicense": "CC BY-SA 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
        "generatedAt": stats["lastUpdatedAt"],
        "appendOnlyPolicy": "Immutable history: amendments and E0->E1-t upgrades append new records without deleting prior commits.",
        "stats": stats,
        "nodes": node_list,
        "edges": edge_list,
    }
    with open(os.path.join(ATLAS_DIR, "human_thought_atlas.json"), "w", encoding="utf-8") as f:
        json.dump(full_obj, f, ensure_ascii=False, indent=2)

    with open(os.path.join(ATLAS_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"schema": "triza.ingenuity.index.v0.2", "dataLicense": "CC BY-SA 4.0", "stats": stats, "shards": shard_manifest}, f, ensure_ascii=False, indent=2)

    # Update embedded ATLAS JSON inside docs/index.html cleanly
    if os.path.exists(DOCS_HTML):
        html = open(DOCS_HTML, "r", encoding="utf-8").read()
        marker_start = "const ATLAS = "
        marker_end = ";\nconst DOMAIN_COLORS"
        i1 = html.find(marker_start)
        i2 = html.find(marker_end)
        if i1 != -1 and i2 != -1:
            new_html = html[: i1 + len(marker_start)] + json.dumps(full_obj, ensure_ascii=False) + html[i2:]
            with open(DOCS_HTML, "w", encoding="utf-8") as f:
                f.write(new_html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default=None, help="Optional domain override")
    ap.add_argument("--max-frontier", type=int, default=6, help="Max frontier works to expand this round")
    ap.add_argument("--top-k", type=int, default=3, help="Top-K highest-cited ancestors per frontier work")
    args = ap.parse_args()

    nodes, edges, oa_to_id, doi_to_id = load_existing()
    round_num, domain, domain_seeds = next_round_info(args.domain)
    print(f"=== Incremental Crawl Round {round_num} | Domain: {domain} ===")

    new_nodes_by_domain = defaultdict(list)
    new_edges = []
    frontier_works = []  # (node_id, oa_work_dict)

    # 1. Inject up to 2 not-yet-present landmark seed DOIs for this domain
    injected = 0
    for doi, _desc in domain_seeds:
        if injected >= 2:
            break
        if doi.lower() in doi_to_id:
            continue
        w = fetch_by_doi(doi)
        if not w or not w.get("title"):
            continue
        oa_id = w["id"]
        if oa_id in oa_to_id:
            continue
        short_id = oa_id.split("/")[-1]
        nid = f"OA_{short_id}"
        node_obj = {
            "id": nid,
            "title": w["title"][:140],
            "authors": fmt_authors(w.get("authorships")),
            "year": w.get("publication_year"),
            "domain": domain,
            "tier": f"L{round_num}_HighImpactSeed",
            "doi": (w.get("doi") or "").replace("https://doi.org/", "") or doi,
            "openalex_id": oa_id,
            "cited_by_count": w.get("cited_by_count"),
            "ref_count": len(w.get("referenced_works") or []),
            "expandable": len(w.get("referenced_works") or []) > 0,
            "evidence_tier": "E0_auto_citation_crawl",
            "crawler_round": round_num,
            "summary": f"Round-{round_num} high-impact landmark seed ({domain}; cited_by={w.get('cited_by_count', 0):,}); awaiting volunteer Byline E1-t audit.",
        }
        nodes[nid] = node_obj
        oa_to_id[oa_id] = nid
        doi_to_id[doi.lower()] = nid
        new_nodes_by_domain[domain].append(node_obj)
        frontier_works.append((nid, w))
        injected += 1
        print(f"  + Seed {nid}: {node_obj['title'][:65]} ({node_obj['year']}, cited={node_obj['cited_by_count']:,})")
        time.sleep(0.15)

    # 2. Pick top unexpanded existing nodes in this domain (nodes with no incoming E0 edges yet)
    targets_with_in = {e["target"] for e in edges.values()}
    domain_candidates = [
        n for n in nodes.values()
        if n.get("domain") == domain
        and n.get("openalex_id")
        and n["id"] not in targets_with_in
        and n["id"] not in {fw[0] for fw in frontier_works}
    ]
    domain_candidates.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
    need = max(0, args.max_frontier - len(frontier_works))
    if need > 0 and domain_candidates:
        batch_oa = [c["openalex_id"] for c in domain_candidates[:need]]
        fetched = fetch_batch(batch_oa)
        for w in fetched:
            nid = oa_to_id.get(w["id"])
            if nid:
                frontier_works.append((nid, w))

    # 3. Expand backward references for each frontier work
    for child_nid, child_work in frontier_works:
        ref_ids = child_work.get("referenced_works") or []
        if not ref_ids:
            continue
        child_year = child_work.get("publication_year") or 2026
        cands = fetch_batch(ref_ids[:40])
        valid = [
            c for c in cands
            if c.get("title") and isinstance(c.get("publication_year"), int) and c["publication_year"] <= child_year
        ]
        valid.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
        for anc in valid[: args.top_k]:
            oa_id = anc["id"]
            if oa_id in oa_to_id:
                anc_nid = oa_to_id[oa_id]
            else:
                anc_nid = f"OA_{oa_id.split('/')[-1]}"
                node_obj = {
                    "id": anc_nid,
                    "title": anc["title"][:140],
                    "authors": fmt_authors(anc.get("authorships")),
                    "year": anc.get("publication_year"),
                    "domain": domain,
                    "tier": f"L{round_num}_AutoAncestor",
                    "doi": (anc.get("doi") or "").replace("https://doi.org/", "") or None,
                    "openalex_id": oa_id,
                    "cited_by_count": anc.get("cited_by_count"),
                    "ref_count": len(anc.get("referenced_works") or []),
                    "expandable": len(anc.get("referenced_works") or []) > 0,
                    "evidence_tier": "E0_auto_citation_crawl",
                    "crawler_round": round_num,
                    "summary": f"Auto-crawled Round-{round_num} foundational ancestor ({domain}; cited_by={anc.get('cited_by_count', 0):,}); awaiting volunteer Byline E1-t audit.",
                }
                nodes[anc_nid] = node_obj
                oa_to_id[oa_id] = anc_nid
                if node_obj["doi"]:
                    doi_to_id[node_obj["doi"].lower()] = anc_nid
                new_nodes_by_domain[domain].append(node_obj)

            if anc_nid != child_nid and (anc_nid, child_nid) not in edges:
                e_obj = {
                    "source": anc_nid,
                    "target": child_nid,
                    "relation": "cited_ancestor_candidate",
                    "evidence_tier": "E0_auto_citation_crawl",
                    "crawler_round": round_num,
                }
                edges[(anc_nid, child_nid)] = e_obj
                new_edges.append(e_obj)
        time.sleep(0.15)

    # 4. Append strictly to shard JSONL files (Append-Only!)
    total_new_nodes = 0
    for dom, nlist in new_nodes_by_domain.items():
        append_jsonl(os.path.join(SHARDS_DIR, f"nodes_{domain_slug(dom)}.jsonl"), nlist)
        total_new_nodes += len(nlist)
    append_jsonl(os.path.join(SHARDS_DIR, "edges_all.jsonl"), new_edges)

    # 5. Append crawl round log & rebuild index + Explorer
    round_rec = {
        "round": round_num,
        "domain": domain,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "frontier_expanded": len(frontier_works),
        "new_nodes": total_new_nodes,
        "new_edges": len(new_edges),
        "total_nodes": len(nodes),
        "total_edges": len(edges),
    }
    append_jsonl(HISTORY_PATH, [round_rec])

    hist_rows = []
    with open(HISTORY_PATH, "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                hist_rows.append(json.loads(ln))
    rebuild_index_and_explorer(nodes, edges, hist_rows)

    print(f"Round {round_num} ({domain}) COMPLETE: +{total_new_nodes} nodes, +{len(new_edges)} edges -> Total: {len(nodes)} nodes, {len(edges)} edges")

    # 6. Run verify_pr.py gate
    v = subprocess.run([sys.executable, VERIFY_SCRIPT, "--atlas-dir", ATLAS_DIR], capture_output=True, text=True)
    print(v.stdout.strip())
    if v.returncode != 0:
        print(v.stderr.strip())
        sys.exit(v.returncode)


if __name__ == "__main__":
    main()
