"""Isolated RFC-0001 lab only. No production identity or anchor privileges."""

import base64, hashlib, hmac, json, re, sqlite3, time
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.parse import urlsplit
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import tic_identity as identity
import verify_tic_commit_vectors as v

ZERO = "0" * 64
META = "seat_id byline_version intent_class artifact_scope study_bucket_hash prev_chain_hash"
HASHES = "salted_commitment_sha256 chain_hash"
ACK = "patent_novelty_cleared double_blind_cleared public_irreversible_understood"


def subset(x, fields):
    return {k: x[k] for k in fields.split()}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def b64(b):
    return base64.b64encode(b).decode()


def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stamp(s):
    return int(
        datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
        .replace(tzinfo=timezone.utc)
        .timestamp()
    )


def signed(tag, x):
    return ("TIC-" + tag + "-V1.2.1\n" + v.jcs_dumps(x)).encode()


def salted(payload, salt):
    return sha(
        (
            "TIC-COMMIT-V1.2.1\n" + sha(v.jcs_dumps(payload).encode()) + "\n" + salt
        ).encode()
    )


def chain(x):
    return sha(
        v.jcs_dumps(
            dict(
                schema="tic.chain_link.v1.2.1",
                **subset(
                    x, "seat_id byline_version prev_chain_hash salted_commitment_sha256"
                ),
            )
        ).encode()
    )


def valid_pow(x, n, bits):
    if type(n) != int or not 0 <= n < 2**64:
        return False
    body = f"TIC-POW-V1.2.1:{x['seat_id']}:{x['salted_commitment_sha256']}:{n}"
    return int(sha(body.encode()), 16) >> (256 - bits) == 0


class Denied(Exception):
    def __init__(self, status, reason, detail=None):
        self.status = status
        self.detail = detail
        super().__init__(reason)


def need(ok, status=400, reason="bad_request", detail=None):
    if not ok:
        raise Denied(status, reason, detail)


def normalize_tier(raw):
    """Align integer (0..3) or string trust tiers with `tic_identity.TRUST_TIERS`."""
    tiers = identity.TRUST_TIERS
    if isinstance(raw, int):
        idx = max(0, min(raw, len(tiers) - 1))
        return idx, tiers[idx]
    if isinstance(raw, str) and raw in tiers:
        return tiers.index(raw), raw
    return 0, tiers[0]


def exact(d, fields):
    need(type(d) == dict and set(d) == set(fields.split()))


def un64(s):
    b = base64.b64decode(s, validate=True)
    need(b64(b) == s)
    return b


def check_sig(key, tag, obj, sig):
    try:
        Ed25519PublicKey.from_public_bytes(un64(key)).verify(
            un64(sig), signed(tag, obj)
        )
    except (InvalidSignature, ValueError, TypeError, Denied):
        raise Denied(401, "invalid_signature")


def freshness(t, now):
    need(abs(stamp(t) - now) <= 300, 401, "timestamp_out_of_window")


def metadata(x):
    seat = x["seat_id"]
    ident = identity.classify_worker_id(seat)
    need(ident["valid"] and seat == ident["canonical"])
    need(re.fullmatch(r"\d{1,5}\.\d{1,5}\.\d{1,5}", x["byline_version"], re.ASCII))
    need(
        x["intent_class"] in ("idea_milestone", "prereg_protocol")
        and x["artifact_scope"] in ("paper", "protocol_spec")
    )
    for k in (
        "prev_chain_hash",
        "chain_hash",
        "salted_commitment_sha256",
        "study_bucket_hash",
    ):
        if k == "study_bucket_hash" and x[k] is None:
            continue
        need(re.fullmatch("[a-f0-9]{64}", x[k]))


def consume(db, x, now):
    need(re.fullmatch("[0-9a-f]{32,64}", x["nonce"]))
    db.execute("delete from nonces where expires<?", (now,))
    need(
        db.execute(
            "insert or ignore into nonces values(?,?,?)",
            (x["seat_id"], x["nonce"], now + 601),
        ).rowcount,
        409,
        "replay_nonce",
    )


