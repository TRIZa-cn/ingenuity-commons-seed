#!/usr/bin/env python3
"""
Score completed dual-blind human annotations (Annotator A + Annotator B) against
sealed_parser_key_DO_NOT_OPEN.json and compute:
  1. Inter-annotator agreement: raw %, Cohen's kappa (95% CI), Gwet's AC1.
  2. Parser vs Human Consensus: Accuracy, Precision, Recall, F1 (overall, arXiv, PMC).
  3. Human-consensus cross-ecosystem gap (PMC vs arXiv) + Rogan-Gladen bias-corrected
     calibration of the full 3,233-edge corpus.
Supports --self-test to verify all mathematical formulas deterministically.
"""
import argparse
import json
import math
from pathlib import Path

DEFAULT_KEY = Path(r"C:\code\triza-cn\ingenuity-commons-seed\experiments\p1_gold_validation\sealed_parser_key_DO_NOT_OPEN.json")


def cohen_kappa(la, lb, classes=("BACKGROUND_ONLY", "CORE_METHOD")):
    pairs = [(a, b) for a, b in zip(la, lb) if a in classes and b in classes]
    n = len(pairs)
    if n == 0:
        return {"n": 0, "raw_agree": 0.0, "kappa": 0.0, "se": 0.0, "ci95": [0.0, 0.0], "gwet_ac1": 0.0}
    po = sum(1 for a, b in pairs if a == b) / n
    pe = sum(
        (sum(1 for a, _ in pairs if a == c) / n) * (sum(1 for _, b in pairs if b == c) / n)
        for c in classes
    )
    kappa = (po - pe) / (1.0 - pe) if pe < 1.0 else 1.0
    # Fleiss asymptotic SE for binary kappa
    se = math.sqrt(max(1e-12, po * (1.0 - po) / (n * max(1e-9, (1.0 - pe) ** 2))))
    # Gwet's AC1
    pi_c = [0.5 * (sum(1 for a, _ in pairs if a == c) + sum(1 for _, b in pairs if b == c)) / n for c in classes]
    pe_ac1 = sum(p * (1.0 - p) for p in pi_c) / max(1, len(classes) - 1)
    ac1 = (po - pe_ac1) / (1.0 - pe_ac1) if pe_ac1 < 1.0 else 1.0
    return {
        "n": n,
        "raw_agree_pct": round(100 * po, 2),
        "kappa": round(kappa, 4),
        "ci95": [round(max(-1.0, kappa - 1.96 * se), 4), round(min(1.0, kappa + 1.96 * se), 4)],
        "gwet_ac1": round(ac1, 4),
    }


def eval_parser(y_true, y_pred, pos="BACKGROUND_ONLY"):
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == pos and p == pos)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t != pos and p == pos)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == pos and p != pos)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t != pos and p != pos)
    n = tp + fp + fn + tn
    acc = (tp + tn) / n if n else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy_pct": round(100 * acc, 2),
        "precision": round(prec, 4),
        "recall_sensitivity": round(rec, 4),
        "specificity": round(spec, 4),
        "f1": round(f1, 4),
    }


def rogan_gladen(apparent_prev, sens, spec):
    denom = sens + spec - 1.0
    if denom <= 0.05:
        return None
    est = (apparent_prev + spec - 1.0) / denom
    return round(100.0 * max(0.0, min(1.0, est)), 2)


