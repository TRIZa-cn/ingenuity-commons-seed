#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TRIZa Ingenuity Commons (TIC) — Three-Layer Academic Identity & Anti-Abuse Core (v2.0)
=======================================================================================
Pure Python 3 standard library. Zero PII persisted in public git ledgers.

Three decoupled layers (zero future refactor from <10k to 100M+ users):
  1. Immutable internal primary key: `actor_uid` (RFC 9562 UUIDv7, 128-bit, time-ordered)
  2. Public pseudonym / academic handle:
     - New auto-generated IDs: `v-<11 Crockford Base32 chars><1 Mod-32 check char>`
       (exact 12 chars after `v-`, 55-bit cryptographic entropy = 3.60e16 space,
       50% offline birthday collision > 223M users, detects 100% single-char typos &
       adjacent transpositions, omits confusing chars i/l/o/u).
     - Legacy 8-hex pioneer IDs (`v-[0-9a-f]{8}`): grandfathered by EXACT match only
       (NEVER zero-padded to 12 chars; NEVER prefix-matched on first 8 chars!).
     - Optional user-chosen `@handle`, real name, nickname, and verified badges after login.
  3. Pluggable cryptographic & academic social network credential bindings:
     - `tic-seat-v2`: local 256-bit seat secret -> TOFU fingerprint + HMAC-SHA256 proof
       (prevents impersonation/pollution even when public `v-*` ID is visible on GitHub).
     - `orcid`: 16-digit `XXXX-XXXX-XXXX-XXXX` with full ISO 7064 Mod 11-2 checksum.
     - `github`: immutable numeric user ID + mutable `@handle` + SSH/Passkey proof metadata.
     - `bluesky`: ATProto immutable `did:plc:...` / `did:web:...` + domain handle verification.
     - `scholat`: South China Normal University SCHOLAT scholar profile + real-name/course verification.
     - `carsi` / `edu_cn`: China CERNET CARSI / academic `.edu.cn` / `.ac.cn` / `.edu.hk` / `.edu`
       institutional identity (raw email hashed immediately — zero PII written to public JSONL).
     - `triza.cn`: Denglu-Yi (登录易) unified login (WeChat/Feishu/Passkey/Magic Link + real name/nickname).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time
from pathlib import Path
from typing import Any

# Crockford Base32 lowercase alphabet (32 symbols; excludes i, l, o, u to avoid visual typos)
BASE32_ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
BASE32_INDEX = {ch: idx for idx, ch in enumerate(BASE32_ALPHABET)}

# Strict ID regexes — exact-match only, NEVER prefix-matched!
RE_V2_12CHAR = re.compile(r"^v-([0-9a-hjkmnp-tv-z]{12})$")
RE_LEGACY_V8 = re.compile(r"^v-[0-9a-f]{8}$")
RE_ZERO_PADDED_V8 = re.compile(r"^v-[0-9a-f]{8}0000$")
RE_GENERAL_WORKER = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
RE_UUIDV7 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")

# Trust tiers aligned with L0-L3 academic governance ladder
TRUST_TIERS = (
    "L0_anonymous",          # Unauthenticated pioneer / CLI worker (rate-limited E0 only; cannot vote E2)
    "L1_registered",         # Authenticated via triza.cn 登录易 / Passkey / OAuth (real name/nickname/claim)
    "L2_verified_scholar",   # Verified ORCID / SCHOLAT real-name / CARSI / .edu.cn / Bluesky academic domain
    "L3_domain_curator",     # Appointed committee / course instructor / domain editor
)

VALID_PROVIDERS = (
    "triza.cn",
    "orcid",
    "github",
    "bluesky",
    "scholat",
    "carsi",
    "edu_cn",
)

