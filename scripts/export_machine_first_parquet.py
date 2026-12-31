"""
TIC v2.0 Machine-First Lakehouse Exporter (Parquet + DuckDB + CSR Adjacency)
============================================================================
Materializes the human-readable Append-Only JSONL truth log (`atlas/shards/` &
`experiments/cish_p0_p1_p2/p1_cross_ecosystem_results.json`) into a zero-copy,
AI-native binary representation:
  1. atlas/machine_first/nodes.parquet           (Zstd columnar node table with dense int32 IDs)
  2. atlas/machine_first/edges.parquet           (Zstd columnar directed edge table)
  3. atlas/machine_first/p1_audit_edges.parquet  (Zstd columnar full-text E1-t audit edges)
  4. atlas/machine_first/graph_csr.npz           (Zero-copy CSR/CSC adjacency arrays for ms multi-hop)
  5. atlas/machine_first/manifest.json           (Merkle root, SHA-256 digests, size & speed benchmarks)

Design principle:
  - Append-Only JSONL in Git remains the auditable immutable source of truth.
  - Parquet + CSR is the canonical Machine-First read store for AI Agents, GraphRAG,
    structural-hole discovery, and on-demand personalized human rendering.
"""

import glob
import hashlib
import json
import os
import time
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parent.parent
SHARDS = REPO / "atlas" / "shards"
OUT_DIR = REPO / "atlas" / "machine_first"
P1_PATH = REPO / "experiments" / "cish_p0_p1_p2" / "p1_cross_ecosystem_results.json"
ATLAS_JSON = REPO / "atlas" / "human_thought_atlas.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def merkle_root(hashes: list[str]) -> str:
    if not hashes:
        return hashlib.sha256(b"").hexdigest()
    layer = sorted(hashes)
    while len(layer) > 1:
        nxt = []
        for i in range(0, len(layer), 2):
            a = layer[i]
            b = layer[i + 1] if i + 1 < len(layer) else a
            nxt.append(hashlib.sha256((a + b).encode("ascii")).hexdigest())
        layer = nxt
    return layer[0]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load canonical nodes & edges from Append-Only JSONL shards (benchmark JSON load time)
    t_json_start = time.perf_counter()
    nodes_by_id = {}
    json_src_bytes = 0
    for fp in sorted(glob.glob(str(SHARDS / "nodes_*.jsonl"))):
        p = Path(fp)
        json_src_bytes += p.stat().st_size
        with open(p, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    n = json.loads(ln)
                    nodes_by_id[n["id"]] = n
    edges_path = SHARDS / "edges_all.jsonl"
    json_src_bytes += edges_path.stat().st_size
    edges_raw = []
    with open(edges_path, "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                edges_raw.append(json.loads(ln))
    t_json_ms = (time.perf_counter() - t_json_start) * 1000.0

    # Assign deterministic dense int32 indices sorted by canonical node_id
    sorted_ids = sorted(nodes_by_id.keys())
    id_to_idx = {nid: idx for idx, nid in enumerate(sorted_ids)}

    in_deg = Counter()
    out_deg = Counter()
    valid_edges = []
    for e in edges_raw:
        s = e.get("source")
        t = e.get("target")
        if s in id_to_idx and t in id_to_idx:
            out_deg[s] += 1
            in_deg[t] += 1
            valid_edges.append(e)

    # Build nodes Arrow table
    node_cols = {
        "node_idx": pa.array([id_to_idx[nid] for nid in sorted_ids], type=pa.int32()),
        "node_id": pa.array(sorted_ids, type=pa.string()),
        "title": pa.array([(nodes_by_id[nid].get("title") or "") for nid in sorted_ids], type=pa.string()),
        "year": pa.array([int(nodes_by_id[nid].get("year") or 0) for nid in sorted_ids], type=pa.int16()),
        "domain": pa.array([(nodes_by_id[nid].get("domain") or "Unknown") for nid in sorted_ids], type=pa.string()),
        "cited_by_count": pa.array([int(nodes_by_id[nid].get("cited_by_count") or 0) for nid in sorted_ids], type=pa.int32()),
        "evidence_tier": pa.array([(nodes_by_id[nid].get("evidence_tier") or "E0") for nid in sorted_ids], type=pa.string()),
        "doi": pa.array([(nodes_by_id[nid].get("doi") or "") for nid in sorted_ids], type=pa.string()),
        "in_degree": pa.array([in_deg[nid] for nid in sorted_ids], type=pa.int32()),
        "out_degree": pa.array([out_deg[nid] for nid in sorted_ids], type=pa.int32()),
        "is_leaf": pa.array([(in_deg[nid] == 0 and out_deg[nid] <= 1) for nid in sorted_ids], type=pa.bool_()),
    }
    nodes_tbl = pa.table(node_cols)
    nodes_pq = OUT_DIR / "nodes.parquet"
    pq.write_table(nodes_tbl, nodes_pq, compression="zstd", compression_level=9)

    # Build edges Arrow table + CSR arrays
    src_idx = np.array([id_to_idx[e["source"]] for e in valid_edges], dtype=np.int32)
    dst_idx = np.array([id_to_idx[e["target"]] for e in valid_edges], dtype=np.int32)
    e0_w = np.array([float(e.get("e0_prior_share_pct") or e.get("weight") or 0.0) for e in valid_edges], dtype=np.float32)
    e1_w = np.array([float(e.get("e1t_share_pct") or -1.0) for e in valid_edges], dtype=np.float32)

    edges_tbl = pa.table({
        "src_idx": pa.array(src_idx, type=pa.int32()),
        "dst_idx": pa.array(dst_idx, type=pa.int32()),
        "src_id": pa.array([e["source"] for e in valid_edges], type=pa.string()),
        "dst_id": pa.array([e["target"] for e in valid_edges], type=pa.string()),
        "relation": pa.array([(e.get("relation") or "cites") for e in valid_edges], type=pa.string()),
        "evidence_tier": pa.array([(e.get("evidence_tier") or "E0") for e in valid_edges], type=pa.string()),
        "e0_share_pct": pa.array(e0_w, type=pa.float32()),
        "e1t_share_pct": pa.array(e1_w, type=pa.float32()),
    })
    edges_pq = OUT_DIR / "edges.parquet"
    pq.write_table(edges_tbl, edges_pq, compression="zstd", compression_level=9)

    # Build CSR (outgoing) & CSC (incoming / predecessor lookup) zero-copy binary graph
    n_nodes = len(sorted_ids)
    out_order = np.argsort(src_idx, kind="stable")
    out_indptr = np.zeros(n_nodes + 1, dtype=np.int32)
    np.add.at(out_indptr[1:], src_idx, 1)
    np.cumsum(out_indptr, out=out_indptr)
    out_indices = dst_idx[out_order]
    out_e0 = e0_w[out_order]

    in_order = np.argsort(dst_idx, kind="stable")
    in_indptr = np.zeros(n_nodes + 1, dtype=np.int32)
    np.add.at(in_indptr[1:], dst_idx, 1)
    np.cumsum(in_indptr, out=in_indptr)
    in_indices = src_idx[in_order]
    in_e0 = e0_w[in_order]

    csr_path = OUT_DIR / "graph_csr.npz"
    np.savez_compressed(
        csr_path,
        n_nodes=np.int32(n_nodes),
        n_edges=np.int32(len(valid_edges)),
        out_indptr=out_indptr,
        out_indices=out_indices,
        out_e0=out_e0,
        in_indptr=in_indptr,
        in_indices=in_indices,
        in_e0=in_e0,
    )

    # Export P1 Full-Text Audit Edges to Parquet
    p1_raw_bytes = P1_PATH.stat().st_size if P1_PATH.exists() else 0
    p1_edges_pq = OUT_DIR / "p1_audit_edges.parquet"
    n_p1_edges = 0
    if P1_PATH.exists():
        p1 = json.loads(P1_PATH.read_text(encoding="utf-8"))
        pe = p1.get("edges", [])
        n_p1_edges = len(pe)
        p1_tbl = pa.table({
            "ecosystem": pa.array([e.get("ecosystem") or "" for e in pe], type=pa.string()),
            "domain": pa.array([e.get("domain") or "" for e in pe], type=pa.string()),
            "regime": pa.array([e.get("regime") or "" for e in pe], type=pa.string()),
            "target_id": pa.array([e.get("target_id") or "" for e in pe], type=pa.string()),
            "target_year": pa.array([int(e.get("target_year") or 0) for e in pe], type=pa.int16()),
            "source_id": pa.array([e.get("source_id") or "" for e in pe], type=pa.string()),
            "source_cited_by": pa.array([int(e.get("source_cited_by") or 0) for e in pe], type=pa.int32()),
            "total_mentions": pa.array([int(e.get("total_mentions") or 0) for e in pe], type=pa.int16()),
            "method_mentions": pa.array([int(e.get("method_mentions") or 0) for e in pe], type=pa.int16()),
            "substantive_mentions": pa.array([int(e.get("substantive_mentions") or 0) for e in pe], type=pa.int16()),
            "e0_share_pct": pa.array([float(e.get("e0_share_pct") or 0.0) for e in pe], type=pa.float32()),
            "e1t_share_pct": pa.array([float(e.get("e1t_share_pct") or 0.0) for e in pe], type=pa.float32()),
            "hollow_citation": pa.array([bool(e.get("hollow_citation")) for e in pe], type=pa.bool_()),
            "core_method_dependency": pa.array([bool(e.get("core_method_dependency")) for e in pe], type=pa.bool_()),
        })
        pq.write_table(p1_tbl, p1_edges_pq, compression="zstd", compression_level=9)

    # Benchmark Machine-First reads: DuckDB cross-domain bridge query + CSR 2-hop traversal
    con = duckdb.connect(":memory:")
    t_dq_start = time.perf_counter()
    bridge_res = con.execute(f"""
        SELECT n1.domain AS src_domain, n2.domain AS dst_domain, COUNT(*) AS bridges
        FROM read_parquet('{edges_pq.as_posix()}') e
        JOIN read_parquet('{nodes_pq.as_posix()}') n1 ON e.src_idx = n1.node_idx
        JOIN read_parquet('{nodes_pq.as_posix()}') n2 ON e.dst_idx = n2.node_idx
        WHERE n1.domain <> n2.domain
        GROUP BY 1, 2
        ORDER BY bridges DESC
        LIMIT 8
    """).fetchall()
    t_duckdb_ms = (time.perf_counter() - t_dq_start) * 1000.0

    # Benchmark CSR 2-hop neighborhood expansion across all hub nodes
    t_csr_start = time.perf_counter()
    g = np.load(csr_path)
    op, oi = g["out_indptr"], g["out_indices"]
    two_hop_total = 0
    for u in range(n_nodes):
        nbrs = oi[op[u] : op[u + 1]]
        for v in nbrs:
            two_hop_total += int(op[v + 1] - op[v])
    t_csr_ms = (time.perf_counter() - t_csr_start) * 1000.0

    # Export LOD-00 First-Principles Axioms Registry to Parquet
    fp_json_path = REPO / "atlas" / "first_principles.json"
    fp_pq = OUT_DIR / "first_principles.parquet"
    n_axioms = 0
    if fp_json_path.exists():
        fp_data = json.loads(fp_json_path.read_text(encoding="utf-8"))
        ax_rows = []
        for dom_obj in fp_data.get("domains", []):
            for ax in dom_obj.get("axioms", []):
                ax_rows.append({
                    "domain_id": dom_obj.get("domain_id", ""),
                    "domain": dom_obj.get("domain", ""),
                    "domain_zh": dom_obj.get("domain_zh", ""),
                    "axiom_id": ax.get("axiom_id", ""),
                    "name_zh": ax.get("name_zh", ""),
                    "name_en": ax.get("name_en", ""),
                    "statement_zh": ax.get("statement_zh", ""),
                    "statement_en": ax.get("statement_en", ""),
                    "formal_invariant": ax.get("formal_invariant", ""),
                    "triz_tension": ax.get("triz_tension", ""),
                })
        n_axioms = len(ax_rows)
        if ax_rows:
            fp_tbl = pa.table({k: pa.array([r[k] for r in ax_rows], type=pa.string()) for k in ax_rows[0]})
            pq.write_table(fp_tbl, fp_pq, compression="zstd", compression_level=9)

    # Compute exact file hashes & Merkle root
    artifacts = {}
    for p in (nodes_pq, edges_pq, csr_path, p1_edges_pq, fp_pq):
        if p.exists():
            artifacts[p.name] = {
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            }
    atlas_pq_bytes = artifacts["nodes.parquet"]["bytes"] + artifacts["edges.parquet"]["bytes"] + artifacts["graph_csr.npz"]["bytes"]
    atlas_json_bytes = ATLAS_JSON.stat().st_size if ATLAS_JSON.exists() else json_src_bytes
    p1_pq_bytes = artifacts.get("p1_audit_edges.parquet", {}).get("bytes", 0)

    manifest = {
        "schema": "triza.tic.machine_first_manifest.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "counts": {
            "atlas_nodes": n_nodes,
            "atlas_edges": len(valid_edges),
            "p1_fulltext_edges": n_p1_edges,
            "two_hop_paths_in_atlas": two_hop_total,
        },
        "compression_vs_json": {
            "atlas_shards_jsonl_bytes": json_src_bytes,
            "atlas_monolithic_json_bytes": atlas_json_bytes,
            "atlas_parquet_plus_csr_bytes": atlas_pq_bytes,
            "atlas_compression_ratio_vs_monolithic": round(atlas_json_bytes / max(1, atlas_pq_bytes), 2),
            "p1_json_bytes": p1_raw_bytes,
            "p1_parquet_bytes": p1_pq_bytes,
            "p1_compression_ratio": round(p1_raw_bytes / max(1, p1_pq_bytes), 2),
        },
        "latency_benchmarks_ms": {
            "parse_raw_jsonl_shards_ms": round(t_json_ms, 2),
            "duckdb_parquet_cross_domain_join_ms": round(t_duckdb_ms, 2),
            "csr_full_graph_2hop_scan_ms": round(t_csr_ms, 2),
        },
        "top_cross_domain_bridges": [
            {"src_domain": a, "dst_domain": b, "edges": int(c)} for a, b, c in bridge_res
        ],
        "artifacts": artifacts,
        "merkle_root_sha256": merkle_root([v["sha256"] for v in artifacts.values()]),
    }
    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== TIC v2.0 MACHINE-FIRST EXPORT COMPLETE ===")
    print(json.dumps({
        "counts": manifest["counts"],
        "compression_vs_json": manifest["compression_vs_json"],
        "latency_benchmarks_ms": manifest["latency_benchmarks_ms"],
        "merkle_root_sha256": manifest["merkle_root_sha256"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
