"""Build a self-contained, single-round TIC worker from a reviewed snapshot."""
from pathlib import Path
import hashlib
import sys,json
import zipfile

root=Path(__file__).resolve().parents[1]


def build(target):
    files={f:(root/"tools"/"tic-volunteer"/f).read_bytes() for f in ["run.py","run-key.bat","run.bat","run.sh","README.md","PLAN.md","skills/tic-volunteer/SKILL.md","check.bat"]}
    files["enable-upload.bat"]=b"@echo off\r\ncall \"%~dp0run.bat\" --upload on\r\n"
    files["check.bat"]=files["check.bat"].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    files["run.bat"]=files["run.bat"].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    for name in ["scripts/tic_domain_review.py","scripts/tic_submit.py","scripts/tic_frontier.py","scripts/tic_worker.py","scripts/tic_receipt.py","scripts/tic_budget.py","scripts/tic_identity.py","scripts/tic_claim_identity.py","scripts/tic_conflict_resolver.py","scripts/ecs_merge_coordinator.py","scripts/tic_return.py",
                 "atlas/human_thought_atlas.json"]:
        files[name]=(root/name).read_bytes()
    snapshot="atlas/human_thought_atlas.json"
    graph=json.loads(files[snapshot])
    from tic_worker import canonical_domain, DOMAIN_QUOTAS
    for node in graph["nodes"]:
        node["domain"] = canonical_domain(node["domain"])
        if node["domain"] not in DOMAIN_QUOTAS:
            raise ValueError("Unrecognized snapshot domain")
    from collections import Counter
    import re
    degree=Counter(e["target"] for e in graph["edges"])
    expanded={i for i,v in degree.items() if v>=2}
    for state in (root/"atlas/inbox").glob("*/.expanded_frontiers.json"):
        expanded.update(i for i in json.loads(state.read_text()) if isinstance(i,str) and re.fullmatch(r"OA_W[0-9]+",i))
    files["atlas/expanded_global.json"]=json.dumps(sorted(expanded)).encode()
    graph["stats"].update(totalNodes=len(graph["nodes"]),totalEdges=len(graph["edges"]))
    files[snapshot]=json.dumps(graph,ensure_ascii=False).encode()
    files["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path,data in files.items()).encode()
    with zipfile.ZipFile(target,"x") as z:
        for name,data in files.items():
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    print(hashlib.sha256(target.read_bytes()).hexdigest(),target.name)


if __name__=="__main__":
    build(Path(sys.argv[1]))
