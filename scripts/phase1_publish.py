"""One scheduled iteration. Export only verified signed heads to an outbox.
No credentials, content, raw leaves or Git push. Upstream publisher must attest
the mirror and supply the last published head before the next iteration.
"""

from pathlib import Path
import json, os, base64, tempfile
from phase1_log import check_sig, need, v
from phase1_tsa import (
    request_rfc3161_tsr,
    build_rfc3161_witness,
    DEFAULT_TSA_PROVIDER,
    DEFAULT_TSA_URL,
)


def export_head(log, previous, public_pin, outbox, ca, *, request=request_rfc3161_tsr):
    d = Path(outbox)

    def signed_head(a):
        p = a["sth_payload"]
        need(p["schema"] == "tic.ctlog_sth.v1.2.1" and p["key_id"] in public_pin)
        check_sig(public_pin[p["key_id"]], "STH", p, a["sth_sig_b64"])
        return p["tree_size"], bytes.fromhex(p["root_hash"])

    first, prior = signed_head(previous) if previous else (None, None)
    a = log.heads(first)
    n, root = signed_head(a)
    if first:
        need(previous["sth_payload"] == a["previous"]["sth_payload"])
        need(
            v.verify_consistency_proof(
                first,
                n,
                prior,
                root,
                [bytes.fromhex(x) for x in a["consistency_proof"]],
            )
        )
        if first == n:
            return None
    dest = d / ("sth-%012d.json" % n)
    if dest.exists():
        cached = json.loads(dest.read_bytes())
        need(
            cached["sth_payload"] == a["sth_payload"]
            and cached["sth_sig_b64"] == a["sth_sig_b64"]
        )
        from phase1_tsa import verify_rfc3161_tsr

        verify_rfc3161_tsr(
            a["sth_payload"],
            base64.b64decode(cached["witnesses"][0]["tsr_b64"], validate=True),
            ca,
        )
        return dest
    data, meta = request(a["sth_payload"], ca_cert_path=ca)
    witness = build_rfc3161_witness(
        a["sth_payload"],
        data,
        meta,
        tsa_provider=DEFAULT_TSA_PROVIDER,
        tsa_endpoint=DEFAULT_TSA_URL,
    )
    a.update(witnesses=[witness], anchor_status="externally_anchored")
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        path = Path(tmp) / "verified"
        path.write_text(v.jcs_dumps(a), encoding="utf8")
        os.link(path, dest)
    return dest
