#!/usr/bin/env python3
"""
TRIZa Ingenuity Commons (TIC) — Central ECS Merge Coordinator (for dev71 Linux ECS)
===================================================================================
Harvests zero-conflict batches from `atlas/inbox/<worker_id>/*.jsonl`, enforces:
  1. SHA-256 manifest verification
  2. Strict chronology gate (src_year <= dst_year)
  3. Quality & 9-domain balanced quota gate (target: 10,000 nodes)
  4. Canonical deduplication into `atlas/shards/*.jsonl` & `atlas/human_thought_atlas.json`
  5. Byline contributor ledger accounting (`atlas/contributor_ledger.jsonl`)
  6. Parquet/CSR refresh + Explorer rebuild + unit tests + `verify_pr.py PASS`

Run on dev71 Linux ECS via cron/systemd every 5-10 minutes:
  python3 scripts/ecs_merge_coordinator.py --apply --push
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_DIR = REPO_ROOT / "atlas"
ATLAS_JSON = ATLAS_DIR / "human_thought_atlas.json"
SHARDS_DIR = ATLAS_DIR / "shards"
INBOX_ROOT = ATLAS_DIR / "inbox"
LEDGER_PATH = ATLAS_DIR / "contributor_ledger.jsonl"
PROCESSED_PATH = ATLAS_DIR / "inbox_processed.json"

DOMAIN_QUOTAS = {
    "Computing & AI": 1080,
    "Cybersecurity": 980,
    "World Models": 930,
    "Biology & Med": 1080,
    "Physics": 1080,
    "Math & GameTheory": 980,
    "Systems & Standards": 980,
    "Hardware": 980,
    "Chemistry & Materials": 930,
    "Humanities, Education & Policy": 980,
}


def shard_filename_for_domain(domain: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", domain.lower()).strip("_")
    return f"nodes_{slug}.jsonl"


def main() -> None:
    ap = argparse.ArgumentParser(description="TIC Central ECS Merge Coordinator")
    ap.add_argument("--apply", action="store_true", help="Apply verified inbox batches into canonical atlas")
    ap.add_argument("--push", action="store_true", help="Run tests, verify_pr, commit and push origin/main")
    args = ap.parse_args()

    if not ATLAS_JSON.exists():
        raise SystemExit(f"Missing {ATLAS_JSON}")

    atlas = json.loads(ATLAS_JSON.read_text(encoding="utf-8"))
    nodes_by_id = {n["id"]: n for n in atlas["nodes"]}
    existing_edges = {(e["source"], e["target"]) for e in atlas["edges"]}
    domain_counts = defaultdict(int)
    for n in atlas["nodes"]:
        domain_counts[n.get("domain", "Unknown")] += 1

    processed = set(json.loads(PROCESSED_PATH.read_text(encoding="utf-8"))) if PROCESSED_PATH.exists() else set()

    manifests = sorted(INBOX_ROOT.glob("*/*.manifest.json")) if INBOX_ROOT.exists() else []
    accepted_nodes: list[dict] = []
    accepted_edges: list[dict] = []
    rejected_reasons: list[str] = []
    ledger_entries: list[dict] = []

    for mpath in manifests:
        m = json.loads(mpath.read_text(encoding="utf-8"))
        bpath = mpath.with_name(m["batch_file"])
        if not bpath.exists():
            continue
        key = f"{m['worker_id']}/{m['batch_file']}:{m['batch_sha256']}"
        if key in processed:
            continue

        raw = bpath.read_text(encoding="utf-8")
        actual_sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        if actual_sha != m["batch_sha256"]:
            rejected_reasons.append(f"SHA mismatch: {bpath}")
            continue

        batch_nodes_ok = 0
        batch_edges_ok = 0
        pending_nodes: list[dict] = []
        pending_edges: list[dict] = []
        for line in raw.splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("record_type") == "node":
                pending_nodes.append(rec["data"])
            elif rec.get("record_type") == "edge":
                pending_edges.append(rec["data"])

        for n in pending_nodes:
            nid = n.get("id")
            dom = n.get("domain", "Computing & AI")
            yr = n.get("year")
            if not nid or nid in nodes_by_id or not isinstance(yr, int) or yr < 1600 or yr > 2027:
                continue
            if domain_counts[dom] >= DOMAIN_QUOTAS.get(dom, 1200):
                rejected_reasons.append(f"Quota full for {dom}: skipped {nid}")
                continue
            nodes_by_id[nid] = n
            domain_counts[dom] += 1
            accepted_nodes.append(n)
            batch_nodes_ok += 1

        for e in pending_edges:
            s, t = e.get("source"), e.get("target")
            if not s or not t or s == t or (s, t) in existing_edges:
                continue
            if s not in nodes_by_id or t not in nodes_by_id:
                continue
            sy, ty = nodes_by_id[s].get("year"), nodes_by_id[t].get("year")
            if isinstance(sy, int) and isinstance(ty, int) and sy > ty:
                rejected_reasons.append(f"Chronology violation rejected: {s}({sy}) -> {t}({ty})")
                continue
            existing_edges.add((s, t))
            accepted_edges.append(e)
            batch_edges_ok += 1

        processed.add(key)
        ledger_entries.append({
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "worker_id": m["worker_id"],
            "contributor": m.get("contributor", m["worker_id"]),
            "domain": m["domain"],
            "batch_sha256": actual_sha,
            "accepted_nodes": batch_nodes_ok,
            "accepted_edges": batch_edges_ok,
        })

    print(
        f"[COORDINATOR SUMMARY] Scanned {len(manifests)} manifests | "
        f"+{len(accepted_nodes)} nodes, +{len(accepted_edges)} edges | "
        f"rejected={len(rejected_reasons)}"
    )
    if not args.apply or (not accepted_nodes and not accepted_edges):
        return

    combined_nodes = [*atlas["nodes"], *accepted_nodes]
    combined_edges = [*atlas["edges"], *accepted_edges]
    node_map = {n["id"]: n for n in combined_nodes}
    edge_map = {(e["source"], e["target"]): e for e in combined_edges}
    if len(node_map) != len(combined_nodes) or len(edge_map) != len(combined_edges):
        raise ValueError("Duplicate IDs or parallel edges require review before writing")
    # Append-only shard writes
    by_shard: dict[str, list[dict]] = defaultdict(list)
    for n in accepted_nodes:
        by_shard[shard_filename_for_domain(n.get("domain", "Computing & AI"))].append(n)
    for sname, items in by_shard.items():
        sp = SHARDS_DIR / sname
        with sp.open("a", encoding="utf-8") as fh:
            for item in items:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    with (SHARDS_DIR / "edges_all.jsonl").open("a", encoding="utf-8") as fh:
        for e in accepted_edges:
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")

    # Update monolithic snapshot & index & contributor ledger
    from crawl_round import rebuild_index
    rebuild_index(node_map, edge_map, [{"round": atlas["stats"]["completedRounds"]}])
    PROCESSED_PATH.write_text(json.dumps(sorted(processed), indent=2) + "\n", encoding="utf-8")
    with LEDGER_PATH.open("a", encoding="utf-8") as fh:
        for entry in ledger_entries:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # Rebuild Parquet/CSR + Explorer + run all unit tests + verify_pr
    subprocess.run([sys.executable, "scripts/export_machine_first_parquet.py"], cwd=REPO_ROOT, check=True)
    subprocess.run([sys.executable, "scripts/render_explorer.py"], cwd=REPO_ROOT, check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=REPO_ROOT, check=True)

    if args.push:
        subprocess.run(["git", "add", "atlas/", "docs/index.html", "docs/river.html", "docs/explorer.html"], cwd=REPO_ROOT, check=True)
        subprocess.run(
            ["git", "commit", "-m", f"data(swarm): merge +{len(accepted_nodes)} nodes / +{len(accepted_edges)} edges via ECS coordinator"],
            cwd=REPO_ROOT,
            check=True,
        )
        subprocess.run(
            [sys.executable, "scripts/verify_pr.py", "--atlas-dir", "atlas", "--base-ref", "HEAD~1", "--repo-dir", "."],
            cwd=REPO_ROOT,
            check=True,
        )
        subprocess.run(["git", "push", "origin", "main"], cwd=REPO_ROOT, check=True)


if __name__ == "__main__":
    main()
