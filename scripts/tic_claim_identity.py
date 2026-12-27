#!/usr/bin/env python3
"""
TIC Volunteer Offline Claim Commitment & Optional triza.cn / ORCID / GitHub Binding CLI (v1.1)
==============================================================================================
Pure Python 3 standard library. Zero PII stored in public repo.

Commands:
  commit  --handle <public_handle> --batch-sha256 <hex64>
          Generates a local 16-byte random secret saved ONLY to ~/.tic-volunteer/claim_receipts.json
          and outputs the one-way `claim_commitment` safe to embed in public `.manifest.json`.

  bind    --handle <public_handle> --provider <triza.cn|orcid|github>
          --account-ref <public_id_or_handle> --batch-sha256 <hex64> [--secret <hex>]
          Verifies local secret against commitment and appends a zero-PII binding record to
          `atlas/identity_bindings.jsonl` (without ever writing the raw secret to the repo).

  verify  --commitment <hex64> --batch-sha256 <hex64> --secret <hex>
          Deterministically verifies whether a volunteer's local secret proves authorship of a batch.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BINDINGS_PATH = REPO_ROOT / "atlas" / "identity_bindings.jsonl"
LOCAL_STORE = Path.home() / ".tic-volunteer" / "claim_receipts.json"
VALID_PROVIDERS = ("triza.cn", "orcid", "github")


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


def cmd_commit(args: argparse.Namespace) -> None:
    bsha = args.batch_sha256.strip().lower()
    if len(bsha) != 64:
        raise SystemExit("batch_sha256 must be 64 hex chars.")
    secret = secrets.token_hex(16)
    commitment = compute_commitment(secret, bsha)
    store = load_local_receipts()
    store["receipts"][bsha] = {
        "handle": args.handle,
        "batch_sha256": bsha,
        "local_secret": secret,
        "claim_commitment": commitment,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    save_local_receipts(store)
    print(json.dumps({
        "status": "OK",
        "handle": args.handle,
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


def cmd_bind(args: argparse.Namespace) -> None:
    bsha = args.batch_sha256.strip().lower()
    secret = args.secret
    if not secret:
        store = load_local_receipts()
        rec = store.get("receipts", {}).get(bsha)
        if not rec:
            raise SystemExit("No local secret found for this batch_sha256; pass --secret explicitly.")
        secret = rec["local_secret"]

    commitment = compute_commitment(secret, bsha)
    if args.expected_commitment and commitment != args.expected_commitment.strip().lower():
        raise SystemExit("VERIFICATION_FAILED: local secret does not match expected_commitment.")

    binding = {
        "schema": "tic.identity_binding.v1",
        "bound_at_utc": datetime.now(timezone.utc).isoformat(),
        "public_handle": args.handle,
        "entity_type": args.entity_type,
        "provider": args.provider,
        "account_ref_hash": hash_account_ref(args.provider, args.account_ref),
        "batch_sha256": bsha,
        "claim_commitment": commitment,
        "verification_mode": "offline_salted_sha256_proof",
        "status": "pending_provider_attestation" if args.provider == "triza.cn" else "self_attested",
    }
    if args.apply:
        BINDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with BINDINGS_PATH.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(binding, ensure_ascii=False) + "\n")
    print(json.dumps(binding, ensure_ascii=False, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="TIC Volunteer Claim & Account Binding CLI v1.1")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("commit", help="Generate offline local secret & public claim_commitment")
    p1.add_argument("--handle", required=True)
    p1.add_argument("--batch-sha256", required=True)
    p1.set_defaults(func=cmd_commit)

    p2 = sub.add_parser("verify", help="Verify local secret against public claim_commitment")
    p2.add_argument("--commitment", required=True)
    p2.add_argument("--batch-sha256", required=True)
    p2.add_argument("--secret", required=True)
    p2.set_defaults(func=cmd_verify)

    p3 = sub.add_parser("bind", help="Bind verified volunteer batch/handle to triza.cn / ORCID / GitHub")
    p3.add_argument("--handle", required=True)
    p3.add_argument("--entity-type", choices=["individual", "team"], default="individual")
    p3.add_argument("--provider", choices=VALID_PROVIDERS, required=True)
    p3.add_argument("--account-ref", required=True, help="Public account ref (hashed before writing; zero PII)")
    p3.add_argument("--batch-sha256", required=True)
    p3.add_argument("--secret", default=None)
    p3.add_argument("--expected-commitment", default=None)
    p3.add_argument("--apply", action="store_true", help="Append zero-PII record to atlas/identity_bindings.jsonl")
    p3.set_defaults(func=cmd_bind)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