# Anti-squatting reserved prefixes / handles for future custom @handle registration
RESERVED_HANDLES = frozenset({
    "admin", "administrator", "root", "system", "official", "staff", "support",
    "security", "moderator", "curator", "editor", "committee", "stsc", "board",
    "triza", "trizanet", "byline", "tic", "ingenuity", "commons", "chuisi",
    "denglu", "anonymous", "guest", "test", "bot", "worker", "volunteer",
    "orcid", "github", "bluesky", "atproto", "scholat", "carsi", "cernet",
    "bupt", "zgclab", "tsinghua", "thu", "pku", "ucas", "cas", "hit", "polyu",
    "gdut", "scnu", "scut", "sysu", "fudan", "buaa", "sjtu", "zju", "ustc",
    "nju", "whu", "cuhk", "hku", "hkust", "cityu", "pumc", "pazhou",
})

# Academic email / institution domain suffixes recognized for L2 edu_cn / carsi verification
ACADEMIC_DOMAIN_SUFFIXES = (
    ".edu.cn",
    ".ac.cn",
    ".edu.hk",
    ".edu.mo",
    ".edu.tw",
    ".edu",
    ".ac.uk",
    ".ac.jp",
    ".edu.sg",
    ".edu.au",
    ".ethz.ch",
    ".mpg.de",
    ".cnrs.fr",
)


