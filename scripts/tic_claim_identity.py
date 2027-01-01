#!/usr/bin/env python3
"""
TIC Volunteer Offline Claim Commitment & Academic Social Identity Binding CLI (v2.0)
====================================================================================
Pure Python 3 standard library. Zero PII stored in public repo.

Supports 7 pre-reserved identity providers:
  - triza.cn  (登录易: WeChat / Feishu / Passkey / Magic Link + real name / nickname)
  - orcid     (16-digit ORCID iD with strict ISO 7064 Mod 11-2 checksum)
  - github    (immutable numeric GitHub user ID + mutable @handle + SSH/Passkey proof)
  - bluesky   (ATProto immutable did:plc / did:web + domain handle self-verification)
  - scholat   (学者网 real-name scholar profile + course certification)
  - carsi     (China CERNET CARSI SAML2 opaque eduPersonTargetedID + institution domain)
  - edu_cn    (Academic .edu.cn / .ac.cn / .edu.hk / .edu DKIM/Magic-Link; raw email hashed only)

Commands:
  new-id  Mint a new 12-char check-digit volunteer ID (`v-<11 Base32><1 GF(32) check>`),
          immutable UUIDv7 `actor_uid`, and local 256-bit anti-impersonation `seat_secret`.
  check-id --handle <id>
          Verify ID classification (`v2_base32_12`, `legacy_v8`, `named_handle`) & checksum.
  commit  --handle <public_handle> --batch-sha256 <hex64>
          Generate local 16-byte random secret saved ONLY to ~/.tic-volunteer/claim_receipts.json
          and output one-way `claim_commitment` safe to embed in public `.manifest.json`.
  bind    --handle <public_handle> --provider <provider> --account-ref <ref>
          --batch-sha256 <hex64> [--actor-uid <uuidv7>] [--provider-uid <uid>] ...
          Validate provider format/checksum, verify local secret, and append a zero-PII
          v2 binding record to `atlas/identity_bindings.jsonl`.
  verify  --commitment <hex64> --batch-sha256 <hex64> --secret <hex>
          Deterministically verify whether a volunteer's local secret proves batch authorship.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .tic_identity import (
        VALID_PROVIDERS,
        classify_worker_id,
        compute_seat_fingerprint,
        generate_actor_uid,
        generate_seat_secret,
        generate_worker_id,
        is_valid_actor_uid,
        validate_custom_handle,
        validate_provider_identity,
    )
else:
    from tic_identity import (
        VALID_PROVIDERS,
        classify_worker_id,
        compute_seat_fingerprint,
        generate_actor_uid,
        generate_seat_secret,
        generate_worker_id,
        is_valid_actor_uid,
        validate_custom_handle,
        validate_provider_identity,
    )

REPO_ROOT = Path(__file__).resolve().parent.parent
BINDINGS_PATH = REPO_ROOT / "atlas" / "identity_bindings.jsonl"
LOCAL_STORE = Path.home() / ".tic-volunteer" / "claim_receipts.json"


def compute_commitment(local_secret: str, batch_sha256: str) -> str:
    payload = f"tic-claim-v1:{local_secret.strip()}:{batch_sha256.strip().lower()}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def hash_account_ref(provider: str, account_ref: str) -> str:
    payload = f"tic-acct-v1:{provider.strip().lower()}:{account_ref.strip()}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_local_receipts() -> dict:
    if LOCAL_STORE.exists():
        return json.loads(LOCAL_STORE.read_text(encoding="utf-8"))
    return {"schema": "tic.local_claim_receipts.v1", "receipts": {}}


def save_local_receipts(data: dict) -> None:
    LOCAL_STORE.parent.mkdir(parents=True, exist_ok=True)
    LOCAL_STORE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(LOCAL_STORE, 0o600)
    except OSError:
        pass


def cmd_new_id(args: argparse.Namespace) -> None:
    wid = generate_worker_id()
    uid = generate_actor_uid()
    sec = generate_seat_secret()
    fp = compute_seat_fingerprint(wid, sec)
    print(json.dumps({
        "worker_id": wid,
        "id_kind": "v2_base32_12",
        "actor_uid": uid,
        "seat_fingerprint": fp,
        "seat_secret_note": "Generated in memory; never publish seat_secret.",
        **({"seat_secret": sec} if args.show_secret else {}),
    }, ensure_ascii=False, indent=2))


def cmd_check_id(args: argparse.Namespace) -> None:
    info = classify_worker_id(args.handle)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    if not info["valid"]:
        raise SystemExit(1)


def cmd_commit(args: argparse.Namespace) -> None:
    bsha = args.batch_sha256.strip().lower()
    if len(bsha) != 64:
        raise SystemExit("batch_sha256 must be 64 hex chars.")
    info = classify_worker_id(args.handle)
    if not info["valid"]:
        raise SystemExit(f"INVALID_HANDLE: {info['reason']}")
    secret = secrets.token_hex(16)
    commitment = compute_commitment(secret, bsha)
    store = load_local_receipts()
    store["receipts"][bsha] = {
        "handle": info["canonical"],
        "batch_sha256": bsha,
        "local_secret": secret,
        "claim_commitment": commitment,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    save_local_receipts(store)
    print(json.dumps({
        "status": "OK",
        "handle": info["canonical"],
        "id_kind": info["kind"],
        "batch_sha256": bsha,
        "claim_commitment": commitment,
        "local_secret_saved_to": str(LOCAL_STORE),
        "warning": "Keep local_secret private; publish ONLY claim_commitment.",
    }, ensure_ascii=False, indent=2))


def cmd_verify(args: argparse.Namespace) -> None:
    actual = compute_commitment(args.secret, args.batch_sha256)
    ok = actual == args.commitment.strip().lower()
    print(json.dumps({"verified": ok, "expected": args.commitment.strip().lower(), "actual": actual}, indent=2))
    if not ok:
        raise SystemExit(1)


def build_binding_record(
    *,
    handle: str,
    provider: str,
    account_ref: str,
    batch_sha256: str,
    secret: str,
    expected_commitment: str | None = None,
    entity_type: str = "individual",
    actor_uid: str | None = None,
    provider_uid: str | None = None,
    provider_handle: str | None = None,
    institution_domain: str | None = None,
    ssh_key_fingerprint: str | None = None,
    proof_kind: str | None = None,
    real_name_verified: bool = False,
    course_certified: bool = False,
    custom_handle: str | None = None,
    linked_handles: list[str] | None = None,
) -> dict:
    id_info = classify_worker_id(handle)
    if not id_info["valid"]:
        raise ValueError(f"INVALID_HANDLE: {id_info['reason']}")

    bsha = batch_sha256.strip().lower()
    if len(bsha) != 64:
        raise ValueError("batch_sha256 must be 64 hex chars.")

    commitment = compute_commitment(secret, bsha)
    if expected_commitment and commitment != expected_commitment.strip().lower():
        raise ValueError("VERIFICATION_FAILED: local secret does not match expected_commitment.")

    uid = actor_uid.strip().lower() if actor_uid else generate_actor_uid()
    if not is_valid_actor_uid(uid):
        raise ValueError("actor_uid must be a valid RFC 9562 UUIDv7.")

    if custom_handle:
        ch = validate_custom_handle(custom_handle)
        if not ch["valid"]:
            raise ValueError(f"INVALID_CUSTOM_HANDLE: {ch['reason']}")
        custom_handle = ch["handle"]

    meta = {
        "provider_uid": provider_uid,
        "handle": provider_handle,
        "institution_domain": institution_domain,
        "ssh_key_fingerprint": ssh_key_fingerprint,
        "proof_kind": proof_kind,
        "real_name_verified": real_name_verified,
        "course_certified": course_certified,
    }
    prov = validate_provider_identity(provider, account_ref, meta)

    # Zero-PII public binding: always store salted hash of canonical provider UID;
    # never write raw emails or secrets to git!
    extra_handles = []
    for lh in (linked_handles or []):
        linfo = classify_worker_id(lh)
        if not linfo["valid"]:
            raise ValueError(f"INVALID_LINKED_HANDLE '{lh}': {linfo['reason']}")
        if linfo["canonical"] != id_info["canonical"] and linfo["canonical"] not in extra_handles:
            extra_handles.append(linfo["canonical"])

    record = {
        "schema": "tic.identity_binding.v2",
        "bound_at_utc": datetime.now(timezone.utc).isoformat(),
        "actor_uid": uid,
        "public_handle": id_info["canonical"],
        "alias_kind": id_info["kind"],
        "linked_handles": extra_handles,
        "custom_handle": custom_handle,
        "entity_type": entity_type,
        "provider": prov["provider"],
        "provider_uid_hash": hash_account_ref(prov["provider"], prov["canonical_uid"]),
        "account_ref_hash": hash_account_ref(prov["provider"], prov["canonical_uid"]),
        "display_handle": prov.get("display_handle"),
        "institution_domain": prov.get("institution_domain"),
        "proof_kind": prov.get("proof_kind"),
        "trust_tier_target": prov.get("trust_tier_on_verify"),
        "batch_sha256": bsha,
        "claim_commitment": commitment,
        "verification_mode": "offline_salted_sha256_proof",
        "status": "pending_provider_attestation",
    }
    if prov["provider"] == "scholat":
        record["real_name_verified"] = bool(prov.get("real_name_verified"))
        record["course_certified"] = bool(prov.get("course_certified"))
    if prov["provider"] == "github" and prov.get("ssh_key_fingerprint"):
        record["ssh_key_fingerprint"] = prov["ssh_key_fingerprint"]
    if prov["provider"] == "bluesky":
        record["academic_domain_verified"] = bool(prov.get("academic_domain_verified"))
    return record


def cmd_bind(args: argparse.Namespace) -> None:
    bsha = args.batch_sha256.strip().lower()
    secret = args.secret
    if not secret:
        store = load_local_receipts()
        rec = store.get("receipts", {}).get(bsha)
        if not rec:
            raise SystemExit("No local secret found for this batch_sha256; pass --secret explicitly.")
        secret = rec["local_secret"]

    try:
        binding = build_binding_record(
            handle=args.handle,
            provider=args.provider,
            account_ref=args.account_ref,
            batch_sha256=bsha,
            secret=secret,
            expected_commitment=args.expected_commitment,
            entity_type=args.entity_type,
            actor_uid=args.actor_uid,
            provider_uid=args.provider_uid,
            provider_handle=args.provider_handle,
            institution_domain=args.institution_domain,
            ssh_key_fingerprint=args.ssh_key_fingerprint,
            proof_kind=args.proof_kind,
            real_name_verified=args.real_name_verified,
            course_certified=args.course_certified,
            custom_handle=args.custom_handle,
            linked_handles=args.link_handle,
        )
    except ValueError as err:
        raise SystemExit(str(err))

    if args.apply:
        BINDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with BINDINGS_PATH.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(binding, ensure_ascii=False) + "\n")
    print(json.dumps(binding, ensure_ascii=False, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="TIC Volunteer Claim & Academic Identity Binding CLI v2.0")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p0 = sub.add_parser("new-id", help="Mint a new 12-char check-digit volunteer ID + UUIDv7 actor_uid")
    p0.add_argument("--show-secret", action="store_true", help="Also print the local seat_secret (keep private!)")
    p0.set_defaults(func=cmd_new_id)

    p0b = sub.add_parser("check-id", help="Validate volunteer ID kind and GF(32) check character")
    p0b.add_argument("--handle", required=True)
    p0b.set_defaults(func=cmd_check_id)

    p1 = sub.add_parser("commit", help="Generate offline local secret & public claim_commitment")
    p1.add_argument("--handle", required=True)
    p1.add_argument("--batch-sha256", required=True)
    p1.set_defaults(func=cmd_commit)

    p2 = sub.add_parser("verify", help="Verify local secret against public claim_commitment")
    p2.add_argument("--commitment", required=True)
    p2.add_argument("--batch-sha256", required=True)
    p2.add_argument("--secret", required=True)
    p2.set_defaults(func=cmd_verify)

    p3 = sub.add_parser("bind", help="Bind verified volunteer handle to ORCID / GitHub / Bluesky / SCHOLAT / CARSI / edu_cn / triza.cn")
    p3.add_argument("--handle", required=True)
    p3.add_argument("--entity-type", choices=["individual", "team"], default="individual")
    p3.add_argument("--provider", choices=VALID_PROVIDERS, required=True)
    p3.add_argument("--account-ref", required=True, help="Provider identifier (ORCID / GitHub id:<num> / did:plc / scholat slug / edu email / CARSI ePTID)")
    p3.add_argument("--batch-sha256", required=True)
    p3.add_argument("--secret", default=None)
    p3.add_argument("--expected-commitment", default=None)
    p3.add_argument("--actor-uid", default=None, help="Existing UUIDv7 actor_uid (generated automatically if omitted)")
    p3.add_argument("--provider-uid", default=None, help="Immutable provider UID (e.g., numeric GitHub user ID or did:plc)")
    p3.add_argument("--provider-handle", default=None, help="Mutable display handle (e.g., GitHub @handle or Bluesky domain)")
    p3.add_argument("--institution-domain", default=None, help="Verified institution domain (e.g., scnu.edu.cn, bupt.edu.cn)")
    p3.add_argument("--ssh-key-fingerprint", default=None, help="Optional GitHub SSH key SHA256 fingerprint")
    p3.add_argument("--proof-kind", default=None, help="Proof method (oauth, ssh_sig, passkey, did_doc, scholat_oauth, carsi_saml2_idp, dkim_magic_link)")
    p3.add_argument("--real-name-verified", action="store_true", help="SCHOLAT real-name scholar flag (confirmed by server OAuth)")
    p3.add_argument("--course-certified", action="store_true", help="SCHOLAT course certification flag")
    p3.add_argument("--custom-handle", default=None, help="Optional custom @handle checked against anti-squatting list")
    p3.add_argument("--link-handle", action="append", default=[], help="Additional legacy/new volunteer ID belonging to same actor_uid")
    p3.add_argument("--apply", action="store_true", help="Append zero-PII v2 record to atlas/identity_bindings.jsonl")
    p3.set_defaults(func=cmd_bind)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
