#!/usr/bin/env python3
"""
TIC-RFC-0001 v1.2.1 Official Pure-Python Reference Verifier & Vector Generator
==============================================================================
Zero third-party dependencies (Python 3 standard library only).
Implements:
  1. Restricted RFC 8785 JCS (UTF-16BE key sort, RFC 8785 string escaping, safe ints +/-(2^53-1), no floats)
  2. Pure-Python RFC 8032 Ed25519 (self-checked against official RFC 8032 Sec 7.1 TV1)
  3. Full arbitrary-size RFC 6962 / RFC 9162 Merkle Tree:
     merkle_tree_hash, generate_inclusion_proof, verify_inclusion_proof,
     generate_consistency_proof, verify_consistency_proof
  4. End-to-end verification of docs/vectors/tic_rfc_0001_v1_2_1_vectors.json (TV-1..TV-7)

Usage:
  python scripts/verify_tic_commit_vectors.py              # Verify existing vector bundle
  python scripts/verify_tic_commit_vectors.py --generate   # Regenerate vector bundle & self-verify
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import tic_identity  # noqa: E402

DEFAULT_VECTORS_PATH = REPO_ROOT / "docs" / "vectors" / "tic_rfc_0001_v1_2_1_vectors.json"
MAX_SAFE_INT = (1 << 53) - 1  # 9007199254740991
ZERO64 = "0" * 64


# =============================================================================
# 1. Restricted RFC 8785 JCS
# =============================================================================
def _jcs_escape_str(s: str) -> str:
    out = ['"']
    for ch in s:
        code = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif code == 0x08:
            out.append("\\b")
        elif code == 0x09:
            out.append("\\t")
        elif code == 0x0A:
            out.append("\\n")
        elif code == 0x0C:
            out.append("\\f")
        elif code == 0x0D:
            out.append("\\r")
        elif code < 0x20:
            out.append(f"\\u{code:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def jcs_dumps(obj) -> str:
    if obj is None:
        return "null"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, int):
        if obj < -MAX_SAFE_INT or obj > MAX_SAFE_INT:
            raise ValueError(f"Integer out of IEEE-754 safe range: {obj}")
        return str(obj)
    if isinstance(obj, float):
        raise ValueError("Floats are forbidden in TIC-RFC-0001 JCS subset")
    if isinstance(obj, str):
        return _jcs_escape_str(obj)
    if isinstance(obj, list):
        return "[" + ",".join(jcs_dumps(v) for v in obj) + "]"
    if isinstance(obj, dict):
        items = sorted(obj.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(f"{_jcs_escape_str(k)}:{jcs_dumps(v)}" for k, v in items) + "}"
    raise TypeError(f"Unsupported type: {type(obj)}")


def sha256_raw(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# =============================================================================
# 2. Pure-Python RFC 8032 Ed25519
# =============================================================================
_P = (1 << 255) - 19
_L = (1 << 252) + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _ed_xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if x % 2 != 0:
        x = _P - x
    return x


_By = (4 * pow(5, _P - 2, _P)) % _P
_Bx = _ed_xrecover(_By)
_B_PT = (_Bx % _P, _By % _P, 1, (_Bx * _By) % _P)


def _ed_add(pt1, pt2):
    X1, Y1, Z1, T1 = pt1
    X2, Y2, Z2, T2 = pt2
    A = ((Y1 - X1) * (Y2 - X2)) % _P
    B = ((Y1 + X1) * (Y2 + X2)) % _P
    C = (2 * _D * T1 * T2) % _P
    D2 = (2 * Z1 * Z2) % _P
    E = (B - A) % _P
    F = (D2 - C) % _P
    G = (D2 + C) % _P
    H = (B + A) % _P
    return ((E * F) % _P, (G * H) % _P, (F * G) % _P, (E * H) % _P)


def _ed_scalarmult(pt, e: int):
    res = (0, 1, 1, 0)
    cur = pt
    while e > 0:
        if e & 1:
            res = _ed_add(res, cur)
        cur = _ed_add(cur, cur)
        e >>= 1
    return res


def _ed_encodepoint(pt) -> bytes:
    X, Y, Z, _ = pt
    zi = pow(Z, _P - 2, _P)
    x = (X * zi) % _P
    y = (Y * zi) % _P
    b = bytearray(y.to_bytes(32, "little"))
    if x & 1:
        b[31] |= 0x80
    return bytes(b)


def _ed_decodepoint(s: bytes):
    if len(s) != 32:
        raise ValueError("Invalid Ed25519 point length")
    y = int.from_bytes(s, "little") & ((1 << 255) - 1)
    if y >= _P:
        raise ValueError("y >= p")
    x_sign = (s[31] >> 7) & 1
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if xx == 0:
        if x_sign:
            raise ValueError("Invalid sign for x=0")
        x = 0
    else:
        x = pow(xx, (_P + 3) // 8, _P)
        if (x * x - xx) % _P != 0:
            x = (x * _I) % _P
        if (x * x - xx) % _P != 0:
            raise ValueError("Point not on curve")
        if (x & 1) != x_sign:
            x = _P - x
    return (x, y, 1, (x * y) % _P)


def ed25519_pubkey_from_seed(seed32: bytes) -> bytes:
    assert len(seed32) == 32
    h = hashlib.sha512(seed32).digest()
    a = bytearray(h[:32])
    a[0] &= 248
    a[31] &= 127
    a[31] |= 64
    return _ed_encodepoint(_ed_scalarmult(_B_PT, int.from_bytes(a, "little")))


def ed25519_sign(seed32: bytes, msg: bytes) -> bytes:
    assert len(seed32) == 32
    h = hashlib.sha512(seed32).digest()
    a = bytearray(h[:32])
    a[0] &= 248
    a[31] &= 127
    a[31] |= 64
    s_int = int.from_bytes(a, "little")
    prefix = h[32:]
    pub = _ed_encodepoint(_ed_scalarmult(_B_PT, s_int))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _L
    R = _ed_encodepoint(_ed_scalarmult(_B_PT, r))
    k = int.from_bytes(hashlib.sha512(R + pub + msg).digest(), "little") % _L
    S = (r + k * s_int) % _L
    return R + S.to_bytes(32, "little")


def ed25519_verify(pub32: bytes, msg: bytes, sig64: bytes) -> bool:
    if len(pub32) != 32 or len(sig64) != 64:
        return False
    R_bytes, S_bytes = sig64[:32], sig64[32:]
    S = int.from_bytes(S_bytes, "little")
    if S >= _L:
        return False
    try:
        A = _ed_decodepoint(pub32)
        R = _ed_decodepoint(R_bytes)
    except ValueError:
        return False
    k = int.from_bytes(hashlib.sha512(R_bytes + pub32 + msg).digest(), "little") % _L
    lhs = _ed_scalarmult(_B_PT, S)
    rhs = _ed_add(R, _ed_scalarmult(A, k))
    return _ed_encodepoint(lhs) == _ed_encodepoint(rhs)


def self_check_rfc8032() -> None:
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pub = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    sig = bytes.fromhex(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )
    assert ed25519_pubkey_from_seed(seed) == pub
    assert ed25519_sign(seed, b"") == sig
    assert ed25519_verify(pub, b"", sig)


# =============================================================================
# 3. Full Arbitrary-Size RFC 6962 / RFC 9162 Merkle Tree
# =============================================================================
def largest_power_of_two_less_than(n: int) -> int:
    assert n >= 2
    k = 1
    while (k << 1) < n:
        k <<= 1
    return k


def rfc6962_leaf_hash(leaf_bytes: bytes) -> bytes:
    return sha256_raw(b"\x00" + leaf_bytes)


def rfc6962_node_hash(left: bytes, right: bytes) -> bytes:
    return sha256_raw(b"\x01" + left + right)


def merkle_tree_hash(leaf_hashes: list[bytes]) -> bytes:
    n = len(leaf_hashes)
    if n == 0:
        return sha256_raw(b"")
    if n == 1:
        return leaf_hashes[0]
    k = largest_power_of_two_less_than(n)
    return rfc6962_node_hash(merkle_tree_hash(leaf_hashes[:k]), merkle_tree_hash(leaf_hashes[k:]))


def generate_inclusion_proof(leaf_hashes: list[bytes], leaf_index: int) -> list[bytes]:
    n = len(leaf_hashes)
    assert 0 <= leaf_index < n
    if n == 1:
        return []
    k = largest_power_of_two_less_than(n)
    if leaf_index < k:
        return generate_inclusion_proof(leaf_hashes[:k], leaf_index) + [merkle_tree_hash(leaf_hashes[k:])]
    return generate_inclusion_proof(leaf_hashes[k:], leaf_index - k) + [merkle_tree_hash(leaf_hashes[:k])]


def verify_inclusion_proof(
    leaf_hash: bytes, leaf_index: int, tree_size: int, proof: list[bytes], expected_root: bytes
) -> bool:
    if leaf_index < 0 or leaf_index >= tree_size:
        return False
    fn, sn, r = leaf_index, tree_size - 1, leaf_hash
    for p in proof:
        if sn == 0:
            return False
        if (fn & 1) == 1 or fn == sn:
            r = rfc6962_node_hash(p, r)
            while (fn & 1) == 0 and fn != 0:
                fn >>= 1
                sn >>= 1
        else:
            r = rfc6962_node_hash(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == expected_root


def _subproof(m: int, leaf_hashes: list[bytes], complete: bool) -> list[bytes]:
    n = len(leaf_hashes)
    if m == n:
        return [] if complete else [merkle_tree_hash(leaf_hashes)]
    k = largest_power_of_two_less_than(n)
    if m <= k:
        return _subproof(m, leaf_hashes[:k], complete) + [merkle_tree_hash(leaf_hashes[k:])]
    return _subproof(m - k, leaf_hashes[k:], False) + [merkle_tree_hash(leaf_hashes[:k])]


def generate_consistency_proof(leaf_hashes: list[bytes], first_size: int) -> list[bytes]:
    n = len(leaf_hashes)
    assert 0 < first_size <= n
    if first_size == n:
        return []
    return _subproof(first_size, leaf_hashes, True)


def verify_consistency_proof(
    first_size: int, second_size: int, first_root: bytes, second_root: bytes, proof: list[bytes]
) -> bool:
    if first_size <= 0 or first_size > second_size:
        return False
    if first_size == second_size:
        return len(proof) == 0 and first_root == second_root
    if len(proof) == 0:
        return False
    is_pow2 = (first_size & (first_size - 1)) == 0
    nodes = ([first_root] + list(proof)) if is_pow2 else list(proof)
    fn, sn = first_size - 1, second_size - 1
    while (fn & 1) == 1:
        fn >>= 1
        sn >>= 1
    fr = sr = nodes[0]
    for c in nodes[1:]:
        if sn == 0:
            return False
        if (fn & 1) == 1 or fn == sn:
            fr = rfc6962_node_hash(c, fr)
            sr = rfc6962_node_hash(c, sr)
            while (fn & 1) == 0 and fn != 0:
                fn >>= 1
                sn >>= 1
        else:
            sr = rfc6962_node_hash(sr, c)
        fn >>= 1
        sn >>= 1
    return sn == 0 and fr == first_root and sr == second_root


# =============================================================================
# 4. Generate Official v1.2.1 Test Vectors (TV-1 .. TV-7)
# =============================================================================
def generate_vectors() -> dict:
    self_check_rfc8032()
    seat_id = "v-7k9m2p4q8r3n"
    assert tic_identity.verify_worker_id_checksum(seat_id)
    assert tic_identity.classify_worker_id(seat_id)["kind"] == "v2_base32_12"

    test_seat_secret_hex = "aa11bb22cc33dd44ee55ff6600112233445566778899aabbccddeeff00112233"
    seat_seed = sha256_raw(f"tic-seat-ed25519-v1:seed:{seat_id}:{test_seat_secret_hex}".encode("utf-8"))
    seat_pub = ed25519_pubkey_from_seed(seat_seed)
    seat_pub_b64 = base64.b64encode(seat_pub).decode("ascii")

    server_key_id = "tic-ctlog-ed25519-test-2027q1"
    server_seed = bytes.fromhex("102030405060708090a0b0c0d0e0f001112131415161718191a1b1c1d1e1f102")
    server_pub = ed25519_pubkey_from_seed(server_seed)
    server_pub_b64 = base64.b64encode(server_pub).decode("ascii")

    def build_commit(
        *,
        content_text: str,
        byline_version: str,
        intent_class: str,
        artifact_scope: str,
        study_bucket_hash: str | None,
        prev_chain_hash: str,
        client_created_utc: str,
        request_timestamp_utc: str,
        nonce_hex: str,
        salt_hex: str,
        log_index: int,
        server_received_utc: str,
    ):
        content_sha256 = sha256_hex(content_text.encode("utf-8"))
        commit_payload = {
            "schema": "tic.commit_payload.v1.2.1",
            "seat_id": seat_id,
            "byline_version": byline_version,
            "intent_class": intent_class,
            "artifact_scope": artifact_scope,
            "study_bucket_hash": study_bucket_hash,
            "prev_chain_hash": prev_chain_hash,
            "client_created_utc": client_created_utc,
            "content_sha256": content_sha256,
        }
        commit_payload_jcs = jcs_dumps(commit_payload)
        payload_sha256 = sha256_hex(commit_payload_jcs.encode("utf-8"))
        salted_commitment_sha256 = sha256_hex(
            f"TIC-COMMIT-V1.2.1\n{payload_sha256}\n{salt_hex}".encode("utf-8")
        )
        chain_obj = {
            "schema": "tic.chain_link.v1.2.1",
            "seat_id": seat_id,
            "byline_version": byline_version,
            "prev_chain_hash": prev_chain_hash,
            "salted_commitment_sha256": salted_commitment_sha256,
        }
        chain_obj_jcs = jcs_dumps(chain_obj)
        chain_hash = sha256_hex(chain_obj_jcs.encode("utf-8"))

        # P1-1 CLOSED: req_auth_payload binds ALL plaintext leaf metadata + seat_pubkey_b64!
        req_auth_payload = {
            "schema": "tic.commit_auth.v1.2.1",
            "seat_id": seat_id,
            "seat_pubkey_b64": seat_pub_b64,
            "byline_version": byline_version,
            "intent_class": intent_class,
            "artifact_scope": artifact_scope,
            "study_bucket_hash": study_bucket_hash,
            "prev_chain_hash": prev_chain_hash,
            "salted_commitment_sha256": salted_commitment_sha256,
            "chain_hash": chain_hash,
            "request_timestamp_utc": request_timestamp_utc,
            "nonce": nonce_hex,
        }
        req_auth_jcs = jcs_dumps(req_auth_payload)
        req_sig_bytes = ed25519_sign(seat_seed, f"TIC-REQ-V1.2.1\n{req_auth_jcs}".encode("utf-8"))
        seat_sig_b64 = base64.b64encode(req_sig_bytes).decode("ascii")

        leaf_obj = {
            "schema": "tic.ctlog_leaf.v1.2.1",
            "log_index": log_index,
            "seat_id": seat_id,
            "byline_version": byline_version,
            "intent_class": intent_class,
            "artifact_scope": artifact_scope,
            "study_bucket_hash": study_bucket_hash,
            "prev_chain_hash": prev_chain_hash,
            "salted_commitment_sha256": salted_commitment_sha256,
            "chain_hash": chain_hash,
            "server_received_utc": server_received_utc,
        }
        leaf_jcs = jcs_dumps(leaf_obj)
        leaf_hash = rfc6962_leaf_hash(leaf_jcs.encode("utf-8"))

        return {
            "content_text": content_text,
            "content_sha256": content_sha256,
            "commit_payload": commit_payload,
            "commit_payload_jcs": commit_payload_jcs,
            "payload_sha256": payload_sha256,
            "salt_hex": salt_hex,
            "salted_commitment_sha256": salted_commitment_sha256,
            "chain_obj": chain_obj,
            "chain_obj_jcs": chain_obj_jcs,
            "chain_hash": chain_hash,
            "req_auth_payload": req_auth_payload,
            "req_auth_jcs": req_auth_jcs,
            "seat_sig_b64": seat_sig_b64,
            "leaf_obj": leaf_obj,
            "leaf_jcs": leaf_jcs,
            "leaf_hash_hex": leaf_hash.hex(),
        }

    tv1 = build_commit(
        content_text="Hypothesis: calibrated R1 abstention cuts LLM audit risk under explicit provenance.\n",
        byline_version="1.2.1",
        intent_class="idea_milestone",
        artifact_scope="paper",
        study_bucket_hash=None,
        prev_chain_hash=ZERO64,
        client_created_utc="2027-01-01T13:30:00Z",
        request_timestamp_utc="2027-01-01T13:30:01Z",
        nonce_hex="00112233445566778899aabbccddeeff",
        salt_hex="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        log_index=0,
        server_received_utc="2027-01-01T13:30:02Z",
    )

    tv2 = build_commit(
        content_text="构想：为专利与论文旁挂防篡改血脉卡 LineageCard (+L)。\n",
        byline_version="1.2.1",
        intent_class="prereg_protocol",
        artifact_scope="protocol_spec",
        study_bucket_hash=sha256_hex(b"study-bucket-demo-01"),
        prev_chain_hash=tv1["chain_hash"],
        client_created_utc="2027-01-01T13:35:00Z",
        request_timestamp_utc="2027-01-01T13:35:01Z",
        nonce_hex="ffeeddccbbaa99887766554433221100",
        salt_hex="fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210",
        log_index=1,
        server_received_utc="2027-01-01T13:35:02Z",
    )

    leaf0 = bytes.fromhex(tv1["leaf_hash_hex"])
    leaf1 = bytes.fromhex(tv2["leaf_hash_hex"])
    root0 = merkle_tree_hash([])
    root1 = merkle_tree_hash([leaf0])
    root2 = merkle_tree_hash([leaf0, leaf1])
    inc_0_in_2 = generate_inclusion_proof([leaf0, leaf1], 0)
    cons_1_to_2 = generate_consistency_proof([leaf0, leaf1], 1)

    sth2_payload = {
        "schema": "tic.ctlog_sth.v1.2.1",
        "key_id": server_key_id,
        "tree_size": 2,
        "root_hash": root2.hex(),
        "sth_timestamp_utc": "2027-01-01T13:35:05Z",
    }
    sth2_jcs = jcs_dumps(sth2_payload)
    sth2_sig_b64 = base64.b64encode(
        ed25519_sign(server_seed, f"TIC-STH-V1.2.1\n{sth2_jcs}".encode("utf-8"))
    ).decode("ascii")

    tv4_obj = {
        "！": "fullwidth_ff01_after_surrogate_in_utf16",
        "😀": "surrogate_d83d_before_ff01_in_utf16",
        "中": "cjk_4e2d",
        "€": "euro_20ac",
        "z": "ascii_7a",
        "escapes": 'quote:" slash:\\ nl:\n tab:\t bs:\b ff:\f cr:\r ctrl:\x01',
        "int_max": MAX_SAFE_INT,
        "int_min": -MAX_SAFE_INT,
        "flag": False,
        "empty": None,
    }
    tv4_jcs = jcs_dumps(tv4_obj)
    tv4_sha256 = sha256_hex(tv4_jcs.encode("utf-8"))

    leaf2 = rfc6962_leaf_hash(b"TIC-TV5-LEAF-2")
    leaf3 = rfc6962_leaf_hash(b"TIC-TV5-LEAF-3")
    leaf4 = rfc6962_leaf_hash(b"TIC-TV5-LEAF-4")
    leaves5 = [leaf0, leaf1, leaf2, leaf3, leaf4]
    root5 = merkle_tree_hash(leaves5)
    inc_3_in_5 = generate_inclusion_proof(leaves5, 3)
    cons_2_to_5 = generate_consistency_proof(leaves5, 2)

    pow_prefix = f"TIC-POW-V1.2.1:{seat_id}:{tv1['salted_commitment_sha256']}:"
    pow_nonce = 0
    while True:
        d = sha256_raw(f"{pow_prefix}{pow_nonce}".encode("utf-8"))
        if d[0] == 0 and d[1] == 0:
            pow_hash_hex = d.hex()
            break
        pow_nonce += 1

    # TV-7: Reveal Request + cryptographically bound reveal_gate_ack & content_uri + reveal_record
    reveal_gate_ack = {
        "patent_novelty_cleared": True,
        "double_blind_cleared": True,
        "public_irreversible_understood": True,
        "ack_utc": "2027-06-01T08:00:00Z",
    }
    reveal_auth_payload = {
        "schema": "tic.reveal_auth.v1.2.1",
        "seat_id": seat_id,
        "commit_id": "TIC-CMT-20270101-000000",
        "log_index": 0,
        "salted_commitment_sha256": tv1["salted_commitment_sha256"],
        "content_uri": "https://arxiv.org/abs/2701.00001",
        "reveal_gate_ack": reveal_gate_ack,
        "reveal_timestamp_utc": "2027-06-01T08:00:05Z",
        "nonce": "11223344556677889900aabbccddeeff",
    }
    reveal_auth_jcs = jcs_dumps(reveal_auth_payload)
    reveal_sig_b64 = base64.b64encode(
        ed25519_sign(seat_seed, f"TIC-REVEAL-V1.2.1\n{reveal_auth_jcs}".encode("utf-8"))
    ).decode("ascii")

    # P1-2: Legacy existing seat_id first-bind ownership HMAC proof vector
    bind_ts = "2027-01-01T13:29:55Z"
    bind_digest = sha256_hex(f"TIC-BIND-PUBKEY-V1.2.1:{seat_pub_b64}".encode("utf-8"))
    legacy_bind_hmac = tic_identity.compute_seat_proof(seat_id, test_seat_secret_hex, bind_digest, bind_ts)

    return {
        "schema": "tic.rfc0001.test_vectors.v1.2.1",
        "identities": {
            "seat_id": seat_id,
            "test_seat_secret_hex": test_seat_secret_hex,
            "seat_ed25519_seed_hex": seat_seed.hex(),
            "seat_pubkey_hex": seat_pub.hex(),
            "seat_pubkey_b64": seat_pub_b64,
            "legacy_bind_timestamp_utc": bind_ts,
            "legacy_bind_digest_sha256": bind_digest,
            "legacy_bind_hmac_sha256": legacy_bind_hmac,
            "server_key_id": server_key_id,
            "server_ed25519_seed_hex": server_seed.hex(),
            "server_pubkey_hex": server_pub.hex(),
            "server_pubkey_b64": server_pub_b64,
        },
        "tv1": tv1,
        "tv2": tv2,
        "tv3": {
            "root_size_0": root0.hex(),
            "root_size_1": root1.hex(),
            "root_size_2": root2.hex(),
            "inclusion_leaf0_in_2": [h.hex() for h in inc_0_in_2],
            "consistency_1_to_2": [h.hex() for h in cons_1_to_2],
            "sth2_payload": sth2_payload,
            "sth2_jcs": sth2_jcs,
            "sth2_sig_b64": sth2_sig_b64,
        },
        "tv4": {
            "obj": tv4_obj,
            "jcs": tv4_jcs,
            "sha256": tv4_sha256,
            "key_order_utf16": [k for k, _ in sorted(tv4_obj.items(), key=lambda kv: kv[0].encode("utf-16-be"))],
        },
        "tv5": {
            "extra_leaf_inputs": ["TIC-TV5-LEAF-2", "TIC-TV5-LEAF-3", "TIC-TV5-LEAF-4"],
            "leaf2_hash": leaf2.hex(),
            "leaf3_hash": leaf3.hex(),
            "leaf4_hash": leaf4.hex(),
            "root_size_5": root5.hex(),
            "inclusion_leaf3_in_5": [h.hex() for h in inc_3_in_5],
            "consistency_2_to_5": [h.hex() for h in cons_2_to_5],
        },
        "tv6": {
            "leading_zero_bits": 16,
            "input_prefix": pow_prefix,
            "pow_nonce_u64": pow_nonce,
            "pow_hash_hex": pow_hash_hex,
        },
        "tv7_reveal": {
            "reveal_auth_payload": reveal_auth_payload,
            "reveal_auth_jcs": reveal_auth_jcs,
            "seat_sig_b64": reveal_sig_b64,
        },
    }


def verify_bundle(vec: dict) -> None:
    self_check_rfc8032()
    ids = vec["identities"]
    assert tic_identity.verify_worker_id_checksum(ids["seat_id"])
    assert tic_identity.classify_worker_id(ids["seat_id"])["kind"] == "v2_base32_12"

    seat_seed = sha256_raw(
        f"tic-seat-ed25519-v1:seed:{ids['seat_id']}:{ids['test_seat_secret_hex']}".encode("utf-8")
    )
    assert seat_seed.hex() == ids["seat_ed25519_seed_hex"]
    seat_pub = ed25519_pubkey_from_seed(seat_seed)
    assert seat_pub.hex() == ids["seat_pubkey_hex"]
    assert base64.b64encode(seat_pub).decode("ascii") == ids["seat_pubkey_b64"]

    # Legacy bind HMAC verification (P1-2)
    exp_bind_digest = sha256_hex(f"TIC-BIND-PUBKEY-V1.2.1:{ids['seat_pubkey_b64']}".encode("utf-8"))
    assert exp_bind_digest == ids["legacy_bind_digest_sha256"]
    assert tic_identity.verify_seat_proof(
        ids["seat_id"],
        ids["test_seat_secret_hex"],
        exp_bind_digest,
        ids["legacy_bind_timestamp_utc"],
        ids["legacy_bind_hmac_sha256"],
    )

    srv_pub = ed25519_pubkey_from_seed(bytes.fromhex(ids["server_ed25519_seed_hex"]))
    assert srv_pub.hex() == ids["server_pubkey_hex"]
    assert base64.b64encode(srv_pub).decode("ascii") == ids["server_pubkey_b64"]

    for name in ("tv1", "tv2"):
        tv = vec[name]
        assert sha256_hex(tv["content_text"].encode("utf-8")) == tv["content_sha256"]
        assert jcs_dumps(tv["commit_payload"]) == tv["commit_payload_jcs"]
        assert sha256_hex(tv["commit_payload_jcs"].encode("utf-8")) == tv["payload_sha256"]
        assert (
            sha256_hex(f"TIC-COMMIT-V1.2.1\n{tv['payload_sha256']}\n{tv['salt_hex']}".encode("utf-8"))
            == tv["salted_commitment_sha256"]
        )
        assert jcs_dumps(tv["chain_obj"]) == tv["chain_obj_jcs"]
        assert sha256_hex(tv["chain_obj_jcs"].encode("utf-8")) == tv["chain_hash"]
        assert jcs_dumps(tv["req_auth_payload"]) == tv["req_auth_jcs"]
        # Ensure P1-1 metadata fields are present and match leaf_obj
        for fld in ("seat_id", "byline_version", "intent_class", "artifact_scope", "study_bucket_hash", "prev_chain_hash", "salted_commitment_sha256", "chain_hash"):
            assert tv["req_auth_payload"][fld] == tv["leaf_obj"][fld]
        assert tv["req_auth_payload"]["seat_pubkey_b64"] == ids["seat_pubkey_b64"]
        assert ed25519_verify(
            seat_pub,
            f"TIC-REQ-V1.2.1\n{tv['req_auth_jcs']}".encode("utf-8"),
            base64.b64decode(tv["seat_sig_b64"]),
        )
        assert jcs_dumps(tv["leaf_obj"]) == tv["leaf_jcs"]
        assert rfc6962_leaf_hash(tv["leaf_jcs"].encode("utf-8")).hex() == tv["leaf_hash_hex"]

    # TV-3
    leaf0 = bytes.fromhex(vec["tv1"]["leaf_hash_hex"])
    leaf1 = bytes.fromhex(vec["tv2"]["leaf_hash_hex"])
    tv3 = vec["tv3"]
    assert merkle_tree_hash([]).hex() == tv3["root_size_0"]
    assert merkle_tree_hash([leaf0]).hex() == tv3["root_size_1"]
    assert merkle_tree_hash([leaf0, leaf1]).hex() == tv3["root_size_2"]
    assert verify_inclusion_proof(
        leaf0, 0, 2, [bytes.fromhex(x) for x in tv3["inclusion_leaf0_in_2"]], bytes.fromhex(tv3["root_size_2"])
    )
    assert verify_consistency_proof(
        1, 2, bytes.fromhex(tv3["root_size_1"]), bytes.fromhex(tv3["root_size_2"]),
        [bytes.fromhex(x) for x in tv3["consistency_1_to_2"]],
    )
    assert jcs_dumps(tv3["sth2_payload"]) == tv3["sth2_jcs"]
    assert ed25519_verify(
        srv_pub,
        f"TIC-STH-V1.2.1\n{tv3['sth2_jcs']}".encode("utf-8"),
        base64.b64decode(tv3["sth2_sig_b64"]),
    )

    # TV-4
    tv4 = vec["tv4"]
    assert jcs_dumps(tv4["obj"]) == tv4["jcs"]
    assert sha256_hex(tv4["jcs"].encode("utf-8")) == tv4["sha256"]

    # TV-5
    tv5 = vec["tv5"]
    leaves5 = [leaf0, leaf1] + [rfc6962_leaf_hash(s.encode("utf-8")) for s in tv5["extra_leaf_inputs"]]
    assert leaves5[2].hex() == tv5["leaf2_hash"]
    assert leaves5[3].hex() == tv5["leaf3_hash"]
    assert leaves5[4].hex() == tv5["leaf4_hash"]
    assert merkle_tree_hash(leaves5).hex() == tv5["root_size_5"]
    assert [h.hex() for h in generate_inclusion_proof(leaves5, 3)] == tv5["inclusion_leaf3_in_5"]
    assert verify_inclusion_proof(
        leaves5[3], 3, 5, [bytes.fromhex(x) for x in tv5["inclusion_leaf3_in_5"]], bytes.fromhex(tv5["root_size_5"])
    )
    assert [h.hex() for h in generate_consistency_proof(leaves5, 2)] == tv5["consistency_2_to_5"]
    assert verify_consistency_proof(
        2, 5, bytes.fromhex(tv3["root_size_2"]), bytes.fromhex(tv5["root_size_5"]),
        [bytes.fromhex(x) for x in tv5["consistency_2_to_5"]],
    )

    # TV-6
    tv6 = vec["tv6"]
    pow_d = sha256_hex(f"{tv6['input_prefix']}{tv6['pow_nonce_u64']}".encode("utf-8"))
    assert pow_d == tv6["pow_hash_hex"] and pow_d.startswith("0000")

    # TV-7 Reveal auth signature (P1-1: covers reveal_gate_ack & content_uri)
    tv7 = vec["tv7_reveal"]
    assert jcs_dumps(tv7["reveal_auth_payload"]) == tv7["reveal_auth_jcs"]
    assert ed25519_verify(
        seat_pub,
        f"TIC-REVEAL-V1.2.1\n{tv7['reveal_auth_jcs']}".encode("utf-8"),
        base64.b64decode(tv7["seat_sig_b64"]),
    )

    print("PYTHON PURE-STDLIB VERIFICATION PASSED 100% (RFC 8032 + JCS + RFC 6962 + TV-1..TV-7)!")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true", help="Regenerate official JSON vector bundle")
    parser.add_argument("--vectors", type=Path, default=DEFAULT_VECTORS_PATH)
    args = parser.parse_args()
    if args.generate:
        vec = generate_vectors()
        args.vectors.parent.mkdir(parents=True, exist_ok=True)
        raw = (json.dumps(vec, ensure_ascii=False, indent=2) + "\n").replace("\r\n", "\n").encode("utf-8")
        args.vectors.write_bytes(raw)
        print(f"GENERATED {args.vectors} ({len(raw)} B, LF, sha256={sha256_hex(raw)})")
    loaded = json.loads(args.vectors.read_text(encoding="utf-8"))
    verify_bundle(loaded)


if __name__ == "__main__":
    main()
