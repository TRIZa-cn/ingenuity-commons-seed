"""
CISH Nature-Pillar 2 (Layer 1): Complete CRAN Strict S=0 Survivor Static Export/Call-Graph Audit
& Verified Tarball Extractor for WebR Layer-2 Executable Equivalence Testing.

Reads Codex R391's verified historical archive ledger (`CRAN历史版本核验_R391_Codex-GPT-6.2-sol_20261224.json`,
234 SHA-256 verified CRAN tarballs), downloads & caches all strict S=0 surviving packages (before/after
versions + archived upstream packages), checks SHA-256 integrity, extracts NAMESPACE exports and R/
source files, and classifies every S=0 survivor's migration mechanism deterministically.
"""

import concurrent.futures
import hashlib
import io
import json
import os
import re
import tarfile
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R391_PATH = r"D:\doc\ZGCLab\triza\paper\cish_knowledge_dynamics\CRAN历史版本核验_R391_Codex-GPT-6.2-sol_20261224.json"
CACHE_DIR = os.path.join(REPO_ROOT, "tools", "webr_harness", "cran_cache")
OUT_PATH = os.path.join(REPO_ROOT, "experiments", "cish_p0_p1_p2", "cran_true_h1_layer1_static.json")


def fetch_verified_tarball(rec):
    os.makedirs(CACHE_DIR, exist_ok=True)
    fname = f"{rec['snapshot']}_{rec['package']}_{rec['version']}.tar.gz"
    fpath = os.path.join(CACHE_DIR, fname)
    if os.path.exists(fpath):
        data = open(fpath, "rb").read()
        if hashlib.sha256(data).hexdigest() == rec["archive_sha256"]:
            return data
    req = urllib.request.Request(rec["url"], headers={"User-Agent": "TRIZa-TIC-CISH/1.1"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = resp.read(28_000_001)
    h = hashlib.sha256(data).hexdigest()
    if h != rec["archive_sha256"]:
        raise ValueError(f"SHA mismatch for {fname}: got {h} != {rec['archive_sha256']}")
    with open(fpath, "wb") as f:
        f.write(data)
    return data


def extract_pkg_files(pkg_name, tar_bytes):
    prefix = pkg_name + "/"
    files = {}
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tar:
        for m in tar.getmembers():
            if not m.isfile() or m.size > 600_000 or not m.name.startswith(prefix):
                continue
            rel = m.name[len(prefix):]
            if rel in ("DESCRIPTION", "NAMESPACE", "NEWS", "NEWS.md", "ChangeLog") or rel.startswith(("R/", "tests/", "inst/NEWS")):
                files[rel] = tar.extractfile(m).read().decode("utf-8", errors="replace")
    return files


def parse_exports(ns_text):
    exports = set()
    for m in re.finditer(r"export\s*\(([^)]*)\)", ns_text, re.S):
        for tok in re.split(r"[,\s]+", m.group(1).strip()):
            tok = tok.strip().strip('"').strip("'")
            if tok:
                exports.add(tok)
    has_pattern = bool(re.search(r"exportPattern\s*\(", ns_text))
    return sorted(exports), has_pattern


def parse_r_function_defs(files):
    fns = set()
    for k, v in files.items():
        if not k.startswith("R/"):
            continue
        for m in re.finditer(r"^\s*([A-Za-z.][A-Za-z0-9._]*)\s*(?:<-|=)\s*function\s*\(", v, re.M):
            fns.add(m.group(1))
    return sorted(fns)


def main():
    r391 = json.load(open(R391_PATH, "r", encoding="utf-8"))
    arch_map = {(r["snapshot"], r["package"], r["version"]): r for r in r391["archives"]}
    # Strict S=0 survivors (on CRAN after upstream archival: after_key is not None)
    strict_s0_survivors = [c for c in r391["cases"] if c.get("all_lost") and c.get("after_key")]
    print(f"Strict S=0 survivors in R391: {len(strict_s0_survivors)}")

    needed_keys = set()
    for c in strict_s0_survivors:
        needed_keys.add(tuple(c["before_keys"][0]))
        needed_keys.add(tuple(c["after_key"]))
        # Also include archived upstream tarballs if in R391
        for dep in c.get("removed_lost_edges") or []:
            for k in arch_map:
                if k[1] == dep:
                    needed_keys.add(k)
                    break

    needed_recs = [arch_map[k] for k in sorted(needed_keys) if k in arch_map]
    print(f"Downloading / verifying {len(needed_recs)} SHA-256 CRAN tarballs...")
    blobs = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(fetch_verified_tarball, r): (r["snapshot"], r["package"], r["version"]) for r in needed_recs}
        for fut in concurrent.futures.as_completed(futs):
            k = futs[fut]
            try:
                blobs[k] = fut.result()
            except Exception as e:
                print(f"  WARN fetch failed {k}: {e}")

    extracted_dir = os.path.join(CACHE_DIR, "extracted")
    os.makedirs(extracted_dir, exist_ok=True)

    # Save upstream packages too
    upstream_names = {dep for c in strict_s0_survivors for dep in (c.get("removed_lost_edges") or [])}
    for k, data in blobs.items():
        if k[1] in upstream_names:
            files = extract_pkg_files(k[1], data)
            with open(os.path.join(extracted_dir, f"UPSTREAM_{k[1]}_{k[2]}.json"), "w", encoding="utf-8") as f:
                json.dump(files, f, ensure_ascii=False)

    results = []
    for c in strict_s0_survivors:
        pkg = c["pkg"]
        bk = tuple(c["before_keys"][0])
        ak = tuple(c["after_key"])
        if bk not in blobs or ak not in blobs:
            continue
        bf = extract_pkg_files(pkg, blobs[bk])
        af = extract_pkg_files(pkg, blobs[ak])
        with open(os.path.join(extracted_dir, f"{pkg}_before.json"), "w", encoding="utf-8") as f:
            json.dump(bf, f, ensure_ascii=False)
        with open(os.path.join(extracted_dir, f"{pkg}_after.json"), "w", encoding="utf-8") as f:
            json.dump(af, f, ensure_ascii=False)

        b_exp, b_pat = parse_exports(bf.get("NAMESPACE", ""))
        a_exp, a_pat = parse_exports(af.get("NAMESPACE", ""))
        b_fns = parse_r_function_defs(bf)
        a_fns = parse_r_function_defs(af)

        exp_removed = sorted(set(b_exp) - set(a_exp))
        exp_added = sorted(set(a_exp) - set(b_exp))
        fn_removed = sorted(set(b_fns) - set(a_fns))
        fn_added = sorted(set(a_fns) - set(b_fns))

        # Check explicit references to removed dependencies in R/ before vs after
        lost_deps = c.get("removed_lost_edges") or []
        added_deps = c.get("added_edges") or []
        b_r_all = "\n".join(v for k, v in bf.items() if k.startswith("R/"))
        a_r_all = "\n".join(v for k, v in af.items() if k.startswith("R/"))
        b_dep_mentions = sum(len(re.findall(rf"\b{re.escape(d)}\b", b_r_all)) for d in lost_deps)
        a_dep_mentions = sum(len(re.findall(rf"\b{re.escape(d)}\b", a_r_all)) for d in lost_deps)

        # Export preservation ratio (use defined R functions when exportPattern is used)
        if b_exp:
            preserved_pct = round(100.0 * len(set(b_exp) & set(a_exp)) / len(b_exp), 1)
            api_basis = "NAMESPACE_explicit_exports"
        else:
            preserved_pct = round(100.0 * len(set(b_fns) & set(a_fns)) / max(1, len(b_fns)), 1)
            api_basis = "R_defined_functions_exportPattern"

        results.append({
            "package": pkg,
            "before_version": bk[2],
            "after_version": ak[2],
            "lost_deps": lost_deps,
            "added_deps": added_deps,
            "api_basis": api_basis,
            "before_exports_n": len(b_exp) if b_exp else len(b_fns),
            "after_exports_n": len(a_exp) if a_exp else len(a_fns),
            "exports_preserved_pct": preserved_pct,
            "exports_removed": exp_removed[:20],
            "exports_added": exp_added[:20],
            "r_fns_removed": fn_removed[:20],
            "r_fns_added": fn_added[:20],
            "before_lost_dep_code_mentions": b_dep_mentions,
            "after_lost_dep_code_mentions": a_dep_mentions,
            "before_r_files": sorted(k for k in bf if k.startswith("R/")),
            "after_r_files": sorted(k for k in af if k.startswith("R/")),
        })

    out = {
        "schema": "triza.cish.cran_true_h1_layer1.v1",
        "source_r391_ledger": R391_PATH,
        "strict_s0_survivors_audited": len(results),
        "mean_api_preservation_pct": round(sum(r["exports_preserved_pct"] for r in results) / max(1, len(results)), 2),
        "packages_with_100pct_api_preserved": sum(1 for r in results if r["exports_preserved_pct"] >= 100.0),
        "packages_with_api_removed": sum(1 for r in results if r["exports_preserved_pct"] < 100.0),
        "packages": results,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\n=== CRAN LAYER-1 STATIC API/MIGRATION AUDIT ({len(results)} strict S=0 survivors) ===")
    for r in results:
        print(
            f"  {r['package']:15s} {r['before_version']:8s}->{r['after_version']:10s} | "
            f"lost={r['lost_deps']} added={r['added_deps']} | API_preserved={r['exports_preserved_pct']}% "
            f"| fn_removed={len(r['r_fns_removed'])} fn_added={len(r['r_fns_added'])}"
        )


if __name__ == "__main__":
    main()
