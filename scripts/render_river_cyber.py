"""Render the Cybersecurity Evolutionary River (docs/river-cyber.html) from the live TIC Atlas."""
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


def infer_cyber_topic(title: str, year: int) -> int:
    """Deterministic 5-track topic classifier for untagged Cybersecurity nodes."""
    t = (title or "").lower()
    if any(k in t for k in (
        "adversarial", "neural network", "model inversion", "membership inference",
        "property inference", "federated learning", "backdoor", "trojan", "poisoning",
        "large language model", "llm", "aligned language", "machine learning for computer security",
        "machine learning models that remember", "magnet:", "evasion", "deep learning",
        "watermark", "jailbreak", "prompt injection",
    )):
        if "phish" in t or "intrusion" in t or "traffic" in t:
            return 2
        return 3
    if any(k in t for k in (
        "blockchain", "ethereum", "smart contract", "defi", "bitcoin", "cryptocurrency",
        "consensus", "cloud", "cross-vm", "untrusted stores", "data possession",
        "web3", "oauth", "unicode", "smart grid", "iot",
    )):
        return 4
    if any(k in t for k in (
        "phish", "antiphish", "intrusion", "ddos", "dos ", "denial of service", "botnet",
        "worm", "traffic", "packet", "routing", "bgp", "dns", "firewall", "network",
        "internet measurement", "spam", "fraud", "web page", "url", "social engineering",
        "crowd", "captcha", "flooding", "anomaly detection", "cyber threat", "malware",
        "heartbleed", "authentication",
    )):
        return 2
    if any(k in t for k in (
        "spectre", "meltdown", "speculative", "rowhammer", "dram", "memory", "fuzz",
        "overflow", "control-flow", "cfi", "android", "permission", "kernel", "vmm",
        "hypervisor", "virtual machine", "confinement", "timing", "side-channel",
        "side channel", "covert channel", "subnormal", "floating point", "hardware",
        "cpu", "cache", "sgx", "enclave", "binary", "static analysis", "vulnerability",
        "exploit", "buffer", "sandbox", "rootkit", "software", "supply chain",
    )):
        return 1
    if any(k in t for k in (
        "crypt", "cipher", "secret", "signature", "public-key", "public key", "diffie",
        "rsa", "des ", "aes", "hash", "zero-knowledge", "interactive proof", "privacy",
        "private", "differential", "anonym", "oblivious", "homomorphic", "mpc",
        "multi-party", "coding", "code", "entropy", "information", "random", "privkv",
    )):
        return 0
    return 1 if year >= 2005 else 0


def render(graph: dict, date: str, output: str | Path) -> None:
    cfg = json.loads((ASSETS / "cyber_labels.json").read_text(encoding="utf-8"))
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
        is_cyber = (d == 6) or (i in foundation_ids)
        if i in tags:
            topic, short = tags[i]
        elif is_cyber:
            topic, short = infer_cyber_topic(n["title"], int(n["year"])), ""
        else:
            topic, short = -1, ""
        atlas["rows"].append([
            i, n["title"], n.get("authors") or "", int(n["year"]), d,
            int(n["cited_by_count"]) if n.get("cited_by_count") is not None else None,
            n.get("doi"), i[3:] if i.startswith("OA_W") else "", topic, short,
            n.get("summary", "") if n.get("evidence_tier") == "curated_pillar" else "",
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
    template = (ASSETS / "view_cyber.html").read_text(encoding="utf-8")
    Path(output).write_text(template.replace("__ATLAS__", data), encoding="utf-8")


if __name__ == "__main__":
    graph_data = json.loads((ROOT / "atlas/human_thought_atlas.json").read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_file = ROOT / "docs/river-cyber.html"
    render(graph_data, today, out_file)
    print(f"Rendered Cybersecurity River -> {out_file} ({out_file.stat().st_size:,} B)")
