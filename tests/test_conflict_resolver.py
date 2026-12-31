import json
import tempfile
import unittest
from pathlib import Path

from scripts.tic_conflict_resolver import (
    append_dedup_jsonl,
    build_reference_indexes,
    evaluate_edge_collision,
    evaluate_node_collision,
    summarize_signals,
)


class ConflictResolverTest(unittest.TestCase):
    def setUp(self):
        self.nodes = {
            "OA_W100": {
                "id": "OA_W100",
                "title": "Attention Is All You Need",
                "year": 2017,
                "domain": "Computing & AI",
                "doi": "10.48550/arXiv.1706.03762",
                "evidence_tier": "E0_auto_citation_crawl",
                "submitted_by": "crawler-a",
            },
            "OA_W200": {
                "id": "OA_W200",
                "title": "Bigtable: A Distributed Storage System for Structured Data",
                "year": 2008,
                "domain": "Systems & Standards",
                "doi": "10.1145/1365815.1365816",
                "evidence_tier": "E0_swarm_worker",
                "submitted_by": "v-worker-a",
            },
            "OA_W300": {
                "id": "OA_W300",
                "title": "Evidence of Bose-Einstein Condensation in an Atomic Gas",
                "year": 1995,
                "domain": "Hardware",
                "evidence_tier": "E0_swarm_worker",
                "submitted_by": "v-worker-a",
            },
        }
        self.by_doi, self.by_title = build_reference_indexes(self.nodes)
        self.edges = {
            ("OA_W100", "OA_W200"): {
                "source": "OA_W100",
                "target": "OA_W200",
                "relation": "cites_landmark",
                "evidence_tier": "E0_swarm_worker",
                "submitted_by": "v-worker-a",
            },
            ("OA_W300", "OA_W100"): {
                "source": "OA_W300",
                "target": "OA_W100",
                "relation": "core_method",
                "evidence_tier": "E1_fulltext_anchor",
                "submitted_by": "agent-e1-parser",
            },
        }

    def test_self_repeat_never_reinforces_or_conflicts(self):
        inc = dict(self.nodes["OA_W200"], domain="Physics")
        out = evaluate_node_collision(
            inc, self.nodes, self.by_doi, self.by_title,
            incoming_actor="v-worker-a", batch_sha256="a" * 64,
        )
        self.assertEqual(out["action"], "self_repeat")
        self.assertIsNone(out["corroboration"])
        self.assertEqual(out["conflicts"], [])

        e_out = evaluate_edge_collision(
            self.edges[("OA_W100", "OA_W200")], self.edges, self.nodes,
            incoming_actor="v-worker-a", batch_sha256="a" * 64,
        )
        self.assertEqual(e_out["action"], "self_repeat")
        self.assertIsNone(e_out["corroboration"])

    def test_independent_e0_corroboration_never_inflates_tier(self):
        inc = dict(self.nodes["OA_W100"], field_hint="Computer Science", authors="Vaswani et al.")
        out = evaluate_node_collision(
            inc, self.nodes, self.by_doi, self.by_title,
            incoming_actor="v-worker-b", batch_sha256="b" * 64,
        )
        self.assertEqual(out["action"], "corroborated")
        self.assertEqual(out["corroboration"]["actor_pair"], "agent_vs_agent")
        self.assertFalse(out["corroboration"]["auto_tier_promotion"])
        self.assertEqual(out["conflicts"], [])
        # Also spotted missing field_hint & authors on OA_W100!
        self.assertIsNotNone(out["enrichment"])
        self.assertEqual(out["enrichment"]["proposed_fields"]["field_hint"], "Computer Science")

    def test_domain_disagreement_routes_to_field_review_and_enriches_doi(self):
        inc = {
            "id": "OA_W300",
            "title": "Evidence of Bose-Einstein Condensation in an Atomic Gas",
            "year": 1995,
            "domain": "Physics",
            "doi": "10.1103/PhysRevLett.75.1687",
            "field_hint": "Physics and Astronomy",
            "evidence_tier": "E0_swarm_worker",
        }
        out = evaluate_node_collision(
            inc, self.nodes, self.by_doi, self.by_title,
            incoming_actor="v-worker-b", batch_sha256="c" * 64,
        )
        self.assertEqual(out["action"], "corroborated")
        self.assertEqual(len(out["conflicts"]), 1)
        conf = out["conflicts"][0]
        self.assertEqual(conf["conflict_type"], "DOMAIN_DISAGREEMENT")
        self.assertEqual(conf["review_channel"], "field_review")
        self.assertTrue(conf["blind_prompt_safe"])
        self.assertEqual(out["enrichment"]["proposed_fields"]["doi"], "10.1103/PhysRevLett.75.1687")

    def test_doi_and_edition_conflicts_isolate_single_node(self):
        # Different ID, same DOI
        doi_dup = {
            "id": "OA_W999",
            "title": "Attention Is All You Need (mirror)",
            "year": 2017,
            "domain": "Computing & AI",
            "doi": "https://doi.org/10.48550/ARXIV.1706.03762",
            "evidence_tier": "E0_swarm_worker",
        }
        out_doi = evaluate_node_collision(
            doi_dup, self.nodes, self.by_doi, self.by_title,
            incoming_actor="v-worker-b", batch_sha256="d" * 64,
        )
        self.assertEqual(out_doi["action"], "conflict_isolated")
        self.assertEqual(out_doi["conflicts"][0]["conflict_type"], "ALIAS_DOI_CONFLICT")
        self.assertEqual(out_doi["conflicts"][0]["review_channel"], "alias_curator")

        # Different ID, same title, different year (Bigtable 2006 OSDI vs 2008 TOCS)
        ed_dup = {
            "id": "OA_W2624304035",
            "title": "Bigtable: a distributed storage system for structured data",
            "year": 2006,
            "domain": "Hardware",
            "evidence_tier": "E0_swarm_worker",
        }
        out_ed = evaluate_node_collision(
            ed_dup, self.nodes, self.by_doi, self.by_title,
            incoming_actor="v-8e2a9ca9", batch_sha256="e" * 64,
        )
        self.assertEqual(out_ed["action"], "conflict_isolated")
        self.assertEqual(out_ed["conflicts"][0]["conflict_type"], "EDITION_CONFLICT")
        self.assertEqual(out_ed["conflicts"][0]["target_id"], "OA_W200")

    def test_human_vs_agent_relation_conflict_triggers_critical_blind_arbitration(self):
        inc_edge = {
            "source": "OA_W300",
            "target": "OA_W100",
            "relation": "background",
            "evidence_tier": "E2_human_blind",
        }
        out = evaluate_edge_collision(
            inc_edge, self.edges, self.nodes,
            incoming_actor="human:ext_reviewer_1", batch_sha256="f" * 64,
        )
        self.assertEqual(out["action"], "conflict_isolated")
        conf = out["conflicts"][0]
        self.assertEqual(conf["conflict_type"], "RELATION_CONFLICT")
        self.assertEqual(conf["actor_pair"], "human_vs_agent")
        self.assertEqual(conf["priority"], 100)
        self.assertEqual(conf["review_channel"], "citation_e2m_arbitration")
        self.assertTrue(conf["blind_prompt_safe"])

    def test_direction_conflict_triggers_high_priority_arbitration(self):
        rev_edge = {
            "source": "OA_W200",
            "target": "OA_W100",
            "relation": "cites_landmark",
            "evidence_tier": "E0_swarm_worker",
        }
        out = evaluate_edge_collision(
            rev_edge, self.edges, self.nodes,
            incoming_actor="v-worker-c", batch_sha256="1" * 64,
        )
        self.assertEqual(out["action"], "conflict_isolated")
        conf = out["conflicts"][0]
        self.assertEqual(conf["conflict_type"], "DIRECTION_CONFLICT")
        self.assertEqual(conf["priority"], 95)

    def test_human_dual_blind_agreement_and_idempotent_append(self):
        edges_h = {
            ("OA_W100", "OA_W200"): {
                "source": "OA_W100",
                "target": "OA_W200",
                "relation": "core_method",
                "evidence_tier": "E2_human_blind",
                "submitted_by": "human:annotator_1",
            }
        }
        out = evaluate_edge_collision(
            {"source": "OA_W100", "target": "OA_W200", "relation": "method", "evidence_tier": "E2_human_blind"},
            edges_h, self.nodes,
            incoming_actor="human:annotator_2", batch_sha256="2" * 64,
        )
        self.assertEqual(out["action"], "corroborated")
        self.assertEqual(out["corroboration"]["actor_pair"], "human_vs_human")
        self.assertEqual(out["corroboration"]["epistemic_effect"], "e2_dual_blind_consensus")

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "corroborations.jsonl"
            n1 = append_dedup_jsonl(p, [out["corroboration"]], "event_id")
            n2 = append_dedup_jsonl(p, [out["corroboration"]], "event_id")
            self.assertEqual((n1, n2), (1, 0))
            lines = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
            self.assertEqual(len(lines), 1)
            summary = summarize_signals(lines, [], [])
            self.assertEqual(summary["corroborations_total"], 1)


if __name__ == "__main__":
    unittest.main()
