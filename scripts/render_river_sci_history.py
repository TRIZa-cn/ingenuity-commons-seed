"""Render the History of Science & Philosophy of Technology River (docs/river-sci-history.html)."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(__file__).resolve().parent / "river"

DOMAINS = [
    "Physics",
    "Biology & Medicine",
    "Biology & Med",
    "Systems & Standards",
    "Math & GameTheory",
    "Computing & AI",
    "Cybersecurity",
    "Engineering & Hardware",
    "World Models",
    "Hardware",
    "Chemistry & Materials",
    "Humanities, Education & Policy",
]


def infer_sci_history_topic(title: str, year: int) -> int:
    """Deterministic 5-track classifier for Humanities/History of Science nodes."""
    t = (title or "").lower()
    if any(k in t for k in (
        "china", "chinese", "needham", "museum", "museology", "李约瑟", "中国", "天学", "大哉言数", "博物馆", "史与思",
    )):
        return 4
    if any(k in t for k in (
        "technolog", "technic", "media", "clock", "tool", "instrument", "artifact", "heidegger", "stiegler",
        "技术", "媒介", "时间",
    )):
        return 2
    if any(k in t for k in (
        "philosophy", "epistemol", "paradigm", "falsif", "phenomenol", "causation", "explanation", "popper", "kuhn",
        "lakatos", "husserl", "科学哲学", "范式", "证伪", "现象学",
    )):
        return 1
    if any(k in t for k in (
        "galileo", "copernic", "newton", "greek", "aristotle", "scientific revolution", "historiograph", "astronomy",
        "natural philosophy", "希腊", "科学史", "科学革命", "什么是科学", "科学的历程", "量化",
    )):
        return 0
    return 3


def render(graph: dict, date: str, output: str | Path) -> None:
    cfg = json.loads((ASSETS / "sci_history_labels.json").read_text(encoding="utf-8"))
    foundation_ids = set(cfg["foundation_ids"])
    tags = cfg["tags"]
    atlas = {
        "domains": list(DOMAINS),
        "date": date,
        "rows": [],
        "links": [],
    }
    seen: set[str] = set()
    for n in graph["nodes"]:
        i = n["id"]
        if i in seen or not re.fullmatch(r"[a-zA-Z0-9_-]+", i):
            raise ValueError("Unexpected or duplicate ID: " + str(i))
        seen.add(i)
        d = atlas["domains"].index(n["domain"])
        is_hist = (d == 11) or (i in foundation_ids)
        if i in tags:
            topic, short = tags[i]
        elif is_hist:
            topic, short = infer_sci_history_topic(n["title"], int(n["year"])), ""
        else:
            topic, short = -1, ""
        atlas["rows"].append([
            i, n["title"], n.get("authors") or "", int(n["year"]), d,
            int(n["cited_by_count"]) if n.get("cited_by_count") is not None else None,
            n.get("doi"), i[3:] if i.startswith("OA_W") else "", topic, short,
            n.get("summary", "") if n.get("evidence_tier") in ("curated_pillar", "E1-t_curated_landmark") else "",
        ])
    for e in graph["edges"]:
        if not {e["source"], e["target"]} <= seen:
            raise ValueError("Unresolved endpoint")
        tier = {
            "curated_pillar": 2,
            "E1-t_curated_landmark": 3,
            "E1-t_fulltext_audited": 1,
        }.get(e.get("evidence_tier"), 0)
        atlas["links"].append([e["source"], e["target"], tier])

    data = json.dumps(atlas, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = (ASSETS / "view_sci_history.html").read_text(encoding="utf-8")
    Path(output).write_text(template.replace("__ATLAS__", data), encoding="utf-8")


if __name__ == "__main__":
    graph_data = json.loads((ROOT / "atlas/human_thought_atlas.json").read_text(encoding="utf-8"))
    out_path = ROOT / "docs/river-sci-history.html"
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    render(graph_data, today, out_path)
    print(f"Rendered History of Science River -> {out_path} ({out_path.stat().st_size:,} B)")
