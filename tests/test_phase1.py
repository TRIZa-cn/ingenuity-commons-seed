import concurrent.futures as cf, sys, threading, unittest, tempfile, sqlite3, json, hmac, os
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from pathlib import Path
from contextlib import closing
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util

if not importlib.util.find_spec("cryptography"):
    raise unittest.SkipTest("install cryptography for phase1")
from phase1_log import Log, Denied, b64, stamp, signed, valid_pow, identity
from phase1_cli import prepare, save, dryrun, reveal
from phase1_http import adapter
from phase1_verify import verify
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key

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

    def legacy(self):
        with self.log.tx() as db:
            db.execute(
                "insert into tic_public_aliases(seat_id,actor_uid,tier) values(?,?,1)",
                (seat, "alice"),
            )
        x = dict(
            seat_id=seat,
            seat_pubkey_b64=I["seat_pubkey_b64"],
            bind_timestamp_utc=I["legacy_bind_timestamp_utc"],
            legacy_bind_hmac=I["legacy_bind_hmac_sha256"],
        )

        key = Key.from_private_bytes(bytes.fromhex(I["seat_ed25519_seed_hex"]))
        return dict(
            x,
            bind_sig_b64=b64(
                key.sign(
                    signed(
                        "BIND",
                        dict(
                            schema="tic.bind_auth.v1.2.1",
                            seat_id=seat,
                            seat_pubkey_b64=x["seat_pubkey_b64"],
                            bind_timestamp_utc=x["bind_timestamp_utc"],
                        ),
                    )
                )
            ),
        )

    def test_ownership(self):
        x = self.legacy()
        with self.assertRaisesRegex(Denied, "seat_requires"):
            self.log.commit(req())
        with self.assertRaisesRegex(Denied, "ownership"):
            self.log.bind(x, actor="other")
        with self.assertRaisesRegex(Denied, "invalid_signature"):
            self.log.bind(dict(x, bind_sig_b64=b64(bytes(64))), actor="alice")
        self.log.bind(
            x,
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
                return e.status, str(e)

        with cf.ThreadPoolExecutor(2) as pool:
            result = list(
                pool.map(commit, [req(), resign(dict(req(), nonce="c" * 32))])
            )
        self.assertCountEqual(result, ["tic_received", (409, "head_conflict")])
        with self.log.tx() as db:
            nonce = db.execute("select nonce from nonces").fetchone()[0]
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("delete from leaves")
        self.assertEqual(
            commit(resign(dict(req(), nonce=nonce))), (409, "replay_nonce")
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

    def test_reveal(self):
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
        record = self.log.reveal(x)
        self.assertNotIn("content_bytes_b64", record)
        self.assertNotIn("nonce", record)
        self.assertIn("trust_tier_at_reveal", record)
        with self.assertRaisesRegex(Denied, "already_revealed"):
            self.log.reveal(x)
        self.assertEqual(before, self.log.heads())

    def test_cross_batch(self):
        prev = "0" * 64
        for i in range(3):
            text = ("Round %d" % i).encode()
            rec = prepare(text, seat, secret, prev)
            self.t = stamp(rec["request"]["request_timestamp_utc"])
            r = self.log.commit(rec["request"])
            prev = rec["request"]["chain_hash"]
        pins = self.log.config()["trusted_server_pubkeys"]
        for size in [1, 3]:
            b = dict(
                schema="tic.verification_bundle.v1.2.1",
                commit_receipt=r,
                anchor_receipt=self.log.heads(size, 3),
                trusted_server_pubkeys=pins,
                content_sha256=rec["commit_payload"]["content_sha256"],
                content_bytes_b64=b64(text),
                commit_payload=rec["commit_payload"],
                salt_hex=rec["salt_hex"],
            )
            self.assertTrue(verify(b, pins))
            b["anchor_receipt"]["consistency_proof"].append("0" * 64)
            with self.assertRaises(ValueError):
                verify(b, pins)

    def test_identity(self):
        from phase1_identity import site_actor, review_eligible

        uid = "0194228a-0000-7000-8000-000000000001"
        with self.log.tx() as db:
            db.execute(
                "create table tic_actor_accounts(member_hash text,actor_uid text,active integer)"
            )
            db.execute("insert into tic_actor_accounts values(?,?,1)", ("a" * 64, uid))
        resolve = site_actor(
            lambda x: "a" * 64 if x == "valid" else "b" * 64, self.log.tx
        )
        self.assertEqual(resolve("valid"), uid)
        with self.assertRaises(PermissionError):
            resolve("other")
        x = self.legacy()
        with self.log.tx() as db:
            db.execute(
                "update tic_public_aliases set actor_uid=? where seat_id=?", (uid, seat)
            )
        self.log.bind(x, actor=resolve("valid"))
        record = dict(
            actor_uid=uid,
            verification_status="verified_commitment_and_metadata",
            trust_tier_at_reveal=identity.TRUST_TIERS[2],
        )
        self.assertTrue(review_eligible(record, identity.TRUST_TIERS[2]))
        self.assertFalse(review_eligible(record, identity.TRUST_TIERS[1]))

    def test_import(self):
        from phase1_registry import import_registry

        x = dict(
            member_hash="f" * 64,
            actor_uid=identity.generate_actor_uid(),
            seats=[seat, seat],
        )
        with self.assertRaisesRegex(Denied, "ambiguous_owner"):
            import_registry(self.log, [seat], [x])
        del x["seats"][1]
        self.assertEqual(import_registry(self.log, [seat], [x])["linked"], 1)
        with self.assertRaisesRegex(Denied, "seat_requires"):
            self.log.commit(req())
        with self.assertRaisesRegex(Denied, "already_initialized"):
            import_registry(self.log, [seat], [x])

    def test_no_reanchor(self):
        from phase1_publish import export_head

        self.log.bind(self.legacy(), actor="alice")
        self.log.commit(req())
        pins = self.log.config()["trusted_server_pubkeys"]
        head = self.log.heads()

        def no_send(*args, **kwargs):
            self.fail("unexpected request")

        self.assertIsNone(
            export_head(self.log, head, pins, self.root, None, request=no_send)
        )
        head["sth_sig_b64"] = b64(bytes(64))
        with self.assertRaises(Denied):
            export_head(self.log, head, pins, self.root, None, request=no_send)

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
        self.log.reveal(reveal(record, r, secret, None, lambda _: True))

    def test_legacy(self):
        from phase1_legacy import reserve, legacy_receipt

        copy = self.root / "old.db"
        with closing(sqlite3.connect(copy)) as db, db:
            db.execute(
                "create table idea_commit(owner text, digest text, stamp integer, raw text)"
            )
            db.execute("insert into idea_commit values('owner','digest',123,'private')")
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
        with self.assertRaises(HTTPError) as e:
            post(req())
        self.assertEqual(e.exception.code, 409)
        self.assertEqual(
            json.load(urlopen(host + "ctlog/sth"))["anchor_status"], "tic_received"
        )


if __name__ == "__main__":
    unittest.main()
