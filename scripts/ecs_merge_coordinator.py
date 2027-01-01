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

Run manually in a clean disposable review branch:
  python3 scripts/ecs_merge_coordinator.py --apply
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
CORROBORATIONS_PATH = ATLAS_DIR / "corroborations.jsonl"
CONFLICT_QUEUE_PATH = ATLAS_DIR / "conflicts" / "conflict_queue.jsonl"
ENRICHMENT_PATH = ATLAS_DIR / "conflicts" / "enrichment_candidates.jsonl"

if __package__:
    from .tic_receipt import doi_key
    from .tic_worker import canonical_domain, slugify, DOMAIN_QUOTAS
    from .tic_identity import classify_worker_id, load_actor_uid_map
    from .tic_conflict_resolver import (
        append_dedup_jsonl,
        build_reference_indexes,
        evaluate_edge_collision,
        evaluate_node_collision,
        normalize_title,
        summarize_signals,
    )
else:
    from tic_receipt import doi_key
    from tic_worker import canonical_domain, slugify, DOMAIN_QUOTAS
    from tic_identity import classify_worker_id, load_actor_uid_map
    from tic_conflict_resolver import (
        append_dedup_jsonl,
        build_reference_indexes,
        evaluate_edge_collision,
        evaluate_node_collision,
        normalize_title,
        summarize_signals,
    )


