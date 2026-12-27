"""Offline structural review for the exact JSONL submitted by a contributor."""
from collections import defaultdict
from pathlib import Path
import json
if __package__:
    from .ecs_merge_coordinator import read_batch
else:
    from ecs_merge_coordinator import read_batch


def review(base, manifest):
    m, nodes, edges = read_batch(manifest)
    old = {n["id"] for n in base["nodes"]}
    current = {n["id"] for n in nodes} - old
    adjacency = defaultdict(set)
    crossing = set()
    invalid = set()
    years = {n["id"]: n["year"] for n in nodes + base["nodes"]}
    for e in edges:
        a, b = e["source"], e["target"]
        if (a == b or type(years.get(a)) is not int or type(years.get(b)) is not int
                or years[a] > years[b]):
            invalid.add((a,b))
            continue
        if (a in old) != (b in old):
            crossing.add((a,b))
        adjacency[a].add(b)
        adjacency[b].add(a)
    seen = set(old)
    stack = list(old)
    while stack:
        for n in adjacency[stack.pop()]:
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return dict(schema="tic.candidate-review.v1", worker_id=m["worker_id"],
                batch_sha256=m["batch_sha256"], attribution="unconfirmed",
                submitted_nodes=len(nodes), submitted_edges=len(edges),
                crossing_edges=len(crossing), connected=len(current & seen),
                disconnected=sorted(current-seen), invalid_edges=sorted(invalid),
                missing_doi=sorted(n["id"] for n in nodes if not n.get("doi")),
                status="awaiting-independent-review")


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("base",type=Path)
    ap.add_argument("manifest",type=Path)
    args=ap.parse_args()
    print(json.dumps(review(json.loads(args.base.read_bytes()),args.manifest),indent=2))