def run_scoring(key_path: Path, ann_a_path: Path, ann_b_path: Path, adj_path: Path = None):
    key = {x["gold_id"]: x for x in json.loads(key_path.read_text(encoding="utf-8"))["items"]}
    a_map = {x["gold_id"]: x["label"] for x in json.loads(ann_a_path.read_text(encoding="utf-8"))["annotations"]}
    b_map = {x["gold_id"]: x["label"] for x in json.loads(ann_b_path.read_text(encoding="utf-8"))["annotations"]}
    adj_map = {}
    if adj_path and adj_path.exists():
        adj_map = {x["gold_id"]: x["label"] for x in json.loads(adj_path.read_text(encoding="utf-8"))["annotations"]}

    gids = sorted(key.keys())
    valid_lbls = ("BACKGROUND_ONLY", "CORE_METHOD")
    a_done = sum(1 for g in gids if a_map.get(g) in valid_lbls)
    b_done = sum(1 for g in gids if b_map.get(g) in valid_lbls)
    overlap_gids = [g for g in gids if a_map.get(g) in valid_lbls and b_map.get(g) in valid_lbls]
    la = [a_map.get(g, "") for g in overlap_gids]
    lb = [b_map.get(g, "") for g in overlap_gids]
    iaa = cohen_kappa(la, lb)

    # Consensus labels (exact agreement on overlapping items, or adjudicated)
    consensus = {}
    disagreements = []
    for g in overlap_gids:
        va, vb = a_map.get(g, ""), b_map.get(g, "")
        if va and va == vb and va in valid_lbls:
            consensus[g] = va
        elif g in adj_map and adj_map[g] in valid_lbls:
            consensus[g] = adj_map[g]
        else:
            disagreements.append({"gold_id": g, "block": key[g].get("block"), "A": va, "B": vb})

    def eval_subset(eco=None):
        sub_g = [g for g in consensus if eco is None or key[g]["ecosystem"] == eco]
        yt = [consensus[g] for g in sub_g]
        yp = [key[g]["parser_label"] for g in sub_g]
        m = eval_parser(yt, yp)
        m["human_bg_rate_pct"] = round(100 * sum(1 for x in yt if x == "BACKGROUND_ONLY") / max(1, len(yt)), 2)
        m["parser_bg_rate_pct"] = round(100 * sum(1 for x in yp if x == "BACKGROUND_ONLY") / max(1, len(yp)), 2)
        return m

    ov = eval_subset(None)
    arx = eval_subset("ar5iv")
    pmc = eval_subset("pmc_biomed")

    block_completion = {}
    for blk in (1, 2, 3):
        bg = [g for g in gids if key[g].get("block") == blk]
        block_completion[f"block_{blk}"] = {
            "total": len(bg),
            "annotator_A_done": sum(1 for g in bg if a_map.get(g) in valid_lbls),
            "annotator_B_done": sum(1 for g in bg if b_map.get(g) in valid_lbls),
            "both_done": sum(1 for g in bg if a_map.get(g) in valid_lbls and b_map.get(g) in valid_lbls),
        }

    report = {
        "schema": "triza.cish.p1_gold_score_report.v1",
        "completion_summary": {
            "total_items": len(gids),
            "annotator_A_labeled": a_done,
            "annotator_B_labeled": b_done,
            "both_labeled_overlap": len(overlap_gids),
            "by_balanced_block": block_completion,
        },
        "inter_annotator_agreement": iaa,
        "consensus_count": len(consensus),
        "unresolved_disagreements_count": len(disagreements),
        "parser_vs_human_overall": ov,
        "parser_vs_human_ar5iv": arx,
        "parser_vs_human_pmc": pmc,
        "human_consensus_pmc_minus_ar5iv_pp": round(pmc["human_bg_rate_pct"] - arx["human_bg_rate_pct"], 2),
        "rogan_gladen_calibrated_full_corpus_pct": {
            "pmc_apparent_74.63_calibrated": rogan_gladen(0.7463, pmc["recall_sensitivity"], pmc["specificity"]),
            "ar5iv_apparent_61.83_calibrated": rogan_gladen(0.6183, arx["recall_sensitivity"], arx["specificity"]),
        },
    }
    return report


def self_test():
    la = ["BACKGROUND_ONLY"] * 65 + ["CORE_METHOD"] * 30 + ["BACKGROUND_ONLY"] * 3 + ["CORE_METHOD"] * 2
    lb = ["BACKGROUND_ONLY"] * 65 + ["CORE_METHOD"] * 30 + ["CORE_METHOD"] * 3 + ["BACKGROUND_ONLY"] * 2
    iaa = cohen_kappa(la, lb)
    assert iaa["raw_agree_pct"] == 95.0 and iaa["kappa"] > 0.85, iaa
    ev = eval_parser(la, lb)
    assert ev["accuracy_pct"] == 95.0 and ev["f1"] > 0.95, ev
    rg = rogan_gladen(0.7463, 0.92, 0.88)
    assert rg is not None and 70.0 < rg < 85.0, rg
    print("SELF_TEST PASS:", iaa, ev, "RG=", rg)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--key", type=Path, default=DEFAULT_KEY)
    ap.add_argument("--ann-a", type=Path)
    ap.add_argument("--ann-b", type=Path)
    ap.add_argument("--adj", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        rep = run_scoring(args.key, args.ann_a, args.ann_b, args.adj)
        txt = json.dumps(rep, ensure_ascii=False, indent=2)
        if args.out:
            args.out.write_text(txt, encoding="utf-8")
        print(txt)
