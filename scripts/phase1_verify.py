"""Offline only. The root key must be pinned separately from the bundle."""

import argparse, base64, json, hashlib
from pathlib import Path
import verify_tic_commit_vectors as v


def require(x):
    if not x:
        raise ValueError("invalid bundle or unsupported witness")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def verify(b, pin, content=None):
    require(b["schema"] == "tic.verification_bundle.v1.2.1")
    r = b["commit_receipt"]
    a = b["anchor_receipt"]
    leaf = r["leaf_obj"]
    p = b["commit_payload"]
    require(
        r["status"] == a["anchor_status"] == "tic_received" and a["witnesses"] == []
    )
    require(
        r["schema"] == "tic.commit_receipt.v1.2.1"
        and a["schema"] == "tic.anchor_receipt.v1.2.1"
    )
    require(
        leaf["schema"] == "tic.ctlog_leaf.v1.2.1"
        and p["schema"] == "tic.commit_payload.v1.2.1"
    )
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
        }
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
            and b["trusted_server_pubkeys"][key] == pin[key]
        )
        require(
            v.ed25519_verify(
                base64.b64decode(pin[key], validate=True),
                ("TIC-STH-V1.2.1\n" + v.jcs_dumps(o)).encode(),
                base64.b64decode(h["sth_sig_b64"], validate=True),
            )
        )
        return o["tree_size"], bytes.fromhex(o["root_hash"])

    n, root = head(r)
    require(
        r["sth_payload"] == a["sth_payload"] and r["sth_sig_b64"] == a["sth_sig_b64"]
    )
    require(
        v.verify_inclusion_proof(
            lh,
            leaf["log_index"],
            n,
            [bytes.fromhex(x) for x in r["inclusion_proof"]],
            root,
        )
    )
    if n > 1:
        m, prior = head(a["previous"])
        require(
            0 < m <= n
            and v.verify_consistency_proof(
                m, n, prior, root, [bytes.fromhex(x) for x in a["consistency_proof"]]
            )
        )
    return "tic_received: local receipt verified; external status not asserted"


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
    args = parser.parse_args()
    bundle = json.loads(args.bundle.read_bytes())
    print(
        verify(
            bundle,
            json.loads(args.pin.read_bytes()),
            args.content.read_bytes() if args.content else None,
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
