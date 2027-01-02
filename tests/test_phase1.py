import base64
import concurrent.futures as cf
from contextlib import closing
from copy import deepcopy
import hmac
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey as Key,
    )
    from phase1_log import Log, Denied, b64, stamp, signed, valid_pow, identity
    from phase1_cli import prepare, save, dryrun, reveal
    from phase1_http import adapter
    from phase1_verify import verify
    import phase1_tsa as tsa

    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False

V = json.loads((ROOT / "docs/vectors/tic_rfc_0001_v1_2_1_vectors.json").read_bytes())
I = V["identities"]
seat = I["seat_id"]
secret = I["test_seat_secret_hex"]


def req(t="tv1"):
    tv = V[t]
    return dict(
        tv["req_auth_payload"],
        schema="tic.commit_request.v1.2.1",
        seat_sig_b64=tv["seat_sig_b64"],
        pow_nonce_u64=V["tv6"]["pow_nonce_u64"],
    )


def resign(x, key=None):
    a = dict(x, schema="tic.commit_auth.v1.2.1")
    a.pop("seat_sig_b64")
    a.pop("pow_nonce_u64")
    key = key or Key.from_private_bytes(bytes.fromhex(I["seat_ed25519_seed_hex"]))
    return dict(x, seat_sig_b64=b64(key.sign(signed("REQ", a))))