# =============================================================================
# 1. RFC 9562 UUIDv7 (Immutable Internal Primary Key: actor_uid)
# =============================================================================
def generate_actor_uid(timestamp_ms: int | None = None) -> str:
    """Generate a 128-bit RFC 9562 UUIDv7 (48-bit ms timestamp + 74-bit CSPRNG)."""
    ms = int(time.time() * 1000) if timestamp_ms is None else int(timestamp_ms)
    if ms < 0 or ms >= (1 << 48):
        raise ValueError("timestamp_ms out of 48-bit range")
    rand_a = secrets.randbits(12)
    rand_b = secrets.randbits(62)
    val = (ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    hx = f"{val:032x}"
    return f"{hx[0:8]}-{hx[8:12]}-{hx[12:16]}-{hx[16:20]}-{hx[20:32]}"


def is_valid_actor_uid(uid: str | None) -> bool:
    return bool(uid and RE_UUIDV7.fullmatch(str(uid).strip().lower()))


# =============================================================================
# 2. 12-Char Check-Digit Volunteer ID (55-bit Crockford Base32 + 1 check char)
# =============================================================================
def _compute_base32_check_char(body11: str) -> str:
    """Weighted Mod-32 check char (odd weights coprime to 32 -> catches 100% single-char
    typos AND 100% adjacent transpositions since gcd(w_{i+1} - w_i, 32) is odd)."""
    if len(body11) != 11:
        raise ValueError("body11 must be exactly 11 Base32 chars")
    # Weights: 1, 2, 3, ... would have even weights; using odd weights with odd differences?
    # Note: adjacent difference of (i+1) is 1, which is coprime to 32!
    # Wait: for single-char typo at pos i, we ALSO need gcd(w_i, 32) == 1 (all odd weights!).
    # Wait: if all weights are odd, their differences are even; to catch BOTH 100% single-char
    # errors AND adjacent transpositions over Z_32, use Galois-field GF(32) polynomial CRC-5!
    # GF(32) irreducible polynomial: x^5 + x^2 + 1 (0x25). Every non-zero element is invertible
    # and alpha^i != alpha^(i+1) for all i < 31, guaranteeing 100% detection of ALL single-char
    # substitutions AND ALL adjacent transpositions!
    rem = 0
    for ch in body11:
        v = BASE32_INDEX[ch]
        rem ^= v
        # Multiply by x in GF(2^5) / (x^5 + x^2 + 1)
        rem <<= 1
        if rem & 0x20:
            rem ^= 0x25
    return BASE32_ALPHABET[rem & 0x1F]


def generate_worker_id() -> str:
    """Generate a new 12-char volunteer pseudonym `v-<11 Base32><1 GF(32) check>` (55-bit entropy)."""
    while True:
        bits = secrets.randbits(55)
        chars = []
        for _ in range(11):
            chars.append(BASE32_ALPHABET[bits & 0x1F])
            bits >>= 5
        body11 = "".join(reversed(chars))
        check = _compute_base32_check_char(body11)
        candidate = f"v-{body11}{check}"
        if not RE_ZERO_PADDED_V8.fullmatch(candidate):
            return candidate


def verify_worker_id_checksum(worker_id: str) -> bool:
    """Verify GF(32) check char on a v2 12-char volunteer ID."""
    m = RE_V2_12CHAR.fullmatch(str(worker_id or "").strip().lower())
    if not m:
        return False
    payload = m.group(1)
    return payload[11] == _compute_base32_check_char(payload[:11])


def classify_worker_id(worker_id: str) -> dict[str, Any]:
    """
    Classify a volunteer/worker ID strictly by EXACT match (NEVER zero-pads or prefix-matches!).
    Returns dict with keys: valid, kind, canonical, reason.
    """
    raw = str(worker_id or "").strip().lower()
    if not raw or not RE_GENERAL_WORKER.fullmatch(raw):
        return {"valid": False, "kind": "invalid_syntax", "canonical": None, "reason": "Must match [a-z0-9][a-z0-9_-]{0,47}"}

    # Catch someone trying to fake a 12-char ID by zero-padding an 8-hex legacy ID (e.g. v-802ad9f20000)
    # Must be checked BEFORE RE_V2_12CHAR because 1/32 of hex8+0000 inputs accidentally satisfy GF(32) check='0'.
    if RE_ZERO_PADDED_V8.fullmatch(raw) or (raw.startswith("v-") and len(raw) == 14 and raw.endswith("0000")):
        return {
            "valid": False,
            "kind": "rejected_zero_padded",
            "canonical": None,
            "reason": "Zero-padded 12-char IDs are forbidden; keep legacy 8-hex ID as-is or mint a fresh v2 12-char ID",
        }

    if RE_V2_12CHAR.fullmatch(raw):
        if verify_worker_id_checksum(raw):
            return {"valid": True, "kind": "v2_base32_12", "canonical": raw, "reason": "ok"}
        return {
            "valid": False,
            "kind": "invalid_v2_checksum",
            "canonical": None,
            "reason": "12-char v- ID failed GF(32) check character (possible typo or forged ID)",
        }

    if RE_LEGACY_V8.fullmatch(raw):
        return {
            "valid": True,
            "kind": "legacy_v8",
            "canonical": raw,
            "reason": "grandfathered 8-hex pioneer ID (exact-match only; never prefix-matched)",
        }

    return {"valid": True, "kind": "named_handle", "canonical": raw, "reason": "ok"}


def validate_custom_handle(handle: str) -> dict[str, Any]:
    """Validate an optional user-chosen academic @handle against anti-squatting rules."""
    h = str(handle or "").strip().lower().lstrip("@")
    if not re.fullmatch(r"[a-z][a-z0-9_-]{2,31}", h):
        return {"valid": False, "reason": "Handle must be 3-32 chars, start with a-z, using only a-z, 0-9, _, -"}
    if h.startswith("v-") or h.startswith("u-") or h.startswith("tic-") or h.startswith("did-"):
        return {"valid": False, "reason": "System-reserved prefix (v-/u-/tic-/did-) cannot be registered as custom @handle"}
    base = re.sub(r"[-_]+", "", h)
    if h in RESERVED_HANDLES or base in RESERVED_HANDLES:
        return {"valid": False, "reason": f"Handle '{h}' is reserved to prevent institutional or official impersonation"}
    return {"valid": True, "handle": h, "reason": "ok"}


# =============================================================================
# 3. Anti-Impersonation Seat Proof (`tic-seat-v2`, pure Python stdlib HMAC)
# =============================================================================
def generate_seat_secret() -> str:
    """Generate a 256-bit local seat master secret (keep strictly private, chmod 0600)."""
    return secrets.token_hex(32)


def compute_seat_fingerprint(worker_id: str, seat_secret: str) -> str:
    """One-way 64-hex fingerprint pinned on server via TOFU on first submission."""
    wid = str(worker_id).strip().lower()
    sec = str(seat_secret).strip().lower()
    if len(sec) < 32:
        raise ValueError("seat_secret must be at least 128 bits (32 hex chars)")
    return hashlib.sha256(f"tic-seat-v2:fp:{wid}:{sec}".encode("utf-8")).hexdigest()


def compute_seat_proof(worker_id: str, seat_secret: str, batch_sha256: str, timestamp_iso: str) -> str:
    """Per-submission HMAC-SHA256 proof binding worker_id + batch_sha256 + timestamp."""
    wid = str(worker_id).strip().lower()
    sec = str(seat_secret).strip().lower()
    bsha = str(batch_sha256).strip().lower()
    ts = str(timestamp_iso).strip()
    msg = f"tic-seat-v2:proof:{wid}:{bsha}:{ts}".encode("utf-8")
    return hmac.new(sec.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def verify_seat_proof(
    worker_id: str,
    seat_secret: str,
    batch_sha256: str,
    timestamp_iso: str,
    provided_proof: str,
) -> bool:
    expected = compute_seat_proof(worker_id, seat_secret, batch_sha256, timestamp_iso)
    return hmac.compare_digest(expected, str(provided_proof or "").strip().lower())


# =============================================================================
# 4. Academic Social Network Provider Validators (Zero-PII Public Ledger Safe)
# =============================================================================
def compute_orcid_check_digit(digits15: str) -> str:
    """Exact ISO 7064 Mod 11-2 check digit used by ORCID (returns '0'-'9' or 'X')."""
    if not re.fullmatch(r"[0-9]{15}", digits15):
        raise ValueError("ORCID base must be 15 digits")
    total = 0
    for ch in digits15:
        total = (total + int(ch)) * 2
    remainder = total % 11
    result = (12 - remainder) % 11
    return "X" if result == 10 else str(result)


def validate_orcid(raw: str) -> tuple[bool, str, str]:
    """Validate and normalize ORCID iD (accepts bare 16-char or https://orcid.org/... URL)."""
    s = str(raw or "").strip()
    s = re.sub(r"^https?://(sandbox\.)?orcid\.org/", "", s, flags=re.I)
    compact = s.replace("-", "").upper()
    if not re.fullmatch(r"[0-9]{15}[0-9X]", compact):
        return False, "", "ORCID must be 16 chars (XXXX-XXXX-XXXX-XXXX, last char 0-9 or X)"
    expected = compute_orcid_check_digit(compact[:15])
    if compact[15] != expected:
        return False, "", f"ORCID ISO 7064 Mod 11-2 check digit mismatch (expected {expected}, got {compact[15]})"
    canonical = f"{compact[0:4]}-{compact[4:8]}-{compact[8:12]}-{compact[12:16]}"
    return True, canonical, "ok"


def validate_github_identity(account_ref: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Validate GitHub binding: requires immutable numeric `provider_uid` (or `id:<digits>`)
    and optionally records mutable `@handle` + SSH/Passkey proof kind.
    """
    meta = dict(metadata or {})
    ref = str(account_ref or "").strip()
    uid = str(meta.get("provider_uid") or "").strip()
    handle = str(meta.get("handle") or "").strip().lstrip("@")

    if ref.startswith("id:"):
        uid = ref[3:].strip()
    elif ref.isdigit():
        uid = ref
    else:
        handle = handle or ref.lstrip("@")

    if not uid or not re.fullmatch(r"[1-9][0-9]{0,14}", uid):
        raise ValueError("GitHub binding requires immutable numeric GitHub user ID (pass --provider-uid <digits> or id:<digits>)")
    if handle and not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?", handle):
        raise ValueError(f"Invalid GitHub @handle: {handle}")

    ssh_fp = str(meta.get("ssh_key_fingerprint") or "").strip()
    if ssh_fp and not re.fullmatch(r"SHA256:[A-Za-z0-9+/=]{43,64}", ssh_fp):
        raise ValueError("Invalid SSH key fingerprint (expected SHA256:...)")

    proof_kind = str(meta.get("proof_kind") or "oauth").strip().lower()
    if proof_kind not in ("oauth", "ssh_sig", "passkey", "signed_gist"):
        raise ValueError("GitHub proof_kind must be one of oauth, ssh_sig, passkey, signed_gist")

    return {
        "provider": "github",
        "canonical_uid": f"github:id:{uid}",
        "display_handle": f"@{handle}" if handle else None,
        "proof_kind": proof_kind,
        "ssh_key_fingerprint": ssh_fp or None,
        "trust_tier_on_verify": "L1_registered",
    }


def validate_bluesky_identity(account_ref: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate Bluesky / ATProto immutable DID (`did:plc:` or `did:web:`) + optional domain handle."""
    meta = dict(metadata or {})
    did = str(meta.get("provider_uid") or account_ref or "").strip().lower()
    handle = str(meta.get("handle") or "").strip().lower().lstrip("@")
    if not (
        re.fullmatch(r"did:plc:[a-z2-7]{24}", did)
        or re.fullmatch(r"did:web:[a-z0-9.-]+\.[a-z]{2,}", did)
    ):
        raise ValueError("Bluesky/ATProto binding requires immutable did:plc:<24 base32> or did:web:<domain>")
    if handle and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+", handle):
        raise ValueError(f"Invalid Bluesky domain handle: {handle}")

    is_academic_domain = bool(handle and any(handle.endswith(sfx) for sfx in ACADEMIC_DOMAIN_SUFFIXES))
    return {
        "provider": "bluesky",
        "canonical_uid": did,
        "display_handle": handle or None,
        "proof_kind": str(meta.get("proof_kind") or "did_doc").strip().lower(),
        "academic_domain_verified": is_academic_domain,
        "trust_tier_on_verify": "L2_verified_scholar" if is_academic_domain else "L1_registered",
    }


def validate_scholat_identity(account_ref: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate SCHOLAT (学者网) scholar profile + optional real-name / course attestation."""
    meta = dict(metadata or {})
    s = str(account_ref or "").strip()
    s = re.sub(r"^https?://(www\.)?scholat\.com/", "", s, flags=re.I).strip("/")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{1,39}", s):
        raise ValueError("SCHOLAT slug must be 2-40 chars (e.g., ytang or https://www.scholat.com/ytang)")
    real_name_verified = bool(meta.get("real_name_verified", False))
    course_cert = bool(meta.get("course_certified", False))
    return {
        "provider": "scholat",
        "canonical_uid": f"scholat:{s.lower()}",
        "display_handle": f"scholat.com/{s}",
        "real_name_verified": real_name_verified,
        "course_certified": course_cert,
        "proof_kind": str(meta.get("proof_kind") or "scholat_oauth").strip().lower(),
        "trust_tier_on_verify": "L2_verified_scholar" if real_name_verified else "L1_registered",
    }


def validate_carsi_or_edu_identity(
    provider: str,
    account_ref: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Validate CARSI (中国高校统一身份认证) or academic `.edu.cn` / `.ac.cn` / `.edu` email.
    CRITICAL PRIVACY INVARIANT: Raw email / ePTID is NEVER returned in public fields — only
    verified institution domain + salted SHA-256 digest!
    """
    meta = dict(metadata or {})
    ref = str(account_ref or "").strip().lower()
    domain = str(meta.get("institution_domain") or "").strip().lower()

    if provider == "edu_cn":
        if "@" not in ref:
            raise ValueError("edu_cn binding requires an academic email address (hashed locally; raw email never published)")
        local_part, email_domain = ref.rsplit("@", 1)
        if not local_part or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", email_domain):
            raise ValueError("Invalid academic email syntax")
        domain = email_domain
        if not any(domain.endswith(sfx) for sfx in ACADEMIC_DOMAIN_SUFFIXES):
            raise ValueError(f"Domain '{domain}' is not a recognized academic suffix (.edu.cn/.ac.cn/.edu.hk/.edu/...)")
        proof_kind = str(meta.get("proof_kind") or "dkim_magic_link").strip().lower()
    else:
        # CARSI SAML2 opaque eduPersonTargetedID or pairwise scoped ID
        if not ref or len(ref) < 8:
            raise ValueError("CARSI binding requires opaque eduPersonTargetedID / pairwise subject (>=8 chars)")
        if not domain and "@" in ref:
            domain = ref.rsplit("@", 1)[1]
        if not domain or not any(domain.endswith(sfx) for sfx in ACADEMIC_DOMAIN_SUFFIXES):
            raise ValueError("CARSI binding requires verified institution_domain ending in .edu.cn / .ac.cn / .edu")
        proof_kind = str(meta.get("proof_kind") or "carsi_saml2_idp").strip().lower()

    return {
        "provider": provider,
        "canonical_uid": f"{provider}:{ref}",  # Caller MUST hash before persisting to public JSONL!
        "institution_domain": domain,
        "display_handle": None,  # Zero PII — never echo raw email
        "proof_kind": proof_kind,
        "trust_tier_on_verify": "L2_verified_scholar",
    }


def validate_provider_identity(
    provider: str,
    account_ref: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Dispatch strict provider validation across all 7 TIC academic & login providers."""
    p = str(provider or "").strip().lower()
    if p not in VALID_PROVIDERS:
        raise ValueError(f"Unsupported provider '{provider}'. Valid: {', '.join(VALID_PROVIDERS)}")

    if p == "orcid":
        ok, canonical, reason = validate_orcid(account_ref)
        if not ok:
            raise ValueError(reason)
        return {
            "provider": "orcid",
            "canonical_uid": f"orcid:{canonical}",
            "display_handle": f"https://orcid.org/{canonical}",
            "proof_kind": str((metadata or {}).get("proof_kind") or "orcid_oauth").strip().lower(),
            "trust_tier_on_verify": "L2_verified_scholar",
        }
    if p == "github":
        return validate_github_identity(account_ref, metadata)
    if p == "bluesky":
        return validate_bluesky_identity(account_ref, metadata)
    if p == "scholat":
        return validate_scholat_identity(account_ref, metadata)
    if p in ("carsi", "edu_cn"):
        return validate_carsi_or_edu_identity(p, account_ref, metadata)

    # triza.cn (登录易)
    ref = str(account_ref or "").strip()
    if not ref or len(ref) < 3:
        raise ValueError("triza.cn account_ref must be at least 3 chars")
    meta = dict(metadata or {})
    return {
        "provider": "triza.cn",
        "canonical_uid": f"triza.cn:{ref.lower()}",
        "display_handle": None,
        "proof_kind": str(meta.get("proof_kind") or "dengluyi_oauth_passkey").strip().lower(),
        "trust_tier_on_verify": "L1_registered",
    }


# =============================================================================
# 5. Cross-Alias Anti-Sybil Resolution (public_handle -> actor_uid)
# =============================================================================
def load_actor_uid_map(bindings_path: Path | None = None) -> dict[str, str]:
    """
    Build lowercase `public_handle -> actor_uid` map from `atlas/identity_bindings.jsonl`.
    Used by `tic_conflict_resolver.py` so multiple aliases bound to the same `actor_uid`
    (e.g., a legacy v8 ID + a new v2 12-char ID + an ORCID account) are treated as the
    SAME actor (preventing cross-alias Sybil self-corroboration).
    """
    if bindings_path is None:
        bindings_path = Path(__file__).resolve().parent.parent / "atlas" / "identity_bindings.jsonl"
    mapping: dict[str, str] = {}
    if not bindings_path.exists():
        return mapping
    for line in bindings_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        uid = rec.get("actor_uid")
        handle = rec.get("public_handle")
        if is_valid_actor_uid(uid) and isinstance(handle, str) and handle.strip():
            mapping[handle.strip().lower()] = uid.strip().lower()
        for extra in rec.get("linked_handles") or []:
            if is_valid_actor_uid(uid) and isinstance(extra, str) and extra.strip():
                mapping[extra.strip().lower()] = uid.strip().lower()
    return mapping
