"""Verify detached RFC3161 evidence for an already verified head. No network or status promotion."""

import hashlib, subprocess, tempfile
from pathlib import Path
from verify_tic_commit_vectors import jcs_dumps


def verify_timestamp(anchor, tsr, root, root_sha256, crl):
    # Only use operator-provided trust inputs, never certificates supplied by a submitter.
    if (
        hashlib.sha256(root).hexdigest() != root_sha256
        or not crl.strip().startswith(b"-----BEGIN X509 CRL-----")
        or crl.strip().count(b"-----BEGIN") != 1
        or len(tsr) > 65536
    ):
        raise ValueError("untrusted timestamp inputs")
    raw = jcs_dumps({k: anchor[k] for k in ("sth_payload", "sth_sig_b64")}).encode()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / "trust.pem").write_bytes(root + b"\n" + crl)
        (p / "response").write_bytes(tsr)
        subprocess.run(
            [
                "openssl",
                "ts",
                "-verify",
                "-digest",
                hashlib.sha256(raw).hexdigest(),
                "-in",
                "response",
                "-CAfile",
                "trust.pem",
                "-crl_check",
            ],
            cwd=p,
            timeout=10,
            check=True,
            capture_output=True,
        )
    return "RFC3161 signature, imprint and CRL verified; no repository assertion"
