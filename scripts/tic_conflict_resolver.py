#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TRIZa Ingenuity Commons (TIC) — Constructive Collision & Consensus Engine (v1.0)
================================================================================
Turns collisions between independent submitters (Agent <-> Agent, Human <-> Human,
and Human <-> Agent) from wasted work into structured epistemic signals:

1. Agreement across independent actors  -> Append-only Corroboration (`atlas/corroborations.jsonl`)
   - Enforces strict Independence Gate (self-repeats never reinforce).
   - Enforces Evidence Tier Anti-Inflation: E0 x E0 strengthens index stability & review
     priority without ever auto-promoting to E1-t or E2.
   - Tracks cross-actor consensus readiness (E1 x E2 alignment, E2 x E2 gold consensus).
2. Non-conflicting missing metadata     -> Metadata Enrichment candidate (`metadata_enrichment`)
   - Automatically spots missing `doi`, `field_hint`, or fuller `authors` on older nodes.
3. Disagreement across independent actors -> Structured Conflict Queue (`atlas/conflicts/conflict_queue.jsonl`)
   - `RELATION_CONFLICT` / `DIRECTION_CONFLICT` (priority 95-100): high-priority blind
     arbitration routed to `citation_e2m_arbitration` with sealed prior votes.
   - `ALIAS_DOI_CONFLICT` / `EDITION_CONFLICT` (priority 75-80): isolates ONLY the single
     conflicting node (never drops the rest of a clean batch) -> `alias_curator`.
   - `DOMAIN_DISAGREEMENT` (priority 60): routes directly to `field_review` queue.

All outputs are append-only JSONL records with deterministic IDs for idempotency.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__:
    from .tic_receipt import doi_key
    from .tic_worker import canonical_domain
else:
    from tic_receipt import doi_key
    from tic_worker import canonical_domain


CORROBORATION_SCHEMA = "tic.corroboration.v1"
CONFLICT_SCHEMA = "tic.conflict.v1"
ENRICHMENT_SCHEMA = "tic.enrichment_candidate.v1"


def normalize_title(title: str | None) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", str(title or "").lower())


def evidence_level(tier: str | None) -> str:
    """Collapse concrete evidence_tier tags into canonical epistemic levels E0 / E1 / E2."""
    t = str(tier or "").lower()
    if t.startswith("e2") or "human" in t or t == "curated_pillar" or t == "gold":
        return "E2"
    if t.startswith("e1") or "fulltext" in t:
        return "E1"
    return "E0"


def infer_actor_kind(actor_id: str | None, tier: str | None) -> str:
    """Classify submitter into 'human' vs 'agent' based on evidence tier & actor metadata."""
    lvl = evidence_level(tier)
    if lvl == "E2":
        return "human"
    aid = str(actor_id or "").lower()
    if aid.startswith("human:") or aid.startswith("reviewer:") or aid.startswith("ext_annotator"):
        return "human"
    return "agent"


def actor_pair_label(existing_kind: str, incoming_kind: str) -> str:
    pair = sorted([existing_kind, incoming_kind])
    if pair == ["agent", "agent"]:
        return "agent_vs_agent"
    if pair == ["human", "human"]:
        return "human_vs_human"
    return "human_vs_agent"


def _stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(str(p) for p in parts).encode("utf-8")
    return f"{prefix}_{hashlib.sha256(raw).hexdigest()[:16]}"


def _same_actor(
    a: str | None,
    b: str | None,
    actor_uid_map: dict[str, str] | None = None,
) -> bool:
    """Exact actor identity match (never prefix-matches 8 chars!) with optional
    cross-alias resolution via immutable actor_uid_map to block Sybil self-corroboration."""
    if not a or not b:
        return False
    na = str(a).strip().lower()
    nb = str(b).strip().lower()
    if na == nb:
        return True
    if actor_uid_map:
        ua = actor_uid_map.get(na)
        ub = actor_uid_map.get(nb)
        if ua and ub and ua == ub:
            return True
    return False


