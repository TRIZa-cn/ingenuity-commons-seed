import json
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_edu_radar as mod  # noqa: E402


class TestEduRadarGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload_a = mod.generate_edu_radar(REPO_ROOT, generated_at_utc="2027-01-02T10:00:00Z")
        cls.payload_b = mod.generate_edu_radar(REPO_ROOT, generated_at_utc="2027-01-02T10:05:00Z")

    def test_schema_and_deterministic_content_hash(self):
        self.assertEqual(self.payload_a["schema"], "tic.edu_radar.v1")
        self.assertRegex(self.payload_a["content_sha256"], r"^[0-9a-f]{64}$")
        # Different timestamps MUST produce the exact same content_sha256
        self.assertEqual(self.payload_a["content_sha256"], self.payload_b["content_sha256"])

    def test_zero_blind_gold_leak_and_zero_pii(self):
        raw_text = json.dumps(self.payload_a, ensure_ascii=False)
        self.assertNotIn("sealed_parser_key", raw_text)
        self.assertNotIn("p1_gold_validation", raw_text)
        self.assertIsNone(re.search(r"[A-Za-z]:\\Users\\|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/", raw_text))

    def test_four_teaching_packs_populated_with_verified_cases(self):
        packs = {p["pack_id"]: p for p in self.payload_a["teaching_packs"]}
        self.assertEqual(
            set(packs.keys()),
            {
                "e0_vs_e1_arxiv_cs_ai",
                "e0_vs_e1_pmc_biomed",
                "cran_hidden_vendoring_lab",
                "evidence_ladder_and_lineagecard_workshop",
            },
        )
        self.assertGreaterEqual(packs["e0_vs_e1_arxiv_cs_ai"]["case_count"], 5)
        self.assertGreaterEqual(packs["e0_vs_e1_pmc_biomed"]["case_count"], 5)
        self.assertEqual(packs["cran_hidden_vendoring_lab"]["case_count"], 7)
        self.assertGreaterEqual(packs["evidence_ladder_and_lineagecard_workshop"]["case_count"], 6)

        # Verify arXiv & PMC divergence cases strictly contrast 0-method Top-E0 vs >=2-method Top-E1
        for pid in ("e0_vs_e1_arxiv_cs_ai", "e0_vs_e1_pmc_biomed"):
            for c in packs[pid]["cases"]:
                self.assertEqual(c["top_e0_metadata_winner"]["method_mentions"], 0)
                self.assertGreaterEqual(c["top_e1_fulltext_winner"]["method_mentions"], 2)
                self.assertNotEqual(
                    c["top_e0_metadata_winner"]["source_id"],
                    c["top_e1_fulltext_winner"]["source_id"],
                )

    def test_three_research_radar_lenses_populated(self):
        radar = self.payload_a["research_radar"]
        l1 = radar["lens1_high_leverage_unverified_hubs"]
        l2 = radar["lens2_evidence_friction_and_r1_frontiers"]
        l3 = radar["lens3_cross_domain_bridge_opportunities"]

        self.assertGreaterEqual(len(l1["priority_pool_highlights"]), 5)
        self.assertGreaterEqual(len(l1["by_domain"]), 8)
        for h in l1["global_highlights"]:
            self.assertGreaterEqual(h["total_degree"], 5)
            self.assertGreaterEqual(h["unverified_e0_pct"], 75.0)

        self.assertGreaterEqual(len(l2["r1_unlocated_edges"]), 1)
        self.assertGreaterEqual(len(l2["high_non_method_citation_papers"]), 5)

        self.assertGreaterEqual(len(l3["top_bridge_hubs"]), 5)
        for b in l3["top_bridge_hubs"]:
            self.assertGreaterEqual(b["distinct_domains_bridged"], 3)
        self.assertGreaterEqual(len(l3["under_bridged_structural_holes"]), 3)


if __name__ == "__main__":
    unittest.main()
