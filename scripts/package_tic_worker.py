"""Build a self-contained, single-round TIC worker from a reviewed snapshot."""
from pathlib import Path
import hashlib
import sys,json
import zipfile

root=Path(__file__).resolve().parents[1]


def build(target):
    files={f:(root/"tools"/"tic-volunteer"/f).read_bytes() for f in ["run.py","run-key.bat","run.bat","run.sh","README.md","PLAN.md","skills/tic-volunteer/SKILL.md","check.bat"]}
    files["check.bat"]=files["check.bat"].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    files["run.bat"]=files["run.bat"].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    for name in ["scripts/tic_worker.py","scripts/tic_receipt.py","scripts/tic_budget.py","scripts/ecs_merge_coordinator.py","scripts/tic_return.py",
                 "atlas/human_thought_atlas.json"]:
        files[name]=(root/name).read_bytes()
    snapshot="atlas/human_thought_atlas.json"
    graph=json.loads(files[snapshot])
    graph["stats"].update(totalNodes=len(graph["nodes"]),totalEdges=len(graph["edges"]))
    files[snapshot]=json.dumps(graph,ensure_ascii=False).encode()
    files["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path,data in files.items()).encode()
    with zipfile.ZipFile(target,"x") as z:
        for name,data in files.items():
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    print(hashlib.sha256(target.read_bytes()).hexdigest(),target.name)


if __name__=="__main__":
    build(Path(sys.argv[1]))