class Log:
    def __init__(self, file, key, keyid, clock=time.time):
        self.file, self.key, self.keyid, self.clock = file, key, keyid, clock
        with self.tx() as db:
            db.executescript("""
   CREATE TABLE IF NOT EXISTS tic_public_aliases(seat_id TEXT PRIMARY KEY,actor_uid TEXT,tier INTEGER NOT NULL DEFAULT 0);
   CREATE TABLE IF NOT EXISTS leaves(idx INTEGER PRIMARY KEY,cid TEXT UNIQUE,seat TEXT,prev TEXT,link TEXT UNIQUE,salted TEXT UNIQUE,stamp TEXT,leaf TEXT,hash TEXT,UNIQUE(seat,prev));
   CREATE TABLE IF NOT EXISTS heads(n INTEGER PRIMARY KEY,sth TEXT,sig TEXT);
   CREATE TABLE IF NOT EXISTS reveals(cid TEXT PRIMARY KEY,record TEXT);
   CREATE TABLE IF NOT EXISTS nonces(seat TEXT,nonce TEXT,expires INTEGER,PRIMARY KEY(seat,nonce));
   CREATE TABLE IF NOT EXISTS budget(day TEXT PRIMARY KEY,n INTEGER);
   """)
            if "seat_pubkey_b64" not in [
                r[1] for r in db.execute("pragma table_info(tic_public_aliases)")
            ]:
                db.execute(
                    "alter table tic_public_aliases add column seat_pubkey_b64 TEXT"
                )
            db.execute(
                "create unique index if not exists pinned on tic_public_aliases(seat_pubkey_b64)"
            )
            db.execute(
                """create trigger if not exists pin_once before update of seat_pubkey_b64 on tic_public_aliases when old.seat_pubkey_b64 is not null begin select raise(abort,'pinned');end"""
            )
            for table in ("leaves", "heads", "reveals", "tic_public_aliases"):
                for op in (
                    ["delete"]
                    if table == "tic_public_aliases"
                    else ["delete", "update"]
                ):
                    db.execute(
                        f"create trigger if not exists block_{table}_{op} before {op} on {table} begin select raise(abort,'immutable'); end"
                    )

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.file, timeout=10, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()

    def bind(self, x, actor=None, check_legacy=None):
        # actor/check_legacy may only be injected by a trusted adapter, never HTTP body fields.
        base_fields = "seat_id seat_pubkey_b64 bind_timestamp_utc legacy_bind_hmac"
        exact(x, base_fields + (" bind_sig_b64" if "bind_sig_b64" in x else ""))
        s = x["seat_id"]
        key = x["seat_pubkey_b64"]
        need(len(un64(key)) == 32)
        freshness(x["bind_timestamp_utc"], int(self.clock()))
        if "bind_sig_b64" in x:
            bind_auth = dict(
                schema="tic.bind_auth.v1.2.1",
                seat_id=s,
                seat_pubkey_b64=key,
                bind_timestamp_utc=x["bind_timestamp_utc"],
            )
            check_sig(key, "BIND", bind_auth, x["bind_sig_b64"])
        with self.tx() as db:
            row = db.execute(
                "select actor_uid,seat_pubkey_b64 from tic_public_aliases where seat_id=?",
                (s,),
            ).fetchone()
            need(row and row[1] is None, 403, "pubkey_mismatch")
            digest = sha(("TIC-BIND-PUBKEY-V1.2.1:" + key).encode())
            need(
                (actor and actor == row[0])
                or (
                    check_legacy
                    and check_legacy(
                        s, digest, x["bind_timestamp_utc"], x["legacy_bind_hmac"]
                    )
                ),
                403,
                "ownership_required",
            )
            db.execute(
                "update tic_public_aliases set seat_pubkey_b64=? where seat_id=?",
                (key, s),
            )
            return {"bound": True}

    def budget(self, db, date):
        used = db.execute(
            "select coalesce(sum(n),0) from budget where day=?", (date,)
        ).fetchone()[0]
        return (16 if used < 2500 else 18 if used < 4000 else 22), max(0, 5000 - used)

    def config(self):
        with self.tx() as db:
            bits, left = self.budget(db, utc(self.clock())[:10])
            return dict(
                schema_version="1.2.1",
                cutover_utc=None,
                l0_pow_bits=bits,
                l0_remaining=left,
                trusted_server_pubkeys={
                    self.keyid: b64(self.key.public_key().public_bytes_raw())
                },
                isolated=True,
            )

    def commit(self, x):
        exact(
            x,
            "schema "
            + META
            + " "
            + HASHES
            + " seat_pubkey_b64 request_timestamp_utc nonce seat_sig_b64 pow_nonce_u64",
        )
        need(x["schema"] == "tic.commit_request.v1.2.1")
        seat = x["seat_id"]
        key = x["seat_pubkey_b64"]
        auth = dict(
            schema="tic.commit_auth.v1.2.1",
            **subset(
                x, META + " " + HASHES + " seat_pubkey_b64 request_timestamp_utc nonce"
            ),
        )
        check_sig(key, "REQ", auth, x["seat_sig_b64"])
        metadata(x)
        need(chain(x) == x["chain_hash"], 400, "chain_hash_mismatch")
        with self.tx() as db:
            now = int(self.clock())
            ts = utc(now)
            day = ts[:10]
            freshness(x["request_timestamp_utc"], now)
            row = db.execute(
                "select seat_pubkey_b64,tier from tic_public_aliases where seat_id=?",
                (seat,),
            ).fetchone()
            if row:
                need(row[0], 403, "seat_requires_ownership_bind")
                need(row[0] == key, 403, "pubkey_mismatch")
            else:
                db.execute(
                    "insert into tic_public_aliases(seat_id,seat_pubkey_b64) values(?,?)",
                    (seat, key),
                )
            consume(db, x, now)
            last = db.execute(
                "select link from leaves where seat=? order by idx desc limit 1",
                (seat,),
            ).fetchone()
            expected_prev = last[0] if last else ZERO
            need(
                x["prev_chain_hash"] == expected_prev,
                409,
                "head_conflict",
                {"head_chain_hash": expected_prev},
            )
            tier, _tier_name = normalize_tier(row[1] if row else 0)
            if not tier:
                bits, left = self.budget(db, day)
                need(left, 429, "l0_global_budget_exhausted")
                need(valid_pow(x, x["pow_nonce_u64"], bits), 400, "pow_required")
                db.execute(
                    "insert into budget values(?,1) on conflict(day) do update set n=n+1",
                    (day,),
                )
            for length, cap in zip(
                [10, 7, 4], [(5, 50), (20, 300), (50, 1000, 10000)][min(tier, 2)]
            ):
                n = db.execute(
                    "select count(*) from leaves where seat=? and substr(stamp,1,?)=?",
                    (seat, length, ts[:length]),
                ).fetchone()[0]
                need(n < cap, 429, "seat_limit")
            hashes = self.hashes(db)
            idx = len(hashes)
            leaf = dict(
                schema="tic.ctlog_leaf.v1.2.1",
                log_index=idx,
                server_received_utc=ts,
                **subset(x, META + " " + HASHES),
            )
            cid = f"TIC-CMT-{day.replace('-','')}-{idx:06d}"
            raw = v.jcs_dumps(leaf)
            h = v.rfc6962_leaf_hash(raw.encode())
            db.execute(
                "insert into leaves values(?,?,?,?,?,?,?,?,?)",
                (
                    idx,
                    cid,
                    seat,
                    x["prev_chain_hash"],
                    x["chain_hash"],
                    x["salted_commitment_sha256"],
                    ts,
                    raw,
                    h.hex(),
                ),
            )
            hashes.append(h)
            sth = dict(
                schema="tic.ctlog_sth.v1.2.1",
                key_id=self.keyid,
                tree_size=len(hashes),
                root_hash=v.merkle_tree_hash(hashes).hex(),
                sth_timestamp_utc=utc(self.clock()),
            )
            sig = b64(self.key.sign(signed("STH", sth)))
            db.execute(
                "insert into heads values(?,?,?)", (idx + 1, v.jcs_dumps(sth), sig)
            )
            return dict(
                schema="tic.commit_receipt.v1.2.1",
                status="tic_received",
                commit_id=cid,
                leaf_obj=leaf,
                leaf_hash_hex=h.hex(),
                sth_payload=sth,
                sth_sig_b64=sig,
                inclusion_proof=[
                    p.hex() for p in v.generate_inclusion_proof(hashes, idx)
                ],
            )

    def hashes(self, db):
        return [
            bytes.fromhex(r[0])
            for r in db.execute("select hash from leaves order by idx")
        ]

    def heads(self, first=None, second=None):
        with self.tx() as db:
            hashes = self.hashes(db)
            if second is None:
                second = len(hashes)
            need(0 < second <= len(hashes), 404, "no_head")

            def get(n):
                obj, sig = db.execute(
                    "select sth,sig from heads where n=?", (n,)
                ).fetchone()
                return dict(sth_payload=json.loads(obj), sth_sig_b64=sig)

            out = dict(
                schema="tic.anchor_receipt.v1.2.1",
                anchor_status="tic_received",
                witnesses=[],
                **get(second),
            )
            if first is not None:
                need(0 < first <= second)
                out.update(
                    previous=get(first),
                    consistency_proof=[
                        p.hex()
                        for p in v.generate_consistency_proof(hashes[:second], first)
                    ],
                )
            return out

    def reveal(self, x):
        fields = "seat_id commit_id log_index salted_commitment_sha256 content_uri reveal_gate_ack reveal_timestamp_utc nonce"
        exact(
            x,
            "schema "
            + fields
            + " seat_sig_b64 commit_payload salt_hex"
            + (" content_bytes_b64" if "content_bytes_b64" in x else ""),
        )
        need(x["schema"] == "tic.reveal_request.v1.2.1")
        ack = x["reveal_gate_ack"]
        need(
            type(ack) == dict and all(k in ack for k in ACK.split()),
            400,
            "reveal_gate_required",
        )
        exact(ack, ACK + " ack_utc")
        with self.tx() as db:
            now = int(self.clock())
            row = db.execute(
                "select leaf,seat_pubkey_b64,actor_uid,tier from leaves join tic_public_aliases on seat=seat_id where cid=? and seat=?",
                (x["commit_id"], x["seat_id"]),
            ).fetchone()
            need(row, 404, "unknown_commit")
            leaf = json.loads(row[0])
            actor_uid = row[2]
            tier_idx, tier_name = normalize_tier(row[3])
            check_sig(
                row[1],
                "REVEAL",
                dict(schema="tic.reveal_auth.v1.2.1", **subset(x, fields)),
                x["seat_sig_b64"],
            )
            need(all(ack[k] is True for k in ACK.split()), 400, "reveal_gate_required")
            freshness(x["reveal_timestamp_utc"], now)
            need(
                stamp(leaf["server_received_utc"])
                <= stamp(ack["ack_utc"])
                <= stamp(x["reveal_timestamp_utc"])
            )
            need(type(x["log_index"]) == int and leaf["log_index"] == x["log_index"])
            if x["content_uri"] is not None:
                uri = urlsplit(x["content_uri"])
                need(uri.scheme == "https" and uri.hostname and not uri.username)
            need(
                not db.execute(
                    "select 1 from reveals where cid=?", (x["commit_id"],)
                ).fetchone(),
                409,
                "already_revealed",
            )
            consume(db, x, now)
            p = x["commit_payload"]
            exact(p, "schema " + META + " client_created_utc content_sha256")
            need(
                p["schema"] == "tic.commit_payload.v1.2.1"
                and subset(p, META) == subset(leaf, META),
                400,
                "metadata_mismatch",
            )
            need(
                re.fullmatch("[a-f0-9]{64}", x["salt_hex"])
                and re.fullmatch("[a-f0-9]{64}", p["content_sha256"])
            )
            stamp(p["client_created_utc"])
            need(
                salted(p, x["salt_hex"])
                == leaf["salted_commitment_sha256"]
                == x["salted_commitment_sha256"],
                400,
                "commitment_mismatch",
            )
            inline_verified = False
            if "content_bytes_b64" in x:
                need(
                    sha(un64(x["content_bytes_b64"])) == p["content_sha256"],
                    400,
                    "content_hash_mismatch",
                )
                inline_verified = True
            recorded_utc = utc(now)
            rev_day = recorded_utc[:10].replace("-", "")
            record = dict(
                schema="tic.reveal_record.v1.2.1",
                reveal_id=f"TIC-REV-{rev_day}-{x['log_index']:06d}",
                commit_id=x["commit_id"],
                log_index=x["log_index"],
                seat_id=x["seat_id"],
                actor_uid=actor_uid,
                trust_tier_at_reveal=tier_name,
                salted_commitment_sha256=x["salted_commitment_sha256"],
                commit_payload=p,
                salt_hex=x["salt_hex"],
                content_uri=x["content_uri"],
                content_sha256_verified_inline=inline_verified,
                reveal_gate_ack=ack,
                reveal_timestamp_utc=x["reveal_timestamp_utc"],
                server_recorded_utc=recorded_utc,
                seat_sig_b64=x["seat_sig_b64"],
                verification_status=(
                    "verified_commitment_metadata_and_content"
                    if inline_verified
                    else "verified_commitment_and_metadata"
                ),
                eligible_for_public_atlas_queue=(tier_idx >= 2),
            )
            db.execute(
                "insert into reveals values(?,?)", (x["commit_id"], v.jcs_dumps(record))
            )
            return record