def _normalize_relation(rel: str | None) -> str:
    r = str(rel or "cites_landmark").strip().lower()
    aliases = {
        "method": "core_method",
        "method_inheritance": "core_method",
        "core_method_inheritance": "core_method",
        "background": "background_mention",
        "mention": "background_mention",
        "wrong": "invalid_or_retracted",
        "invalid_dir": "direction_inverted",
        "hold": "abstain",
    }
    return aliases.get(r, r)


def _is_generic_e0_relation(rel: str) -> bool:
    return rel in ("cites_landmark", "cites", "e0_citation", "")


def build_reference_indexes(nodes_by_id: dict[str, dict[str, Any]]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Build DOI -> node_id and normalized_title -> [node_ids] lookup indexes."""
    by_doi: dict[str, str] = {}
    by_title: dict[str, list[str]] = {}
    for nid, n in nodes_by_id.items():
        dk = doi_key(n.get("doi"))
        if dk and dk not in by_doi:
            by_doi[dk] = nid
        nt = normalize_title(n.get("title"))
        if nt and len(nt) >= 12:
            by_title.setdefault(nt, []).append(nid)
    return by_doi, by_title


def evaluate_node_collision(
    incoming: dict[str, Any],
    nodes_by_id: dict[str, dict[str, Any]],
    by_doi: dict[str, str],
    by_title: dict[str, list[str]],
    *,
    incoming_actor: str,
    batch_sha256: str,
    timestamp_utc: str | None = None,
    actor_uid_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Classify an incoming node against the canonical atlas.

    Returns a dict with:
      action: 'accept_new' | 'corroborated' | 'conflict_isolated' | 'self_repeat'
      corroboration: optional corroboration record
      conflicts: list of conflict records (domain disagreement / alias / edition)
      enrichment: optional metadata enrichment candidate record
      canonical_target_id: existing node ID if matched
    """
    ts = timestamp_utc or datetime.now(timezone.utc).isoformat()
    nid = incoming.get("id", "")
    inc_tier = incoming.get("evidence_tier", "E0_swarm_worker")
    inc_lvl = evidence_level(inc_tier)
    inc_kind = infer_actor_kind(incoming_actor, inc_tier)
    inc_dom = canonical_domain(incoming.get("domain", "Unknown"))
    inc_doi = doi_key(incoming.get("doi"))
    inc_nt = normalize_title(incoming.get("title"))
    inc_yr = incoming.get("year")

    # Case 1: Exact ID already exists in atlas
    if nid in nodes_by_id:
        existing = nodes_by_id[nid]
        ex_actor = existing.get("submitted_by") or existing.get("proposer") or f"crawl_r{existing.get('crawler_round', 0)}"
        ex_tier = existing.get("evidence_tier", "E0_auto_citation_crawl")
        ex_lvl = evidence_level(ex_tier)
        ex_kind = infer_actor_kind(ex_actor, ex_tier)
        ex_dom = canonical_domain(existing.get("domain", "Unknown"))
        pair = actor_pair_label(ex_kind, inc_kind)

        if _same_actor(ex_actor, incoming_actor, actor_uid_map):
            return {
                "action": "self_repeat",
                "canonical_target_id": nid,
                "corroboration": None,
                "conflicts": [],
                "enrichment": None,
            }

        # Check non-conflicting metadata enrichment (missing doi / field_hint / richer authors)
        enrich_fields: dict[str, Any] = {}
        if not existing.get("doi") and inc_doi:
            enrich_fields["doi"] = incoming.get("doi")
        if not existing.get("field_hint") and incoming.get("field_hint"):
            enrich_fields["field_hint"] = incoming.get("field_hint")
        if (not existing.get("authors") or existing.get("authors") == "Unknown") and incoming.get("authors"):
            enrich_fields["authors"] = incoming.get("authors")

        enrichment = None
        if enrich_fields:
            enrichment = {
                "schema": ENRICHMENT_SCHEMA,
                "enrichment_id": _stable_id("ENR", nid, incoming_actor, batch_sha256),
                "target_id": nid,
                "proposed_fields": enrich_fields,
                "proposer": incoming_actor,
                "actor_kind": inc_kind,
                "batch_sha256": batch_sha256,
                "timestamp_utc": ts,
                "status": "candidate",
            }

        conflicts: list[dict[str, Any]] = []
        if inc_dom == ex_dom:
            # Independent agreement on node identity & domain -> Corroboration!
            effect = (
                "e2_consensus_reinforcement"
                if (ex_lvl == "E2" and inc_lvl == "E2")
                else "human_agent_alignment"
                if {ex_lvl, inc_lvl} == {"E1", "E2"}
                else "index_stability_reinforcement_no_tier_promotion"
            )
            corr = {
                "schema": CORROBORATION_SCHEMA,
                "event_id": _stable_id("CORR_N", nid, incoming_actor, batch_sha256),
                "target_type": "node",
                "target_id": nid,
                "existing_actor": ex_actor,
                "corroborator": incoming_actor,
                "actor_pair": pair,
                "existing_level": ex_lvl,
                "incoming_level": inc_lvl,
                "agreed_domain": ex_dom,
                "epistemic_effect": effect,
                "auto_tier_promotion": False,  # Never silently promote via E0 collision
                "batch_sha256": batch_sha256,
                "timestamp_utc": ts,
            }
            return {
                "action": "corroborated",
                "canonical_target_id": nid,
                "corroboration": corr,
                "conflicts": conflicts,
                "enrichment": enrichment,
            }
        else:
            # Same paper ID, DIFFERENT domain assigned -> Constructive Domain Disagreement!
            priority = 80 if pair != "agent_vs_agent" else 60
            conflicts.append({
                "schema": CONFLICT_SCHEMA,
                "conflict_id": _stable_id("CONF_DOM", nid, ex_dom, inc_dom, incoming_actor),
                "conflict_type": "DOMAIN_DISAGREEMENT",
                "target_type": "node",
                "target_id": nid,
                "title": existing.get("title") or incoming.get("title"),
                "year": existing.get("year") or inc_yr,
                "actor_pair": pair,
                "priority": priority,
                "review_channel": "field_review",
                "blind_prompt_safe": True,
                "sealed_positions": [
                    {
                        "actor": ex_actor,
                        "actor_kind": ex_kind,
                        "evidence_level": ex_lvl,
                        "domain": ex_dom,
                        "field_hint": existing.get("field_hint"),
                    },
                    {
                        "actor": incoming_actor,
                        "actor_kind": inc_kind,
                        "evidence_level": inc_lvl,
                        "domain": inc_dom,
                        "field_hint": incoming.get("field_hint"),
                        "batch_sha256": batch_sha256,
                    },
                ],
                "suggested_resolution": "Route to https://triza.cn/tic/#review field_review card with hidden prior labels; apply append-only metadata_patch upon consensus.",
                "status": "open",
                "timestamp_utc": ts,
            })
            # Node identity itself is corroborated even while domain is disputed
            corr = {
                "schema": CORROBORATION_SCHEMA,
                "event_id": _stable_id("CORR_NID", nid, incoming_actor, batch_sha256),
                "target_type": "node_identity_only",
                "target_id": nid,
                "existing_actor": ex_actor,
                "corroborator": incoming_actor,
                "actor_pair": pair,
                "existing_level": ex_lvl,
                "incoming_level": inc_lvl,
                "agreed_domain": None,
                "epistemic_effect": "identity_confirmed_domain_disputed",
                "auto_tier_promotion": False,
                "batch_sha256": batch_sha256,
                "timestamp_utc": ts,
            }
            return {
                "action": "corroborated",
                "canonical_target_id": nid,
                "corroboration": corr,
                "conflicts": conflicts,
                "enrichment": enrichment,
            }

    # Case 2: Different ID, SAME DOI -> Alias conflict (isolate single node, do NOT abort batch!)
    if inc_doi and inc_doi in by_doi:
        canonical_id = by_doi[inc_doi]
        existing = nodes_by_id[canonical_id]
        ex_actor = existing.get("submitted_by") or f"crawl_r{existing.get('crawler_round', 0)}"
        pair = actor_pair_label(infer_actor_kind(ex_actor, existing.get("evidence_tier")), inc_kind)
        conflict = {
            "schema": CONFLICT_SCHEMA,
            "conflict_id": _stable_id("CONF_DOI", canonical_id, nid, inc_doi),
            "conflict_type": "ALIAS_DOI_CONFLICT",
            "target_type": "node",
            "target_id": canonical_id,
            "candidate_id": nid,
            "shared_doi": inc_doi,
            "title": existing.get("title"),
            "candidate_title": incoming.get("title"),
            "year": existing.get("year"),
            "candidate_year": inc_yr,
            "actor_pair": pair,
            "priority": 80,
            "review_channel": "alias_curator",
            "blind_prompt_safe": True,
            "sealed_positions": [
                {"actor": ex_actor, "node_id": canonical_id, "domain": existing.get("domain")},
                {"actor": incoming_actor, "node_id": nid, "domain": inc_dom, "batch_sha256": batch_sha256},
            ],
            "suggested_resolution": "Verify canonical OpenAlex/seed ID and append node_alias_merge amendment; keep rest of batch unaffected.",
            "status": "open",
            "timestamp_utc": ts,
        }
        return {
            "action": "conflict_isolated",
            "canonical_target_id": canonical_id,
            "corroboration": None,
            "conflicts": [conflict],
            "enrichment": None,
        }

    # Case 3: Different ID, SAME normalized title (same year or different edition year like OSDI 2006 vs TOCS 2008)
    if inc_nt and inc_nt in by_title:
        canonical_id = by_title[inc_nt][0]
        existing = nodes_by_id[canonical_id]
        ex_yr = existing.get("year")
        ex_actor = existing.get("submitted_by") or f"crawl_r{existing.get('crawler_round', 0)}"
        pair = actor_pair_label(infer_actor_kind(ex_actor, existing.get("evidence_tier")), inc_kind)
        ctype = "DUPLICATE_TITLE_YEAR_CONFLICT" if (ex_yr and inc_yr and int(ex_yr) == int(inc_yr)) else "EDITION_CONFLICT"
        conflict = {
            "schema": CONFLICT_SCHEMA,
            "conflict_id": _stable_id("CONF_ED", canonical_id, nid),
            "conflict_type": ctype,
            "target_type": "node",
            "target_id": canonical_id,
            "candidate_id": nid,
            "title": existing.get("title"),
            "year": ex_yr,
            "candidate_year": inc_yr,
            "existing_doi": existing.get("doi"),
            "candidate_doi": incoming.get("doi"),
            "actor_pair": pair,
            "priority": 75,
            "review_channel": "alias_curator",
            "blind_prompt_safe": True,
            "sealed_positions": [
                {"actor": ex_actor, "node_id": canonical_id, "year": ex_yr, "domain": existing.get("domain")},
                {"actor": incoming_actor, "node_id": nid, "year": inc_yr, "domain": inc_dom, "batch_sha256": batch_sha256},
            ],
            "suggested_resolution": "Confirm whether candidate is an earlier conference/preprint edition of canonical journal work; isolate until curated node_alias_merge or explicit edition link.",
            "status": "open",
            "timestamp_utc": ts,
        }
        return {
            "action": "conflict_isolated",
            "canonical_target_id": canonical_id,
            "corroboration": None,
            "conflicts": [conflict],
            "enrichment": None,
        }

    return {
        "action": "accept_new",
        "canonical_target_id": nid,
        "corroboration": None,
        "conflicts": [],
        "enrichment": None,
    }


def evaluate_edge_collision(
    incoming: dict[str, Any],
    existing_edges: dict[tuple[str, str], dict[str, Any]],
    nodes_by_id: dict[str, dict[str, Any]],
    *,
    incoming_actor: str,
    batch_sha256: str,
    timestamp_utc: str | None = None,
    actor_uid_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Classify an incoming directed edge (source -> target) against canonical edges.

    Detects:
      - Independent corroboration (same direction, compatible relation)
      - Relation disagreement (e.g., Agent core_method vs Human background_mention -> priority 100!)
      - Direction inversion conflict (incoming B -> A clashes with existing A -> B -> priority 95!)
      - Self-repeat (same actor -> ignored cleanly)
    """
    ts = timestamp_utc or datetime.now(timezone.utc).isoformat()
    s, t = incoming.get("source", ""), incoming.get("target", "")
    inc_tier = incoming.get("evidence_tier", "E0_swarm_worker")
    inc_lvl = evidence_level(inc_tier)
    inc_kind = infer_actor_kind(incoming_actor, inc_tier)
    inc_rel = _normalize_relation(incoming.get("relation"))
    edge_key_str = f"{s}->{t}"

    # Case 1: Reverse direction already exists (t -> s)
    if (t, s) in existing_edges:
        rev = existing_edges[(t, s)]
        ex_actor = rev.get("submitted_by") or "atlas_existing"
        ex_tier = rev.get("evidence_tier", "E0_auto_citation_crawl")
        ex_lvl = evidence_level(ex_tier)
        ex_kind = infer_actor_kind(ex_actor, ex_tier)
        pair = actor_pair_label(ex_kind, inc_kind)
        if _same_actor(ex_actor, incoming_actor, actor_uid_map):
            return {"action": "self_repeat", "corroboration": None, "conflicts": []}
        sy = nodes_by_id.get(s, {}).get("year")
        ty = nodes_by_id.get(t, {}).get("year")
        conflict = {
            "schema": CONFLICT_SCHEMA,
            "conflict_id": _stable_id("CONF_DIR", t, s, incoming_actor, batch_sha256),
            "conflict_type": "DIRECTION_CONFLICT",
            "target_type": "edge",
            "target_id": f"{t}->{s}",
            "opposing_edge": edge_key_str,
            "years": {s: sy, t: ty},
            "actor_pair": pair,
            "priority": 95,
            "review_channel": "citation_e2m_arbitration",
            "blind_prompt_safe": True,
            "sealed_positions": [
                {"actor": ex_actor, "actor_kind": ex_kind, "evidence_level": ex_lvl, "direction": f"{t}->{s}", "relation": rev.get("relation")},
                {"actor": incoming_actor, "actor_kind": inc_kind, "evidence_level": inc_lvl, "direction": edge_key_str, "relation": incoming.get("relation"), "batch_sha256": batch_sha256},
            ],
            "suggested_resolution": "Route to independent blind citation arbitration with original citing paragraph and publication chronology.",
            "status": "open",
            "timestamp_utc": ts,
        }
        return {"action": "conflict_isolated", "corroboration": None, "conflicts": [conflict]}

    # Case 2: Same directed edge (s -> t) already exists
    if (s, t) in existing_edges:
        ex = existing_edges[(s, t)]
        ex_actor = ex.get("submitted_by") or "atlas_existing"
        ex_tier = ex.get("evidence_tier", "E0_auto_citation_crawl")
        ex_lvl = evidence_level(ex_tier)
        ex_kind = infer_actor_kind(ex_actor, ex_tier)
        ex_rel = _normalize_relation(ex.get("relation"))
        pair = actor_pair_label(ex_kind, inc_kind)

        if _same_actor(ex_actor, incoming_actor, actor_uid_map):
            return {"action": "self_repeat", "corroboration": None, "conflicts": []}

        # Determine agreement vs substantive relation disagreement
        substantive_conflict = (
            not _is_generic_e0_relation(ex_rel)
            and not _is_generic_e0_relation(inc_rel)
            and ex_rel != inc_rel
        )

        if substantive_conflict:
            # High-value epistemic disagreement (Human vs AI or Human vs Human)!
            priority = 100 if ("human" in pair) else 85
            conflict = {
                "schema": CONFLICT_SCHEMA,
                "conflict_id": _stable_id("CONF_REL", s, t, ex_rel, inc_rel, incoming_actor),
                "conflict_type": "RELATION_CONFLICT",
                "target_type": "edge",
                "target_id": edge_key_str,
                "actor_pair": pair,
                "priority": priority,
                "review_channel": "citation_e2m_arbitration",
                "blind_prompt_safe": True,
                "sealed_positions": [
                    {"actor": ex_actor, "actor_kind": ex_kind, "evidence_level": ex_lvl, "relation": ex_rel},
                    {"actor": incoming_actor, "actor_kind": inc_kind, "evidence_level": inc_lvl, "relation": inc_rel, "batch_sha256": batch_sha256},
                ],
                "suggested_resolution": "Assign to 3rd independent blind adjudicator without leaking prior labels; award 1.0x-1.5x falsification/correction Byline credit if verified error.",
                "status": "open",
                "timestamp_utc": ts,
            }
            return {"action": "conflict_isolated", "corroboration": None, "conflicts": [conflict]}

        # Compatible or identical edge -> Independent Corroboration!
        if ex_lvl == "E2" and inc_lvl == "E2" and ex_rel == inc_rel:
            effect = "e2_dual_blind_consensus"
            review_priority_boost = 0
        elif {ex_lvl, inc_lvl} == {"E1", "E2"} and (ex_rel == inc_rel or _is_generic_e0_relation(ex_rel) or _is_generic_e0_relation(inc_rel)):
            effect = "human_agent_evidence_alignment"
            review_priority_boost = 10
        elif ex_lvl == "E0" and inc_lvl in ("E1", "E2"):
            effect = "evidence_upgrade_signal"
            review_priority_boost = 20
        else:
            effect = "e0_independent_corroboration_no_tier_promotion"
            review_priority_boost = 5

        corr = {
            "schema": CORROBORATION_SCHEMA,
            "event_id": _stable_id("CORR_E", s, t, incoming_actor, batch_sha256),
            "target_type": "edge",
            "target_id": edge_key_str,
            "existing_actor": ex_actor,
            "corroborator": incoming_actor,
            "actor_pair": pair,
            "existing_level": ex_lvl,
            "incoming_level": inc_lvl,
            "existing_relation": ex_rel,
            "incoming_relation": inc_rel,
            "epistemic_effect": effect,
            "review_priority_boost": review_priority_boost,
            "auto_tier_promotion": False,
            "batch_sha256": batch_sha256,
            "timestamp_utc": ts,
        }
        return {"action": "corroborated", "corroboration": corr, "conflicts": []}

    return {"action": "accept_new", "corroboration": None, "conflicts": []}


def append_dedup_jsonl(path: Path, records: list[dict[str, Any]], id_field: str) -> int:
    """Append records to a JSONL file strictly append-only, skipping IDs already present."""
    if not records:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                if id_field in obj:
                    seen.add(str(obj[id_field]))
            except json.JSONDecodeError:
                continue
    added = 0
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            rid = str(rec[id_field])
            if rid in seen:
                continue
            seen.add(rid)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            added += 1
    return added


def summarize_signals(
    corroborations: list[dict[str, Any]],
    conflicts: list[dict[str, Any]],
    enrichments: list[dict[str, Any]],
) -> dict[str, Any]:
    """Produce a compact epistemic summary for CLI logs, coordinator reports, and Byline ledgers."""
    return {
        "corroborations_total": len(corroborations),
        "corroborations_by_target": dict(Counter(r["target_type"] for r in corroborations)),
        "corroborations_by_pair": dict(Counter(r["actor_pair"] for r in corroborations)),
        "conflicts_total": len(conflicts),
        "conflicts_by_type": dict(Counter(r["conflict_type"] for r in conflicts)),
        "conflicts_by_channel": dict(Counter(r["review_channel"] for r in conflicts)),
        "enrichments_total": len(enrichments),
    }
