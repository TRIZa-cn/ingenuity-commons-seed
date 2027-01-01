#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Comprehensive tests for TIC Identity v2.0 (12-char GF(32) check-digit IDs, UUIDv7,
anti-impersonation HMAC seat proofs, anti-squatting, 7 academic providers & anti-Sybil)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import tic_claim_identity as tci
import tic_conflict_resolver as tcr
import tic_identity as tid


class TicIdentityV2Tests(unittest.TestCase):
    def test_v2_12char_generation_uniqueness_and_typo_detection(self):
        seen = set()
        for _ in range(500):
            wid = tid.generate_worker_id()
            self.assertTrue(wid.startswith("v-"))
            self.assertEqual(len(wid), 14)  # "v-" + 12 chars
            self.assertNotIn(wid, seen)
            seen.add(wid)
            info = tid.classify_worker_id(wid)
            self.assertTrue(info["valid"])
            self.assertEqual(info["kind"], "v2_base32_12")
            self.assertTrue(tid.verify_worker_id_checksum(wid))

        # 100% single-char substitution detection across all 12 payload positions
        sample = tid.generate_worker_id()
        payload = sample[2:]
        for pos in range(12):
            for alt in tid.BASE32_ALPHABET:
                if alt == payload[pos]:
                    continue
                mutated = "v-" + payload[:pos] + alt + payload[pos + 1:]
                self.assertFalse(tid.verify_worker_id_checksum(mutated), f"Missed single typo at pos {pos}")
                self.assertFalse(tid.classify_worker_id(mutated)["valid"])

        # 100% adjacent transposition detection
        for pos in range(11):
            if payload[pos] == payload[pos + 1]:
                continue
            swapped = "v-" + payload[:pos] + payload[pos + 1] + payload[pos] + payload[pos + 2:]
            self.assertFalse(tid.verify_worker_id_checksum(swapped), f"Missed adjacent swap at pos {pos}")

    def test_legacy_v8_exact_match_and_no_zero_padding_or_prefix_match(self):
        # All 7 grandfathered pioneers remain valid as exact legacy_v8
        for old in ("v-1c26c444", "v-3984f114", "v-477d68c9", "v-50c56c8d", "v-58ef3f30", "v-802ad9f2", "v-8e2a9ca9"):
            info = tid.classify_worker_id(old)
            self.assertTrue(info["valid"])
            self.assertEqual(info["kind"], "legacy_v8")
            # Zero-padded fake 12-char MUST be rejected!
            fake_pad = old + "0000"
            self.assertFalse(tid.classify_worker_id(fake_pad)["valid"])

        # Prefix-8 MUST NEVER match a new 12-char ID
        v12 = tid.generate_worker_id()
        prefix8 = "v-" + v12[2:10]
        self.assertFalse(tcr._same_actor(prefix8, v12))
        self.assertFalse(tcr._same_actor("v-802ad9f2", "v-802ad9f2a1b2"))

    def test_uuidv7_actor_uid_and_anti_impersonation_seat_proof(self):
        u1 = tid.generate_actor_uid(1798761600000)
        u2 = tid.generate_actor_uid(1798761600005)
        self.assertTrue(tid.is_valid_actor_uid(u1))
        self.assertTrue(tid.is_valid_actor_uid(u2))
        self.assertLess(u1, u2)  # Time-sortable!

        wid = tid.generate_worker_id()
        sec = tid.generate_seat_secret()
        fp = tid.compute_seat_fingerprint(wid, sec)
        self.assertEqual(len(fp), 64)

        bsha = "a" * 64
        ts = "2027-01-01T08:00:00+00:00"
        proof = tid.compute_seat_proof(wid, sec, bsha, ts)
        self.assertTrue(tid.verify_seat_proof(wid, sec, bsha, ts, proof))
        # Attacker with wrong secret or tampered batch/timestamp gets rejected
        self.assertFalse(tid.verify_seat_proof(wid, tid.generate_seat_secret(), bsha, ts, proof))
        self.assertFalse(tid.verify_seat_proof(wid, sec, "b" * 64, ts, proof))
        self.assertFalse(tid.verify_seat_proof(wid, sec, bsha, "2027-01-01T08:00:01+00:00", proof))

    def test_anti_squatting_reserved_handles(self):
        for bad in ("admin", "bupt", "scnu", "scholat", "orcid", "triza", "v-custom", "tic-official", "a"):
            self.assertFalse(tid.validate_custom_handle(bad)["valid"], f"Should reject reserved handle {bad}")
        ok = tid.validate_custom_handle("@alice_nlp_2027")
        self.assertTrue(ok["valid"])
        self.assertEqual(ok["handle"], "alice_nlp_2027")

    def test_orcid_iso7064_mod11_2_and_all_seven_providers(self):
        # Real ORCID valid vectors (including 'X' check digit!)
        ok1, c1, _ = tid.validate_orcid("https://orcid.org/0000-0002-1825-0097")
        self.assertTrue(ok1)
        self.assertEqual(c1, "0000-0002-1825-0097")
        ok2, c2, _ = tid.validate_orcid("0000-0002-1694-233X")
        self.assertTrue(ok2)
        self.assertEqual(c2, "0000-0002-1694-233X")
        # Invalid check digit must fail
        bad_ok, _, _ = tid.validate_orcid("0000-0002-1825-0098")
        self.assertFalse(bad_ok)

        # GitHub requires immutable numeric user ID
        gh = tid.validate_provider_identity("github", "id:12345678", {"handle": "octocat", "proof_kind": "ssh_sig", "ssh_key_fingerprint": "SHA256:" + "A" * 43})
        self.assertEqual(gh["canonical_uid"], "github:id:12345678")
        self.assertEqual(gh["display_handle"], "@octocat")
        with self.assertRaises(ValueError):
            tid.validate_provider_identity("github", "octocat")  # Missing numeric UID!

        # Bluesky ATProto immutable did:plc + academic domain handle -> L2_verified_scholar
        bs = tid.validate_provider_identity("bluesky", "did:plc:ewvi7nxzyoun6zhxrhs64oiz", {"handle": "prof.bupt.edu.cn"})
        self.assertEqual(bs["canonical_uid"], "did:plc:ewvi7nxzyoun6zhxrhs64oiz")
        self.assertTrue(bs["academic_domain_verified"])
        self.assertEqual(bs["trust_tier_on_verify"], "L2_verified_scholar")
        with self.assertRaises(ValueError):
            tid.validate_provider_identity("bluesky", "not-a-did")

        # SCHOLAT (学者网) real-name scholar & course certification
        sc = tid.validate_provider_identity("scholat", "https://www.scholat.com/ytang", {"real_name_verified": True, "course_certified": True})
        self.assertEqual(sc["canonical_uid"], "scholat:ytang")
        self.assertEqual(sc["trust_tier_on_verify"], "L2_verified_scholar")
        self.assertTrue(sc["course_certified"])

        # edu_cn & CARSI: strict academic suffix + ZERO PII in public binding record
        bsha = "c" * 64
        sec = "1" * 32
        rec_edu = tci.build_binding_record(
            handle=tid.generate_worker_id(),
            provider="edu_cn",
            account_ref="alice.zhang@scnu.edu.cn",
            batch_sha256=bsha,
            secret=sec,
        )
        serialized = json.dumps(rec_edu)
        self.assertNotIn("alice.zhang", serialized)  # ZERO PII leak!
        self.assertEqual(rec_edu["institution_domain"], "scnu.edu.cn")
        self.assertEqual(rec_edu["trust_tier_target"], "L2_verified_scholar")
        with self.assertRaises(ValueError):
            tid.validate_provider_identity("edu_cn", "someone@gmail.com")

        rec_carsi = tci.build_binding_record(
            handle=tid.generate_worker_id(),
            provider="carsi",
            account_ref="opaque-eptid-9f8e7d6c5b4a",
            institution_domain="bupt.edu.cn",
            batch_sha256=bsha,
            secret=sec,
        )
        self.assertEqual(rec_carsi["institution_domain"], "bupt.edu.cn")
        self.assertEqual(rec_carsi["trust_tier_target"], "L2_verified_scholar")

        # triza.cn (登录易)
        rec_tr = tci.build_binding_record(
            handle="v-802ad9f2",
            provider="triza.cn",
            account_ref="dengluyi-user-991",
            batch_sha256=bsha,
            secret=sec,
            custom_handle="wenyin_test",
        )
        self.assertEqual(rec_tr["alias_kind"], "legacy_v8")
        self.assertEqual(rec_tr["trust_tier_target"], "L1_registered")

    def test_cross_alias_same_actor_uid_blocks_sybil_self_corroboration(self):
        uid = tid.generate_actor_uid()
        old_alias = "v-802ad9f2"
        new_alias = tid.generate_worker_id()
        other_alias = tid.generate_worker_id()
        bsha = "d" * 64
        sec = "2" * 32

        binding = tci.build_binding_record(
            handle=new_alias,
            provider="orcid",
            account_ref="0000-0002-1825-0097",
            batch_sha256=bsha,
            secret=sec,
            actor_uid=uid,
            linked_handles=[old_alias],
        )
        with tempfile.TemporaryDirectory() as td:
            bp = Path(td) / "identity_bindings.jsonl"
            bp.write_text(json.dumps(binding) + "\n", encoding="utf-8")
            uid_map = tid.load_actor_uid_map(bp)

        nodes = {
            "OA_W1": {
                "id": "OA_W1",
                "title": "Test Landmark Paper",
                "year": 2020,
                "domain": "Computing & AI",
                "doi": "10.1000/test.1",
                "submitted_by": old_alias,
                "evidence_tier": "E0_swarm_worker",
            }
        }
        edges = {
            ("OA_W1", "OA_W2"): {
                "source": "OA_W1",
                "target": "OA_W2",
                "relation": "cites_landmark",
                "evidence_tier": "E0_swarm_worker",
                "submitted_by": old_alias,
            }
        }
        by_doi, by_title = tcr.build_reference_indexes(nodes)

        # Same actor via linked new 12-char alias -> MUST be suppressed as self_repeat!
        res_same_n = tcr.evaluate_node_collision(
            dict(nodes["OA_W1"], submitted_by=new_alias),
            nodes, by_doi, by_title,
            incoming_actor=new_alias, batch_sha256="e" * 64, actor_uid_map=uid_map,
        )
        self.assertEqual(res_same_n["action"], "self_repeat")
        self.assertIsNone(res_same_n["corroboration"])

        res_same_e = tcr.evaluate_edge_collision(
            dict(edges[("OA_W1", "OA_W2")], submitted_by=new_alias),
            edges, nodes,
            incoming_actor=new_alias, batch_sha256="e" * 64, actor_uid_map=uid_map,
        )
        self.assertEqual(res_same_e["action"], "self_repeat")
        self.assertIsNone(res_same_e["corroboration"])

        # Truly independent volunteer -> MUST corroborate!
        res_other_e = tcr.evaluate_edge_collision(
            dict(edges[("OA_W1", "OA_W2")], submitted_by=other_alias),
            edges, nodes,
            incoming_actor=other_alias, batch_sha256="f" * 64, actor_uid_map=uid_map,
        )
        self.assertEqual(res_other_e["action"], "corroborated")
        self.assertIsNotNone(res_other_e["corroboration"])

    def test_zero_padded_legacy_even_with_valid_gf32_check_is_rejected_and_named_handle_rules(self) -> None:
        # Find an 8-hex legacy ID whose zero-padded body happens to produce GF(32) check char '0'
        colliding_zero_pad = None
        for n in range(0x1000):
            hex8 = f"802a{n:04x}"
            if tid._compute_base32_check_char(hex8 + "000") == "0":
                colliding_zero_pad = f"v-{hex8}0000"
                break
        self.assertIsNotNone(colliding_zero_pad)
        # Even though GF(32) checksum happens to be '0', zero-pad guard MUST reject it first!
        c = tid.classify_worker_id(colliding_zero_pad)
        self.assertFalse(c["valid"])
        self.assertEqual(c["kind"], "rejected_zero_padded")

        # Named handles like v-mac979e-solar remain valid worker IDs, while v-* cannot be registered as @handle
        c_named = tid.classify_worker_id("v-mac979e-solar")
        self.assertTrue(c_named["valid"])
        self.assertEqual(c_named["kind"], "named_handle")
        self.assertFalse(tid.validate_custom_handle("v-mac979e-solar")["valid"])


if __name__ == "__main__":
    unittest.main()