@unittest.skipUnless(
    HAS_CRYPTOGRAPHY, "cryptography package required for Phase 1 Ed25519 tests"
)
class Phase1(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.t = stamp(V["tv1"]["leaf_obj"]["server_received_utc"])
        self.log = Log(
            self.root / "store",
            Key.from_private_bytes(bytes.fromhex(I["server_ed25519_seed_hex"])),
            I["server_key_id"],
            lambda: self.t,
        )

    def legacy(self, tier=1):
        with self.log.tx() as db:
            db.execute(
                "insert into tic_public_aliases(seat_id,actor_uid,tier) values(?,?,?)",
                (seat, "alice", tier),
            )
        return dict(
            seat_id=seat,
            seat_pubkey_b64=I["seat_pubkey_b64"],
            bind_timestamp_utc=I["legacy_bind_timestamp_utc"],
            legacy_bind_hmac=I["legacy_bind_hmac_sha256"],
        )

    def test_ownership(self):
        x = self.legacy()
        with self.assertRaisesRegex(Denied, "seat_requires"):
            self.log.commit(req())
        with self.assertRaisesRegex(Denied, "ownership"):
            self.log.bind(x, actor="other")
        # Proof-of-possession self-signature check on bind()
        bind_auth = dict(
            schema="tic.bind_auth.v1.2.1",
            seat_id=x["seat_id"],
            seat_pubkey_b64=x["seat_pubkey_b64"],
            bind_timestamp_utc=x["bind_timestamp_utc"],
        )
        wrong_key = Key.generate()
        with self.assertRaisesRegex(Denied, "invalid_signature"):
            self.log.bind(
                dict(x, bind_sig_b64=b64(wrong_key.sign(signed("BIND", bind_auth)))),
                actor="alice",
            )
        seat_key = Key.from_private_bytes(bytes.fromhex(I["seat_ed25519_seed_hex"]))
        self.log.bind(
            dict(x, bind_sig_b64=b64(seat_key.sign(signed("BIND", bind_auth)))),
            check_legacy=lambda s, d, t, mac: hmac.compare_digest(
                identity.compute_seat_proof(s, secret, d, t), mac
            ),
        )
        key = Key.generate()
        with self.assertRaisesRegex(Denied, "pubkey_mismatch"):
            self.log.commit(
                resign(
                    dict(
                        req(), seat_pubkey_b64=b64(key.public_key().public_bytes_raw())
                    ),
                    key,
                )
            )
        with self.assertRaisesRegex(Denied, "pubkey_mismatch"):
            self.log.bind(x, actor="alice")
        self.log.commit(req())

    def test_metadata(self):
        for k in [
            "intent_class",
            "artifact_scope",
            "study_bucket_hash",
            "seat_pubkey_b64",
        ]:
            with self.assertRaisesRegex(Denied, "invalid_signature"):
                self.log.commit(dict(req(), **{k: "changed"}))
        with self.assertRaisesRegex(Denied, "chain_hash"):
            self.log.commit(resign(dict(req(), chain_hash="1" * 64)))
        self.t += 300
        with self.assertRaisesRegex(Denied, "timestamp"):
            self.log.commit(req())

    def test_race(self):
        def commit(x):
            try:
                return self.log.commit(x)["status"]
            except Denied as e:
                return e.status, str(e), e.detail

        with cf.ThreadPoolExecutor(2) as pool:
            result = list(
                pool.map(commit, [req(), resign(dict(req(), nonce="c" * 32))])
            )
        self.assertCountEqual(
            result,
            [
                "tic_received",
                (409, "head_conflict", {"head_chain_hash": V["tv1"]["chain_hash"]}),
            ],
        )
        with self.log.tx() as db:
            nonce = db.execute("select nonce from nonces").fetchone()[0]
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("delete from leaves")
        self.assertEqual(
            commit(resign(dict(req(), nonce=nonce))), (409, "replay_nonce", None)
        )

    def test_quota(self):
        with self.assertRaisesRegex(Denied, "pow_required"):
            self.log.commit(dict(req(), pow_nonce_u64=None))
        with self.log.tx() as db:
            db.execute("insert into budget values('2027-01-01',2500)")
        self.assertEqual(self.log.config()["l0_pow_bits"], 18)
        with self.log.tx() as db:
            db.execute("update budget set n=5000")
        with self.assertRaisesRegex(Denied, "exhausted"):
            self.log.commit(req())
        self.log.bind(self.legacy(), actor="alice")
        self.log.commit(req())

    def test_vector_bundle(self):
        self.log.bind(self.legacy(), actor="alice")
        r = self.log.commit(req())
        self.assertEqual(r["leaf_obj"], V["tv1"]["leaf_obj"])
        times = iter(
            [
                stamp(V["tv2"]["leaf_obj"]["server_received_utc"]),
                stamp(V["tv3"]["sth2_payload"]["sth_timestamp_utc"]),
            ]
        )
        self.log.clock = lambda: next(times)
        r = self.log.commit(req("tv2"))
        self.log.clock = lambda: self.t
        self.assertEqual(r["leaf_obj"], V["tv2"]["leaf_obj"])
        self.assertEqual(r["sth_sig_b64"], V["tv3"]["sth2_sig_b64"])
        pins = self.log.config()["trusted_server_pubkeys"]
        t = V["tv2"]
        b = dict(
            schema="tic.verification_bundle.v1.2.1",
            commit_receipt=r,
            anchor_receipt=self.log.heads(1, 2),
            trusted_server_pubkeys=pins,
            content_sha256=t["content_sha256"],
            content_bytes_b64=b64(t["content_text"].encode()),
            commit_payload=t["commit_payload"],
            salt_hex=t["salt_hex"],
        )
        self.assertTrue(verify(b, pins))
        if os.getenv("TIC_SYNTHETIC_OUT"):
            folder = Path(os.environ["TIC_SYNTHETIC_OUT"])
            for name, obj in [("bundle", b), ("pins", pins)]:
                (folder / (name + ".json")).write_text(json.dumps(obj, indent=2) + "\n")
        with self.assertRaises(ValueError):
            verify(b, pins, b"changed")
        for field in ("inclusion_proof", "consistency_proof"):
            fake = deepcopy(b)
            fake["commit_receipt" if field == "inclusion_proof" else "anchor_receipt"][
                field
            ] = ["0" * 64]
            with self.assertRaises(ValueError):
                verify(fake, pins)
        b["anchor_receipt"]["anchor_status"] = "externally_anchored"
        with self.assertRaises(ValueError):
            verify(b, pins)

    def test_multi_leaf_consistency(self):
        # Verify consistency_proof works for arbitrary 0 < m <= n (e.g., m=2 -> n=5)
        self.log.bind(self.legacy(tier="L2_verified_scholar"), actor="alice")
        prev = "0" * 64
        last_record = None
        last_receipt = None
        for idx in range(5):
            content = f"Synthetic batch idea #{idx}".encode()
            rec = prepare(content, seat, secret, prev=prev)
            self.t = stamp(rec["request"]["request_timestamp_utc"])
            r = self.log.commit(rec["request"])
            prev = r["leaf_obj"]["chain_hash"]
            last_record = (rec, content)
            last_receipt = r
        pins = self.log.config()["trusted_server_pubkeys"]
        rec, content = last_record
        bundle = dict(
            schema="tic.verification_bundle.v1.2.1",
            commit_receipt=last_receipt,
            anchor_receipt=self.log.heads(2, 5),
            trusted_server_pubkeys=pins,
            content_sha256=rec["commit_payload"]["content_sha256"],
            commit_payload=rec["commit_payload"],
            salt_hex=rec["salt_hex"],
        )
        res = verify(bundle, pins, content)
        self.assertIn("tic_received", res)

    def test_rfc3161_witness_offline(self):
        fixture_dir = ROOT / "docs/review/rfc0001"
        bundle = json.loads((fixture_dir / "bundle_anchored_smoke.json").read_bytes())
        pins = json.loads((fixture_dir / "pins.json").read_bytes())
        ca_path = fixture_dir / "freetsa_cacert.pem"

        # 1. Valid real FreeTSA .tsr passes offline verification with pinned CA
        msg = verify(bundle, pins, tsa_ca_path=ca_path)
        self.assertTrue(msg.startswith("externally_anchored:"))
        self.assertIn("independent RFC 3161 TSA witness(es) verified offline", msg)

        # 2. Missing pinned TSA CA fails closed
        with self.assertRaises(ValueError):
            verify(bundle, pins)

        # 3. Same-operator or public-git-mirror only claiming externally_anchored fails closed
        only_mirror = deepcopy(bundle)
        only_mirror["anchor_receipt"]["witnesses"] = [
            {"witness_class": "public_git_mirror", "repo": "TRIZa-cn/tic-ctlog-anchors"},
            {"witness_class": "same_operator_witness", "relay": "trizanet"},
        ]
        with self.assertRaises(ValueError):
            verify(only_mirror, pins, tsa_ca_path=ca_path)

        # 4. Tampered TSR byte fails closed
        tampered = deepcopy(bundle)
        raw_tsr = bytearray(
            base64.b64decode(tampered["anchor_receipt"]["witnesses"][0]["tsr_b64"])
        )
        raw_tsr[-1] ^= 0xFF
        tampered["anchor_receipt"]["witnesses"][0]["tsr_b64"] = base64.b64encode(
            bytes(raw_tsr)
        ).decode("ascii")
        tampered["anchor_receipt"]["witnesses"][0]["tsr_sha256"] = tsa.sha256_hex(
            bytes(raw_tsr)
        )
        with self.assertRaises(ValueError):
            verify(tampered, pins, tsa_ca_path=ca_path)

        # 5. Tampered imprint fails closed
        bad_imprint = deepcopy(bundle)
        bad_imprint["anchor_receipt"]["witnesses"][0]["imprint_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            verify(bad_imprint, pins, tsa_ca_path=ca_path)

    def test_reveal(self):
        self.log.bind(self.legacy(tier="L2_verified_scholar"), actor="alice")
        self.log.commit(req())
        before = self.log.heads()
        tv = V["tv7_reveal"]
        x = dict(
            tv["reveal_auth_payload"],
            schema="tic.reveal_request.v1.2.1",
            seat_sig_b64=tv["seat_sig_b64"],
            commit_payload=V["tv1"]["commit_payload"],
            salt_hex=V["tv1"]["salt_hex"],
        )
        self.t = stamp(x["reveal_timestamp_utc"])
        for field, new, err in [
            ("content_uri", "https://example.org", "invalid_signature"),
            ("reveal_gate_ack", {}, "gate_required"),
            (
                "reveal_gate_ack",
                dict(x["reveal_gate_ack"], double_blind_cleared=False),
                "invalid_signature",
            ),
            (
                "commit_payload",
                dict(x["commit_payload"], intent_class="prereg_protocol"),
                "metadata_mismatch",
            ),
            ("salt_hex", "1" * 64, "commitment_mismatch"),
            ("content_bytes_b64", b64(b"bad"), "content_hash"),
        ]:
            with self.assertRaisesRegex(Denied, err):
                self.log.reveal(dict(x, **{field: new}))
        rec = self.log.reveal(
            dict(x, content_bytes_b64=b64(V["tv1"]["content_text"].encode()))
        )
        self.assertEqual(rec["schema"], "tic.reveal_record.v1.2.1")
        self.assertEqual(rec["reveal_id"], "TIC-REV-20270601-000000")
        self.assertEqual(rec["actor_uid"], "alice")
        self.assertEqual(rec["trust_tier_at_reveal"], "L2_verified_scholar")
        self.assertTrue(rec["content_sha256_verified_inline"])
        self.assertEqual(
            rec["verification_status"], "verified_commitment_metadata_and_content"
        )
        self.assertTrue(rec["eligible_for_public_atlas_queue"])
        self.assertNotIn("nonce", rec)
        self.assertNotIn("content_bytes_b64", rec)
        with self.assertRaisesRegex(Denied, "already_revealed"):
            self.log.reveal(x)
        self.assertEqual(before, self.log.heads())

    def test_cli(self):
        for txt in (b"person@example.com", b"x" * 161, b"sk-1234"):
            with self.assertRaisesRegex(ValueError, "DLP"):
                prepare(txt, seat, secret)
        text = b"Synthetic idea"
        record = prepare(text, seat, secret)
        path = save(record, text, self.root / "vault")
        if os.name != "nt":
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.t = stamp(record["request"]["request_timestamp_utc"])
        r = self.log.commit(record["request"])
        with self.assertRaisesRegex(ValueError, "cancelled"):
            reveal(record, r, secret, None, lambda _: False)
        rev_rec = self.log.reveal(reveal(record, r, secret, None, lambda _: True))
        self.assertEqual(rev_rec["trust_tier_at_reveal"], "L0_anonymous")
        self.assertFalse(rev_rec["eligible_for_public_atlas_queue"])

    def test_legacy(self):
        from phase1_legacy import reserve, legacy_receipt

        copy = self.root / "old.db"
        with closing(sqlite3.connect(copy)) as db:
            db.execute(
                "create table idea_commit(owner text, digest text, stamp integer, raw text)"
            )
            db.execute("insert into idea_commit values('owner','digest',123,'private')")
            db.commit()
        before = copy.read_bytes()
        reserve(self.log, {}, [seat])
        with self.assertRaisesRegex(Denied, "seat_requires"):
            self.log.commit(req())
        with self.assertRaisesRegex(Denied, "unknown"):
            legacy_receipt(copy, "other", "digest")
        receipt = legacy_receipt(copy, "owner", "digest")
        self.assertEqual(receipt["commit_mode"], "legacy_unsalted")
        self.assertNotIn("raw", receipt)
        self.assertEqual(receipt["ranking_weight"], 0)
        self.assertEqual(copy.read_bytes(), before)

    def test_http(self):
        http = adapter(self.log)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        host = "http://127.0.0.1:%s/api/tic/" % http.server_port

        def post(x):
            return json.load(
                urlopen(
                    Request(
                        host + "commit",
                        data=json.dumps(x).encode(),
                        headers={"Content-Type": "application/json"},
                    ),
                    timeout=3,
                )
            )

        self.assertTrue(json.load(urlopen(host + "commit/config"))["isolated"])
        self.assertEqual(post(req())["status"], "tic_received")
        # Replay returns 409; fresh nonce with stale prev_chain_hash returns 409 + head_chain_hash
        with self.assertRaises(HTTPError) as e:
            post(resign(dict(req(), nonce="d" * 32)))
        self.assertEqual(e.exception.code, 409)
        err_body = json.loads(e.exception.read().decode("utf-8"))
        self.assertEqual(err_body["error"], "head_conflict")
        self.assertEqual(err_body["head_chain_hash"], V["tv1"]["chain_hash"])
        self.assertEqual(
            json.load(urlopen(host + "ctlog/sth"))["anchor_status"], "tic_received"
        )


if __name__ == "__main__":
    unittest.main()
