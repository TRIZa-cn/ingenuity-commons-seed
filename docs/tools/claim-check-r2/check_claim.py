"""Offline TIC batch readiness check. Read only; no network, no account linking."""

import argparse
import hashlib
import hmac
import json
import re
from pathlib import Path


def read_json(path):
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(handle, store, catalog):
    if not isinstance(handle, str) or not re.fullmatch(r"v-[a-z0-9_-]{1,64}", handle):
        raise ValueError
    rows = store["receipts"] if "receipts" in store else {store["batch_sha256"]: store}
    if not isinstance(rows, dict):
        raise ValueError
    matches = set()
    for batch, row in rows.items():
        if not isinstance(row, dict) or row.get("handle") != handle:
            continue
        ref = catalog.get(batch)
        if not ref or ref[0] != handle or row.get("batch_sha256") != batch:
            continue
        secret = row.get("local_secret")
        if not isinstance(secret, str) or not re.fullmatch("[a-f0-9]{32}", secret):
            continue
        value = hashlib.sha256(f"tic-claim-v1:{secret}:{batch}".encode()).hexdigest()
        if hmac.compare_digest(value, ref[1]):
            matches.add(batch)
    return matches


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Check your own TIC receipts offline. Never send the receipts file."
    )
    p.add_argument("handle", help="original public v- handle")
    p.add_argument(
        "--file",
        type=Path,

    )
    a = p.parse_args()
    try:
        root = Path.home() / ".tic-volunteer"
        catalog = read_json(Path(__file__).with_name("public.json"))
        if a.file:
            files = [a.file]
        else:
            files = [root / "claim_receipts.json"]
            files += [root / "claims" / (batch + ".json")
                      for batch, ref in catalog.items()
                      if ref[0] == a.handle and re.fullmatch("[a-f0-9]{64}", batch)]
            files = [p for p in files if p.is_file() and not p.is_symlink()]
        if not files:
            raise ValueError
        found = set()
        failed = 0
        for path in files:
            try:
                found.update(check(a.handle, read_json(path), catalog))
            except (OSError, KeyError, ValueError, TypeError, RecursionError):
                failed += 1
        if failed and not found:
            raise ValueError
        if failed:
            print("SKIPPED_UNREADABLE", failed)
        n = len(found)
    except (OSError, KeyError, ValueError, TypeError, RecursionError):
        print("UNREADABLE - check file path and format locally. Never share this file.")
        raise SystemExit(2)
    print("LOCAL_MATCH" if n else "NO_LOCAL_MATCH", n)
    raise SystemExit(0 if n else 1)