def read_batch(path):
    if path.is_symlink() or path.parent.is_symlink() or path.stat().st_size > 65536:
        raise ValueError("invalid manifest path or length")
    m = json.loads(path.read_text(encoding="utf-8"))
    worker = m["worker_id"]
    if "claim_commitment" in m or "claim_scheme" in m:
        if m.get("claim_scheme")!="tic-claim-v1" or not re.fullmatch("[0-9a-f]{64}",m.get("claim_commitment","")):
            raise ValueError("invalid claim metadata")
    if set(m)-set("schema worker_id contributor domain created_at_utc batch_file batch_sha256 new_nodes new_edges missing_doi_count claim_scheme claim_commitment".split()):
        raise ValueError("unexpected manifest fields")
    name = m["batch_file"]
    if (m["schema"] != "tic.swarm_inbox_batch.v1" or m["domain"] not in DOMAIN_QUOTAS
            or not classify_worker_id(worker)["valid"]
            or slugify(worker) != path.parent.name or not re.fullmatch(r"[a-zA-Z0-9_-]+[.]jsonl",name)
            or path.name != name[:-6]+".manifest.json"):
        raise ValueError("manifest scope mismatch")
    source = path.with_name(name)
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 4_000_000:
        raise ValueError("invalid payload path or length")
    payload = source.read_bytes()
    if hashlib.sha256(payload).hexdigest() != m["batch_sha256"]:
        raise ValueError("SHA-256 mismatch")
    nodes, edges = [], []
    for line in payload.decode("utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        row = rec["data"]
        if row["submitted_by"] != worker or row["evidence_tier"] != "E0_swarm_worker":
            raise ValueError("unexpected worker or tier")
        if rec["record_type"] == "node":
            if (not re.fullmatch(r"OA_W[0-9]+",row["id"]) or row["domain"] != m["domain"]
                    or type(row["year"]) is not int or not 1600 <= row["year"] <= 2027
                    or type(row["cited_by_count"]) is not int
                    or row["cited_by_count"] < (30 if row["year"] >= 2023 else 50 if m["domain"] in ("Hardware","Humanities, Education & Policy") else 150)):
                raise ValueError("invalid work, domain, year or citation threshold")
            if isinstance(row["authors"],list):
                row["authors"] = "; ".join(row["authors"])
            if set(row)-set("id title year domain authors doi cited_by_count lod evidence_tier submitted_by summary field_hint".split()):
                raise ValueError("unexpected work fields")
            if "field_hint" in row and not re.fullmatch(r"[\w ,&/().’-]{1,120}",row["field_hint"]):
                raise ValueError("invalid field hint")
            if type(row["lod"]) is not int or row["lod"] not in (2,3) or not row["title"].strip() or any(not isinstance(row[k],str) or "<" in row[k] for k in ("authors","title","summary")):
                raise ValueError("invalid text fields")
            if row.get("doi") is not None and not re.fullmatch(r'10[.][0-9]{4,9}/[^"\s]+',row["doi"]):
                raise ValueError("invalid DOI")
            nodes.append(row)
        elif rec["record_type"] == "edge" and row["relation"]=="cites_landmark":
            if set(row)!=set("source target relation evidence_tier submitted_by".split()):
                raise ValueError("unexpected edge fields")
            if not all(isinstance(row[k],str) and 0<len(row[k])<=200 for k in ("source","target")):
                raise ValueError("invalid edge endpoint")
            edges.append(row)
        else:
            raise ValueError("unknown record")
    if (len(nodes),len(edges)) != (m["new_nodes"],m["new_edges"]):
        raise ValueError("count mismatch")
    if "missing_doi_count" in m and (type(m["missing_doi_count"]) is not int
            or m["missing_doi_count"] != sum(not n.get("doi") for n in nodes)):
        raise ValueError("missing DOI count mismatch")
    return m,nodes,edges


def shard_filename_for_domain(domain: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", domain.lower()).strip("_")
    return f"nodes_{slug}.jsonl"


def main() -> None:
    ap = argparse.ArgumentParser(description="TIC Central ECS Merge Coordinator")
    ap.add_argument("--apply", action="store_true", help="Apply verified inbox batches into canonical atlas")

    args = ap.parse_args()

    if args.apply:
        branch=subprocess.check_output(["git","branch","--show-current"],cwd=REPO_ROOT,text=True).strip()
        if not branch.startswith("review/") or subprocess.check_output(["git","status","--porcelain","--","atlas", "docs",":!atlas/inbox"],cwd=REPO_ROOT):
            ap.error("Use a clean isolated review/ worktree. No automatic push.")
        subprocess.run([sys.executable,"-c","import pyarrow, numpy, duckdb"],check=True)
    if not ATLAS_JSON.exists():
        raise SystemExit(f"Missing {ATLAS_JSON}")

    atlas = json.loads(ATLAS_JSON.read_text(encoding="utf-8"))
    nodes_by_id = {n["id"]: n for n in atlas["nodes"]}
    if atlas["stats"]["totalNodes"]!=len(nodes_by_id) or atlas["stats"]["totalEdges"]!=len(atlas["edges"]):
        print("REVIEW snapshot/index totals are stale")
    existing_edges = {(e["source"], e["target"]): e for e in atlas["edges"]}
    domain_counts = defaultdict(int)
    for n in atlas["nodes"]:
        domain_counts[canonical_domain(n.get("domain", "Unknown"))] += 1

    processed = set(json.loads(PROCESSED_PATH.read_text(encoding="utf-8"))) if PROCESSED_PATH.exists() else set()

    manifests = sorted(INBOX_ROOT.glob("*/*.manifest.json")) if INBOX_ROOT.exists() else []
    accepted_nodes: list[dict] = []
    accepted_edges: list[dict] = []
    corroborations: list[dict] = []
    conflicts: list[dict] = []
    enrichments: list[dict] = []
    rejected_reasons: list[str] = []
    ledger_entries: list[dict] = []

    by_doi, by_title = build_reference_indexes(nodes_by_id)
    actor_uid_map = load_actor_uid_map(ATLAS_DIR / "identity_bindings.jsonl")
    for mpath in manifests:
        try:
            m, pending_nodes, pending_edges = read_batch(mpath)
        except (ValueError, KeyError, TypeError, OSError, AttributeError) as error:
            rejected_reasons.append(f"{mpath.name}: {error}")
            continue
        actual_sha = m["batch_sha256"]
        worker_id = m["worker_id"]
        key = f"{worker_id}/{m['batch_file']}:{actual_sha}"
        if key in processed:
            continue
        batch_nodes_ok = batch_edges_ok = 0
        batch_corr_nodes = batch_corr_edges = 0
        batch_conflicts = batch_enrichments = 0
        now_iso = datetime.now(timezone.utc).isoformat()

        for n in pending_nodes:
            nid = n.get("id")
            dom = canonical_domain(n.get("domain", "Computing & AI"))
            yr = n.get("year")
            if not nid or not isinstance(yr, int) or yr < 1600 or yr > 2027:
                continue

            outcome = evaluate_node_collision(
                n,
                nodes_by_id,
                by_doi,
                by_title,
                incoming_actor=worker_id,
                batch_sha256=actual_sha,
                timestamp_utc=now_iso,
                actor_uid_map=actor_uid_map,
            )
            if outcome["corroboration"]:
                corroborations.append(outcome["corroboration"])
                batch_corr_nodes += 1
            if outcome["enrichment"]:
                enrichments.append(outcome["enrichment"])
                batch_enrichments += 1
            if outcome["conflicts"]:
                conflicts.extend(outcome["conflicts"])
                batch_conflicts += len(outcome["conflicts"])
            if outcome["action"] != "accept_new":
                # Corroborated, self-repeat, or single-node alias/edition isolated cleanly
                # without aborting the remaining clean nodes in the batch.
                continue

            if domain_counts[dom] >= DOMAIN_QUOTAS[dom]:
                rejected_reasons.append(f"Quota full for {dom}: skipped {nid}")
                continue
            doi = doi_key(n.get("doi"))
            if doi:
                by_doi[doi] = nid
            nt = normalize_title(n.get("title"))
            if nt and len(nt) >= 12:
                by_title.setdefault(nt, []).append(nid)
            nodes_by_id[nid] = n
            domain_counts[dom] += 1
            accepted_nodes.append(n)
            batch_nodes_ok += 1

        for e in pending_edges:
            s, t = e.get("source"), e.get("target")
            if not s or not t or s == t:
                continue
            if s not in nodes_by_id or t not in nodes_by_id:
                continue

            edge_outcome = evaluate_edge_collision(
                e,
                existing_edges,
                nodes_by_id,
                incoming_actor=worker_id,
                batch_sha256=actual_sha,
                timestamp_utc=now_iso,
                actor_uid_map=actor_uid_map,
            )
            if edge_outcome["corroboration"]:
                corroborations.append(edge_outcome["corroboration"])
                batch_corr_edges += 1
            if edge_outcome["conflicts"]:
                conflicts.extend(edge_outcome["conflicts"])
                batch_conflicts += len(edge_outcome["conflicts"])
            if edge_outcome["action"] != "accept_new":
                continue

            sy, ty = nodes_by_id[s].get("year"), nodes_by_id[t].get("year")
            if isinstance(sy, int) and isinstance(ty, int) and sy > ty:
                rejected_reasons.append(f"Chronology violation rejected: {s}({sy}) -> {t}({ty})")
                continue
            existing_edges[(s, t)] = e
            accepted_edges.append(e)
            batch_edges_ok += 1

        processed.add(key)
        ledger_entries.append({
            "timestamp_utc": now_iso,
            "worker_id": worker_id,
            "contributor": worker_id,
            "domain": m["domain"],
            "batch_sha256": actual_sha,
            "accepted_nodes": batch_nodes_ok,
            "accepted_edges": batch_edges_ok,
            "corroborated_nodes": batch_corr_nodes,
            "corroborated_edges": batch_corr_edges,
            "conflicts_opened": batch_conflicts,
            "enrichments_proposed": batch_enrichments,
        })

    sig_summary = summarize_signals(corroborations, conflicts, enrichments)
    print(
        f"[COORDINATOR SUMMARY] Scanned {len(manifests)} manifests | "
        f"+{len(accepted_nodes)} nodes, +{len(accepted_edges)} edges | "
        f"corroborations={sig_summary['corroborations_total']}, "
        f"conflicts_queued={sig_summary['conflicts_total']}, "
        f"enrichments={sig_summary['enrichments_total']} | "
        f"rejected={len(rejected_reasons)}"
    )
    for reason in rejected_reasons[:10]:
        print("REVIEW", reason)
    if rejected_reasons and args.apply:
        raise SystemExit("Rejected records need review before any writes")
    if not args.apply or (not accepted_nodes and not accepted_edges and not corroborations and not conflicts and not enrichments):
        return

    # Append-only shard writes
    by_shard: dict[str, list[dict]] = defaultdict(list)
    for n in accepted_nodes:
        by_shard[shard_filename_for_domain(n.get("domain", "Computing & AI"))].append(n)
    for sname, items in by_shard.items():
        sp = SHARDS_DIR / sname
        with sp.open("a", encoding="utf-8", newline="\n") as fh:
            for item in items:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    if accepted_edges:
        with (SHARDS_DIR / "edges_all.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
            for e in accepted_edges:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")

    # Append-only constructive collision ledgers (corroborations, conflicts, enrichments)
    append_dedup_jsonl(CORROBORATIONS_PATH, corroborations, "event_id")
    append_dedup_jsonl(CONFLICT_QUEUE_PATH, conflicts, "conflict_id")
    append_dedup_jsonl(ENRICHMENT_PATH, enrichments, "enrichment_id")

    # Update monolithic snapshot & index & contributor ledger
    from crawl_round import rebuild_index
    edges = {**existing_edges}
    rebuild_index(nodes_by_id, edges, [{"round": atlas["stats"]["completedRounds"]}])
    PROCESSED_PATH.write_text(json.dumps(sorted(processed), indent=2) + "\n", encoding="utf-8")
    with LEDGER_PATH.open("a", encoding="utf-8", newline="\n") as fh:
        for entry in ledger_entries:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # Rebuild Parquet/CSR + Explorer + run all unit tests + verify_pr
    subprocess.run([sys.executable, "scripts/export_machine_first_parquet.py"], cwd=REPO_ROOT, check=True)
    subprocess.run([sys.executable, "scripts/render_explorer.py", "--split"], cwd=REPO_ROOT, check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=REPO_ROOT, check=True)

    subprocess.run([sys.executable,"scripts/verify_pr.py","--atlas-dir","atlas"], cwd=REPO_ROOT, check=True)
    print("Review candidate ready. Review git diff and use a PR. No remote writes.")


if __name__ == "__main__":
    main()
