"""Offline only. The root key and any TSA Root CA must be pinned separately from the bundle."""

import argparse, base64, json, hashlib, tempfile
from pathlib import Path
import verify_tic_commit_vectors as v
import phase1_tsa as tsa


def require(x, msg="invalid bundle or unsupported witness"):
    if not x:
        raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def _extract_pins(pin):
    if isinstance(pin, dict) and "trusted_server_pubkeys" in pin:
        return pin["trusted_server_pubkeys"], pin.get("trusted_tsa_ca_pem")
    return pin, None


def verify(b, pin, content=None, *, tsa_ca_path=None, openssl_bin=None):
    require(b["schema"] == "tic.verification_bundle.v1.2.1")
    server_pins, pinned_tsa_ca_pem = _extract_pins(pin)
    r = b["commit_receipt"]
    a = b["anchor_receipt"]
    leaf = r["leaf_obj"]
    p = b["commit_payload"]
    require(
        r["schema"] == "tic.commit_receipt.v1.2.1"
        and a["schema"] == "tic.anchor_receipt.v1.2.1"
    )
    require(
        leaf["schema"] == "tic.ctlog_leaf.v1.2.1"
        and p["schema"] == "tic.commit_payload.v1.2.1"
    )
    anchor_status = a.get("anchor_status")
    require(anchor_status in ("tic_received", "externally_anchored"))
    if anchor_status == "tic_received":
        require(r["status"] == "tic_received")
    else:
        require(r["status"] in ("tic_received", "externally_anchored"))

    if content is None and "content_bytes_b64" in b:
        content = base64.b64decode(b["content_bytes_b64"], validate=True)
    require(
        content is not None
        and sha(content) == p["content_sha256"] == b["content_sha256"]
    )
    for (
        k
    ) in "seat_id byline_version intent_class artifact_scope study_bucket_hash prev_chain_hash".split():
        require(leaf[k] == p[k])
    require(len(bytes.fromhex(b["salt_hex"])) == 32)
    ph = sha(v.jcs_dumps(p).encode())
    require(
        sha(("TIC-COMMIT-V1.2.1\n" + ph + "\n" + b["salt_hex"]).encode())
        == leaf["salted_commitment_sha256"]
    )
    link = dict(
        schema="tic.chain_link.v1.2.1",
        **{
            k: leaf[k]
            for k in [
                "seat_id",
                "byline_version",
                "prev_chain_hash",
                "salted_commitment_sha256",
            ]
        },
    )
    require(sha(v.jcs_dumps(link).encode()) == leaf["chain_hash"])
    lh = v.rfc6962_leaf_hash(v.jcs_dumps(leaf).encode())
    require(lh.hex() == r["leaf_hash_hex"])
    require(
        r["commit_id"]
        == "TIC-CMT-"
        + leaf["server_received_utc"][:10].replace("-", "")
        + "-%06d" % leaf["log_index"]
    )

    def head(h):
        o = h["sth_payload"]
        key = o["key_id"]
        require(
            o["schema"] == "tic.ctlog_sth.v1.2.1"
            and key in server_pins
            and b["trusted_server_pubkeys"][key] == server_pins[key]
        )
        require(
            v.ed25519_verify(
                base64.b64decode(server_pins[key], validate=True),
                ("TIC-STH-V1.2.1\n" + v.jcs_dumps(o)).encode(),
                base64.b64decode(h["sth_sig_b64"], validate=True),
            )
        )
        return o["tree_size"], bytes.fromhex(o["root_hash"])

    r_n, r_root = head(r)
    a_n, a_root = head(a)
    require(
        v.verify_inclusion_proof(
            lh,
            leaf["log_index"],
            r_n,
            [bytes.fromhex(x) for x in r["inclusion_proof"]],
            r_root,
        )
    )
    if a_n == r_n:
        require(
            r["sth_payload"] == a["sth_payload"]
            and r["sth_sig_b64"] == a["sth_sig_b64"]
        )
    else:
        require(a_n > r_n)
        c2a = a.get("commit_to_anchor_consistency_proof")
        if c2a is not None:
            require(
                v.verify_consistency_proof(
                    r_n, a_n, r_root, a_root, [bytes.fromhex(x) for x in c2a]
                )
            )
        else:
            require(a.get("previous", {}).get("sth_payload") == r["sth_payload"])

    if "previous" in a:
        m, prior = head(a["previous"])
        require(
            0 < m <= a_n
            and v.verify_consistency_proof(
                m,
                a_n,
                prior,
                a_root,
                [bytes.fromhex(x) for x in a["consistency_proof"]],
            )
        )
    elif a_n > 1:
        require(False, "consistency proof required when tree_size > 1")

    witnesses = a.get("witnesses")
    require(isinstance(witnesses, list))

    if anchor_status == "tic_received":
        require(witnesses == [], "tic_received expects empty witness list")
        return "tic_received: local receipt verified; independent witness absent"

    # anchor_status == "externally_anchored": MUST verify >=1 operator_independent_witness offline
    independent_gen_times = []
    temp_ca_dir = None
    resolved_ca = Path(tsa_ca_path) if tsa_ca_path else None
    try:
        if resolved_ca is None and pinned_tsa_ca_pem:
            temp_ca_dir = tempfile.TemporaryDirectory()
            resolved_ca = Path(temp_ca_dir.name) / "pinned_tsa_ca.pem"
            resolved_ca.write_text(pinned_tsa_ca_pem, encoding="utf-8")

        for w in witnesses:
            require(isinstance(w, dict))
            wclass = w.get("witness_class")
            if wclass in ("same_operator_witness", "public_git_mirror"):
                # Supplemental or same-org witnesses NEVER satisfy operator independence alone
                continue
            require(
                wclass == "operator_independent_witness",
                f"unsupported witness_class: {wclass!r}",
            )
            require(
                w.get("type") == "rfc3161_tsa",
                f"unsupported witness type: {w.get('type')!r}",
            )
            require(
                resolved_ca is not None and resolved_ca.is_file(),
                "pinned --tsa-ca (or trusted_tsa_ca_pem in pin) required to verify RFC 3161 witness",
            )
            tsr_b64 = w.get("tsr_b64")
            require(isinstance(tsr_b64, str) and 0 < len(tsr_b64) <= 90000)
            tsr_bytes = base64.b64decode(tsr_b64, validate=True)
            require("tsr_sha256" in w and "imprint_sha256" in w)
            if "tsr_sha256" in w:
                require(sha(tsr_bytes) == w["tsr_sha256"], "tsr_sha256 mismatch")
            expected_imprint = tsa.sth_imprint_hex(a["sth_payload"])
            if "imprint_sha256" in w:
                require(
                    w["imprint_sha256"] == expected_imprint, "imprint_sha256 mismatch"
                )
            meta = tsa.verify_rfc3161_tsr(
                a["sth_payload"], tsr_bytes, resolved_ca, openssl_bin=openssl_bin
            )
            independent_gen_times.append(meta.get("gen_time_utc", "unknown"))
    finally:
        if temp_ca_dir is not None:
            temp_ca_dir.cleanup()

    require(
        len(independent_gen_times) >= 1,
        "externally_anchored requires at least one verified operator_independent_witness",
    )
    return (
        f"externally_anchored: local receipt and {len(independent_gen_times)} "
        f"independent RFC 3161 TSA witness(es) verified offline (tsa_gen_time={independent_gen_times[0]})"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--content", type=Path)
    parser.add_argument("--pin", required=True, type=Path)
    parser.add_argument(
        "--tsa-dir",
        type=Path,
        help="trusted local directory: cacert.pem, crl.pem, sample.tsr",
    )
    parser.add_argument("--root-sha256")
    parser.add_argument(
        "--tsa-ca",
        type=Path,
        help="independently pinned CA file including current signed CRL (PEM)",
    )
    args = parser.parse_args()
    bundle = json.loads(args.bundle.read_bytes())
    print(
        verify(
            bundle,
            json.loads(args.pin.read_bytes()),
            args.content.read_bytes() if args.content else None,
            tsa_ca_path=args.tsa_ca,
        )
    )

    if args.tsa_dir or args.root_sha256:
        if not (args.tsa_dir and args.root_sha256):
            parser.error("both timestamp options required")
        from phase1_witness import verify_timestamp

        d = args.tsa_dir
        print(
            verify_timestamp(
                bundle["anchor_receipt"],
                (d / "sample.tsr").read_bytes(),
                (d / "cacert.pem").read_bytes(),
                args.root_sha256,
                (d / "crl.pem").read_bytes(),
            )
        )
