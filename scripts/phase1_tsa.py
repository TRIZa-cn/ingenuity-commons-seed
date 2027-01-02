"""RFC 3161 Time-Stamp Authority (TSA) requester and offline verifier for TIC-RFC-0001 v1.2.1.

Pure Python standard library wrapper around OpenSSL `ts` (`-query`, `-reply`, `-verify`).
Security invariant: offline verification ALWAYS requires an externally pinned Root CA certificate
path and NEVER trusts any CA certificate embedded inside an untrusted verification bundle.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import verify_tic_commit_vectors as v

DEFAULT_TSA_URL = "https://freetsa.org/tsr"
DEFAULT_TSA_PROVIDER = "freetsa.org"

_WINDOWS_OPENSSL_CANDIDATES = (
    r"C:\Program Files\Git\usr\bin\openssl.exe",
    r"C:\Program Files (x86)\Git\usr\bin\openssl.exe",
    r"C:\Program Files\OpenSSL-Win64\bin\openssl.exe",
)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sth_imprint_hex(sth_payload: dict[str, Any]) -> str:
    """Compute SHA256(UTF8('TIC-STH-V1.2.1\\n' + JCS(sth_payload))) per TIC-RFC-0001 §2.1."""
    if (
        not isinstance(sth_payload, dict)
        or sth_payload.get("schema") != "tic.ctlog_sth.v1.2.1"
    ):
        raise ValueError("invalid sth_payload schema")
    msg = ("TIC-STH-V1.2.1\n" + v.jcs_dumps(sth_payload)).encode("utf-8")
    return sha256_hex(msg)


def find_openssl(openssl_bin: str | None = None) -> str:
    """Locate an OpenSSL binary supporting `ts` subcommands across Linux, macOS, and Windows."""
    candidates: list[str] = []
    if openssl_bin:
        candidates.append(openssl_bin)
    env_bin = os.environ.get("TIC_OPENSSL_BIN")
    if env_bin:
        candidates.append(env_bin)
    found = shutil.which("openssl")
    if found:
        candidates.append(found)
    if os.name == "nt":
        candidates.extend(_WINDOWS_OPENSSL_CANDIDATES)
    for cand in candidates:
        if cand and Path(cand).is_file():
            return cand
    raise RuntimeError(
        "openssl binary not found; install OpenSSL or set TIC_OPENSSL_BIN for RFC 3161 verification"
    )


def _parse_openssl_gentime(raw: str) -> str:
    """Convert OpenSSL 'Jan  2 05:32:45.658 2027 GMT' or 'Jan  2 05:32:45 2027 GMT' to ISO-8601 UTC."""
    s = " ".join(raw.strip().split())
    for fmt in ("%b %d %H:%M:%S.%f %Y GMT", "%b %d %H:%M:%S %Y GMT"):
        try:
            dt = datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
            if dt.microsecond:
                return (
                    dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"
                )
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue
    return s


def parse_tsr_text(tsr_bytes: bytes, openssl_bin: str | None = None) -> dict[str, str]:
    """Inspect a DER RFC 3161 TimeStampResp using `openssl ts -reply -text`."""
    ossl = find_openssl(openssl_bin)
    with tempfile.TemporaryDirectory() as tmp:
        tsr_path = Path(tmp) / "resp.tsr"
        tsr_path.write_bytes(tsr_bytes)
        proc = subprocess.run(
            [ossl, "ts", "-reply", "-in", str(tsr_path), "-text"],
            timeout=15,
            capture_output=True,
            text=True,
        )
    if proc.returncode != 0:
        raise ValueError(f"invalid RFC 3161 TSR: {proc.stderr.strip()}")
    out: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        s = line.strip()
        if s.startswith("Status:"):
            out["status"] = s.split(":", 1)[1].strip()
        elif s.startswith("Hash Algorithm:"):
            out["hash_algorithm"] = s.split(":", 1)[1].strip().lower()
        elif s.startswith("Serial number:"):
            out["serial_hex"] = s.split(":", 1)[1].strip()
        elif s.startswith("Policy OID:"):
            out["policy_oid"] = s.split(":", 1)[1].strip()
        elif s.startswith("Time stamp:"):
            raw_ts = s.split(":", 1)[1].strip()
            out["gen_time_raw"] = raw_ts
            out["gen_time_utc"] = _parse_openssl_gentime(raw_ts)
        elif s.startswith("TSA:"):
            out["tsa_name"] = s.split(":", 1)[1].strip()
    return out


def verify_rfc3161_tsr(
    sth_payload: dict[str, Any],
    tsr_bytes: bytes,
    ca_cert_path: str | Path,
    *,
    openssl_bin: str | None = None,
) -> dict[str, str]:
    """Verify an RFC 3161 `.tsr` OFFLINE against a pinned Root CA cert and recomputed STH imprint.

    Fails closed (`ValueError`) on any signature, certificate-chain, status, algorithm, or imprint error.
    """
    ca_path = Path(ca_cert_path)
    if not ca_path.is_file():
        raise ValueError(f"pinned TSA CA certificate not found: {ca_path}")
    if not tsr_bytes:
        raise ValueError("empty RFC 3161 TSR bytes")

    expected_imprint = sth_imprint_hex(sth_payload)
    ossl = find_openssl(openssl_bin)

    with tempfile.TemporaryDirectory() as tmp:
        tsr_path = Path(tmp) / "resp.tsr"
        tsr_path.write_bytes(tsr_bytes)
        proc = subprocess.run(
            [
                ossl,
                "ts",
                "-verify",
                "-in",
                str(tsr_path),
                "-digest",
                expected_imprint,
                "-CAfile",
                str(ca_path),
                "-crl_check",
            ],
            timeout=15,
            capture_output=True,
            text=True,
        )
    if proc.returncode != 0 or "Verification: OK" not in proc.stdout:
        raise ValueError(
            f"RFC 3161 offline verification failed: {proc.stdout.strip()} {proc.stderr.strip()}".strip()
        )

    meta = parse_tsr_text(tsr_bytes, openssl_bin=ossl)
    if meta.get("status") != "Granted.":
        raise ValueError(f"unexpected RFC 3161 status: {meta.get('status')!r}")
    if meta.get("hash_algorithm") not in ("sha256", "sha-256"):
        raise ValueError(
            f"unexpected RFC 3161 hash algorithm: {meta.get('hash_algorithm')!r}"
        )

    return {
        "imprint_sha256": expected_imprint,
        "tsr_sha256": sha256_hex(tsr_bytes),
        "ca_cert_sha256": sha256_hex(ca_path.read_bytes()),
        "serial_hex": meta.get("serial_hex", ""),
        "gen_time_utc": meta.get("gen_time_utc", ""),
        "policy_oid": meta.get("policy_oid", ""),
    }


def request_rfc3161_tsr(
    sth_payload: dict[str, Any],
    *,
    tsa_url: str = DEFAULT_TSA_URL,
    ca_cert_path: str | Path | None = None,
    timeout: int = 25,
    openssl_bin: str | None = None,
) -> tuple[bytes, dict[str, str]]:
    """Request a real RFC 3161 `.tsr` from a third-party TSA over `sth_imprint_hex(sth_payload)`."""
    imprint = sth_imprint_hex(sth_payload)
    ossl = find_openssl(openssl_bin)
    with tempfile.TemporaryDirectory() as tmp:
        tsq_path = Path(tmp) / "req.tsq"
        proc = subprocess.run(
            [
                ossl,
                "ts",
                "-query",
                "-digest",
                imprint,
                "-sha256",
                "-cert",
                "-out",
                str(tsq_path),
            ],
            timeout=15,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"openssl ts -query failed: {proc.stderr.strip()}")
        tsq_bytes = tsq_path.read_bytes()

    req = urllib.request.Request(
        tsa_url,
        data=tsq_bytes,
        headers={
            "Content-Type": "application/timestamp-query",
            "User-Agent": "tic-phase1-tsa/1.2.1",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        tsr_bytes = resp.read(65537)
        if len(tsr_bytes) > 65536:
            raise ValueError("oversize response")

    if ca_cert_path is not None:
        meta = verify_rfc3161_tsr(
            sth_payload, tsr_bytes, ca_cert_path, openssl_bin=ossl
        )
    else:
        parsed = parse_tsr_text(tsr_bytes, openssl_bin=ossl)
        meta = {
            "imprint_sha256": imprint,
            "tsr_sha256": sha256_hex(tsr_bytes),
            "serial_hex": parsed.get("serial_hex", ""),
            "gen_time_utc": parsed.get("gen_time_utc", ""),
            "policy_oid": parsed.get("policy_oid", ""),
        }
    return tsr_bytes, meta


def build_rfc3161_witness(
    sth_payload: dict[str, Any],
    tsr_bytes: bytes,
    meta: dict[str, str],
    *,
    tsa_provider: str = DEFAULT_TSA_PROVIDER,
    tsa_endpoint: str = DEFAULT_TSA_URL,
    tsr_file: str | None = None,
    ca_cert_ref: str | None = None,
) -> dict[str, Any]:
    """Construct a standardized `operator_independent_witness` record for `tic.anchor_receipt.v1.2.1`."""
    out: dict[str, Any] = {
        "witness_class": "operator_independent_witness",
        "type": "rfc3161_tsa",
        "tsa_provider": tsa_provider,
        "tsa_endpoint": tsa_endpoint,
        "imprint_domain_prefix": "TIC-STH-V1.2.1\\n",
        "imprint_alg": "sha256",
        "imprint_sha256": meta["imprint_sha256"],
        "tsr_sha256": sha256_hex(tsr_bytes),
        "tsr_b64": base64.b64encode(tsr_bytes).decode("ascii"),
        "tsr_serial_hex": meta.get("serial_hex", ""),
        "tsa_gen_time_utc": meta.get("gen_time_utc", ""),
    }
    if tsr_file:
        out["tsr_file"] = tsr_file
    if ca_cert_ref:
        out["ca_cert_ref"] = ca_cert_ref
    if meta.get("ca_cert_sha256"):
        out["ca_cert_sha256"] = meta["ca_cert_sha256"]
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="TIC-RFC-0001 v1.2.1 RFC 3161 TSA anchor tool"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_anc = sub.add_parser(
        "anchor", help="Request a live RFC 3161 .tsr for an anchor receipt or bundle"
    )
    p_anc.add_argument("input_json", type=Path)
    p_anc.add_argument("--tsa-url", default=DEFAULT_TSA_URL)
    p_anc.add_argument("--tsa-provider", default=DEFAULT_TSA_PROVIDER)
    p_anc.add_argument("--ca-cert", required=True, type=Path)
    p_anc.add_argument("--out-tsr", required=True, type=Path)
    p_anc.add_argument("--out-json", required=True, type=Path)

    p_ver = sub.add_parser(
        "verify",
        help="Verify an RFC 3161 .tsr offline against an STH JSON and pinned CA",
    )
    p_ver.add_argument("input_json", type=Path)
    p_ver.add_argument("--tsr", required=True, type=Path)
    p_ver.add_argument("--ca-cert", required=True, type=Path)

    args = parser.parse_args()
    doc = json.loads(args.input_json.read_text(encoding="utf-8"))
    if doc.get("schema") == "tic.verification_bundle.v1.2.1":
        sth_payload = doc["anchor_receipt"]["sth_payload"]
    elif doc.get("schema") == "tic.anchor_receipt.v1.2.1":
        sth_payload = doc["sth_payload"]
    elif "anchor_receipt" in doc:
        sth_payload = doc["anchor_receipt"]["sth_payload"]
    else:
        sth_payload = doc

    if args.cmd == "anchor":
        tsr_bytes, meta = request_rfc3161_tsr(
            sth_payload, tsa_url=args.tsa_url, ca_cert_path=args.ca_cert
        )
        args.out_tsr.parent.mkdir(parents=True, exist_ok=True)
        args.out_tsr.write_bytes(tsr_bytes)
        witness = build_rfc3161_witness(
            sth_payload,
            tsr_bytes,
            meta,
            tsa_provider=args.tsa_provider,
            tsa_endpoint=args.tsa_url,
            tsr_file=args.out_tsr.name,
            ca_cert_ref=args.ca_cert.name,
        )
        if doc.get("schema") == "tic.verification_bundle.v1.2.1":
            doc["anchor_receipt"]["anchor_status"] = "externally_anchored"
            doc["anchor_receipt"]["witnesses"] = [witness]
        elif doc.get("schema") == "tic.anchor_receipt.v1.2.1":
            doc["anchor_status"] = "externally_anchored"
            doc["witnesses"] = [witness]
        else:
            doc = {"sth_payload": sth_payload, "witness": witness}
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_bytes(
            (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        )
        print(json.dumps(meta, indent=2))
    else:
        meta = verify_rfc3161_tsr(sth_payload, args.tsr.read_bytes(), args.ca_cert)
        print("OK:", json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
