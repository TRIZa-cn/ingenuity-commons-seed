"""Render anqi-codex's TIC timeline with the same snapshot as the Explorer."""
import json
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "river"


def render(graph, date, output):
    atlas = json.loads((ASSETS / "labels.json").read_text(encoding="utf-8"))
    tags = atlas.pop("tags")
    atlas["domains"] += ["Chemistry & Materials", "Humanities, Education & Policy"]
    atlas.update(date=date, rows=[], links=[])
    seen = set()
    for n in graph["nodes"]:
        i = n["id"]
        if i in seen or not re.fullmatch("[a-zA-Z0-9_-]+", i):
            raise ValueError("Unexpected or duplicate ID")
        seen.add(i)
        d = atlas["domains"].index(n["domain"])
        topic, short = tags.get(i, (0 if d == 5 else 4 if d == 8 else -1, ""))
        if (d in (5, 8)) != (topic >= 0):
            raise ValueError("Review topic assignment for " + i)
        atlas["rows"].append([
            i, n["title"], n.get("authors") or "", int(n["year"]), d,
            int(n["cited_by_count"]) if n.get("cited_by_count") is not None else None,
            n.get("doi"), i[3:] if i.startswith("OA_W") else "", topic, short,
            n.get("summary", "") if n.get("evidence_tier") == "curated_pillar" else "",
        ])
    for e in graph["edges"]:
        if not {e["source"], e["target"]} <= seen:
            raise ValueError("Unresolved endpoint")
        tier = {"curated_pillar": 2, "E1-t_curated_landmark": 3,
                "E1-t_fulltext_audited": 1}.get(e.get("evidence_tier"), 0)
        atlas["links"].append([e["source"], e["target"], tier])
    data = json.dumps(atlas, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = (ASSETS / "view.html").read_text(encoding="utf-8")
    Path(output).write_text(template.replace("__ATLAS__", data), encoding="utf-8")
