"""Offline joint verification. Run with the external smoke directory and an independent CA+CRL PEM."""

import json, sys
from pathlib import Path
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from phase1_verify import verify


def exercise(folder, trust):
    b = json.loads((folder / "bundle_test_vector_smoke_anchored.json").read_bytes())
    pins = json.loads((folder / "pins_test_vector_smoke.json").read_bytes())
    assert verify(b, pins, tsa_ca_path=trust).startswith("externally_anchored:")
    for case in ["no_ca", "empty", "same_org", "wrong_imprint", "bad_token"]:
        bad = deepcopy(b)
        a = bad["anchor_receipt"]
        w = a["witnesses"][0]
        if case == "empty":
            a["witnesses"] = []
        if case == "same_org":
            w["witness_class"] = "same_operator_witness"
        if case == "wrong_imprint":
            w["imprint_sha256"] = "0" * 64
        if case == "bad_token":
            w["tsr_b64"] = "AA=="
        try:
            verify(bad, pins, tsa_ca_path=None if case == "no_ca" else trust)
        except ValueError:
            continue
        raise AssertionError(case)
    print("PASS external public sample + 5 negative cases")


if __name__ == "__main__":
    exercise(Path(sys.argv[1]), Path(sys.argv[2]))
