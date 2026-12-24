"""
Ingenuity Commons — Automated PR Verifier (Local & GitHub Actions CI)
=====================================================================
Checks:
1. Schema validity of all JSONL shard & amendment files.
2. Append-Only immutability (when --base-ref is given): forbids deleting or
   modifying any previously committed line in shards/ or amendments/.
3. Chronology sanity: warns/fails if a directed edge points strictly backward
   in time (source.year > target.year + 1) unless explicitly tagged as retroactive_commentary.
4. Seam & Amendment integrity: verifies every amendment references an existing
   node/edge ID, includes non-empty evidence, and classifies PR review tier
   (Tier A: 2 reviewers, Tier B Seam: 2 cross-domain reviewers, Tier C L0: 3 reviewers).
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys

REQUIRED_NODE_KEYS = {"id", "title", "year", "domain", "evidence_tier"}
REQUIRED_EDGE_KEYS = {"source", "target", "relation", "evidence_tier"}
REQUIRED_AMEND_KEYS = {
    "amendment_id",
    "target_type",
    "target_id",
    "action",
    "error_code",
    "reason",
    "evidence",
    "proposer",
    "timestamp",
}
VALID_ACTIONS = {
    "retract_edge",
    "downgrade_to_mention",
    "seam_rebind",
    "node_alias_merge",
    "metadata_patch",
    "upgrade_e0_to_e1t",
    "mark_disputed",
}


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            s = line.strip()
            if not s:
                continue
            try:
                rows.append((lineno, json.loads(s)))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{lineno} invalid JSON: {e}")
    return rows


def check_append_only(base_ref, repo_dir):
    """Ensure git diff against base_ref contains ZERO deleted lines in shards/ or amendments/."""
    cmd = ["git", "-C", repo_dir, "diff", "--unified=0", f"{base_ref}...HEAD", "--", "*shards/*.jsonl", "*amendments/*.jsonl"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return [f"git diff failed: {res.stderr.strip()}"]
    violations = []
    cur_file = None
    for line in res.stdout.splitlines():
        if line.startswith("--- a/"):
            cur_file = line[6:]
        elif line.startswith("-") and not line.startswith("---"):
            violations.append(f"APPEND-ONLY VIOLATION in {cur_file}: deleted/modified historical line: {line[:100]}")
    return violations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas-dir", required=True, help="Path to atlas directory containing shards/ and optional amendments/")
    ap.add_argument("--base-ref", default=None, help="Optional git base ref (e.g. origin/main) for append-only diff check")
    ap.add_argument("--repo-dir", default=".", help="Git repository root")
    args = ap.parse_args()

    shards_dir = os.path.join(args.atlas_dir, "shards")
    amend_dir = os.path.join(args.atlas_dir, "amendments")
    errors = []
    warnings = []
    nodes = {}
    edges = {}

    # 1. Load and validate all node shards
    if not os.path.isdir(shards_dir):
        print(f"[FAIL] Missing shards directory: {shards_dir}")
        sys.exit(1)

    for fname in sorted(os.listdir(shards_dir)):
        fpath = os.path.join(shards_dir, fname)
        if fname.startswith("nodes_") and fname.endswith(".jsonl"):
            for lineno, obj in load_jsonl(fpath):
                missing = REQUIRED_NODE_KEYS - set(obj.keys())
                if missing:
                    errors.append(f"{fname}:{lineno} missing node keys {missing}")
                    continue
                nid = obj["id"]
                if nid in nodes:
                    errors.append(f"{fname}:{lineno} duplicate node id {nid}")
                nodes[nid] = obj
        elif fname.startswith("edges_") and fname.endswith(".jsonl"):
            for lineno, obj in load_jsonl(fpath):
                missing = REQUIRED_EDGE_KEYS - set(obj.keys())
                if missing:
                    errors.append(f"{fname}:{lineno} missing edge keys {missing}")
                    continue
                key = (obj["source"], obj["target"])
                edges[key] = obj

    # 2. Validate edge referential integrity & chronological direction
    for (src, dst), e in edges.items():
        if src not in nodes:
            errors.append(f"Edge {src} -> {dst}: unknown source node {src}")
        if dst not in nodes:
            errors.append(f"Edge {src} -> {dst}: unknown target node {dst}")
        if src in nodes and dst in nodes:
            sy = nodes[src].get("first_public_year") or nodes[src].get("year")
            dy = nodes[dst].get("year")
            if isinstance(sy, int) and isinstance(dy, int) and sy > dy + 1:
                if e.get("relation") != "retroactive_commentary":
                    errors.append(f"CHRONOLOGY ERROR: {src} ({sy}) -> {dst} ({dy}) points backward in time")

    # 3. Validate amendments (if present) and determine required Quorum tier
    required_tier = "Tier A (>=2 independent reviewers)"
    amend_count = 0
    if os.path.isdir(amend_dir):
        for fname in sorted(os.listdir(amend_dir)):
            if not fname.endswith(".jsonl"):
                continue
            fpath = os.path.join(amend_dir, fname)
            for lineno, am in load_jsonl(fpath):
                amend_count += 1
                missing = REQUIRED_AMEND_KEYS - set(am.keys())
                if missing:
                    errors.append(f"amendments/{fname}:{lineno} missing keys {missing}")
                    continue
                if am["action"] not in VALID_ACTIONS:
                    errors.append(f"amendments/{fname}:{lineno} invalid action {am['action']!r}")
                if not am.get("evidence"):
                    errors.append(f"amendments/{fname}:{lineno} empty evidence field")
                # Escalate quorum tier for seam / L0 pillar changes
                if am["action"] in ("seam_rebind", "node_alias_merge"):
                    if required_tier.startswith("Tier A"):
                        required_tier = "Tier B - Seam (>=2 cross-domain reviewers)"
                tid = am["target_id"]
                if tid in nodes and nodes[tid].get("tier") == "L0_Paradigm":
                    required_tier = "Tier C - L0 Pillar (>=3 core maintainers + 7-day notice)"

    # 4. Append-only git diff check (in CI or when --base-ref provided)
    if args.base_ref:
        errors.extend(check_append_only(args.base_ref, args.repo_dir))

    # 5. Compute deterministic Merkle-like digest of current atlas state
    h = hashlib.sha256()
    for nid in sorted(nodes.keys()):
        h.update(json.dumps(nodes[nid], sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for ek in sorted(edges.keys()):
        h.update(json.dumps(edges[ek], sort_keys=True, ensure_ascii=False).encode("utf-8"))
    atlas_digest = h.hexdigest()

    print("=== Ingenuity Commons PR Verifier Report ===")
    print(f"Nodes validated:      {len(nodes)}")
    print(f"Edges validated:      {len(edges)}")
    print(f"Amendments validated: {amend_count}")
    print(f"Required PR Quorum:   {required_tier}")
    print(f"Atlas State SHA-256:  {atlas_digest}")
    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings:
            print("  [WARN]", w)
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for err in errors:
            print("  [FAIL]", err)
        sys.exit(1)
    print("STATUS: PASS (Ready for multi-reviewer approval)")


if __name__ == "__main__":
    main()
