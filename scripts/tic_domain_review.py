"""Read-only offline audit of Worker result ZIPs. No network or graph writes."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

if __package__:
    from .tic_worker import load_existing_state, review_domain
    from .tic_return import receive, read_batch
else:
    from tic_worker import load_existing_state, review_domain
    from tic_return import receive, read_batch


def audit(files):
    snapshot, _, _ = load_existing_state()
    years = {i: n.get("year") for i,n in snapshot.items()}
    batches, rejected = {}, []
    for i,path in enumerate(files,1):
        try:
            if path.is_symlink() or path.stat().st_size>5_000_000:
                raise ValueError("size")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            with tempfile.TemporaryDirectory() as tmp:
                meta,nodes,edges=read_batch(receive(path,digest,inbox=Path(tmp)))
            key=meta["batch_sha256"]
            if key in batches:
                continue
            for node in nodes:
                previous=years.setdefault(node["id"],node["year"])
                if previous!=node["year"]:
                    years[node["id"]]=None
            batches[key]=(digest,nodes,edges)
        except Exception as exc:
            rejected.append(dict(index=i,reason=type(exc).__name__))
    result=[]
    for key,(digest,nodes,edges) in batches.items():
        suggestions=[]
        for n in nodes:
            hints=review_domain(n,n["domain"])
            if hints:
                suggestions.append(dict(id=n["id"],suggested=hints))
        unresolved=[]
        for e in edges:
            a,b=years.get(e["source"]),years.get(e["target"])
            if not isinstance(a,int) or not isinstance(b,int) or a>b:
                unresolved.append(dict(source=e["source"],target=e["target"],
                                       reason="check_year" if not isinstance(a,int) or not isinstance(b,int) else "inverted"))
        result.append(dict(zip_sha256=digest,batch_sha256=key,nodes=len(nodes),edges=len(edges),
                           check_domain=suggestions,check_edges=unresolved))
    return dict(batches=result,rejected=rejected)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    paths=sorted(p for p in args.folder.glob("TIC-*.zip") if not p.name.startswith(("TIC-Worker","TIC-AUDIT-")))
    if not paths:
        parser.error("No TIC result ZIPs in this folder")
    result=audit(paths)
    print(json.dumps(result,indent=2))
    if result["rejected"]:
        raise SystemExit(1)
