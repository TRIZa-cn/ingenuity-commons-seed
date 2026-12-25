"""
One-shot Append-Only Domain Reclassification Audit
==================================================
Audits auto-crawled nodes in nodes_cybersecurity.jsonl using OpenAlex batch API
(40 works per request -> ~5 requests total, well within Polite Pool 100k/day quota),
and appends `metadata_patch` records to atlas/amendments/domain_reclassification_20261225.jsonl
without deleting or modifying any historical shard lines.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crawl_round import ATLAS_DIR, SHARDS_DIR, classify_domain, fetch_batch, load_existing, rebuild_index, RENDER_SCRIPT, VERIFY_SCRIPT, HISTORY_PATH
import argparse
import subprocess

OUT_AMEND = os.path.join(ATLAS_DIR, "amendments", "domain_reclassification_20261225.jsonl")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="Cybersecurity")
    args = ap.parse_args()
    src_dom = args.domain

    nodes, edges, oa_to_id, _ = load_existing()
    cyber_auto = [
        n for n in nodes.values()
        if n.get("domain") == src_dom
        and n.get("evidence_tier") == "E0_auto_citation_crawl"
        and n.get("openalex_id")
    ]
    print(f"Auditing {len(cyber_auto)} auto-crawled {src_dom} nodes in batches of 40...")

    os.makedirs(os.path.dirname(OUT_AMEND), exist_ok=True)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    patches = []

    for i in range(0, len(cyber_auto), 40):
        batch = cyber_auto[i : i + 40]
        works = fetch_batch([n["openalex_id"] for n in batch])
        by_oa = {w["id"]: w for w in works}
        for n in batch:
            w = by_oa.get(n["openalex_id"])
            if not w:
                continue
            true_dom = classify_domain(w, src_dom)
            if true_dom != src_dom:
                pt = (w.get("primary_topic") or {}).get("display_name") or "N/A"
                sf = ((w.get("primary_topic") or {}).get("subfield") or {}).get("display_name") or "N/A"
                am = {
                    "amendment_id": f"AM_DOM_20261225_{n['id']}",
                    "target_type": "node",
                    "target_id": n["id"],
                    "action": "metadata_patch",
                    "error_code": "E0_DOMAIN_DRIFT",
                    "old_domain": src_dom,
                    "new_domain": true_dom,
                    "reason": f"E0 crawler inherited {src_dom} tag from cross-domain citation; OpenAlex primary_topic='{pt}' (subfield='{sf}') classifies as '{true_dom}'.",
                    "evidence": {
                        "source_url": n["openalex_id"],
                        "primary_topic": pt,
                        "subfield": sf,
                        "title": n.get("title"),
                    },
                    "proposer": "ingenuity-commons-domain-auditor-v1",
                    "timestamp": ts,
                }
                patches.append(am)
        time.sleep(0.2)

    print(f"Found {len(patches)} misclassified nodes -> appending to {OUT_AMEND}")
    if patches:
        with open(OUT_AMEND, "a", encoding="utf-8") as f:
            for am in patches:
                f.write(json.dumps(am, ensure_ascii=False) + "\n")
        for am in patches[:15]:
            print(f"  * {am['target_id']}: {am['evidence']['title'][:60]} -> {am['new_domain']} ({am['evidence']['primary_topic']})")
        if len(patches) > 15:
            print(f"  ... and {len(patches) - 15} more")

    # Re-render explorer (loads amendments automatically)
    subprocess.run([sys.executable, RENDER_SCRIPT], check=True)
    # Run verify_pr.py
    subprocess.run([sys.executable, VERIFY_SCRIPT, "--atlas-dir", ATLAS_DIR], check=True)


if __name__ == "__main__":
    main()
