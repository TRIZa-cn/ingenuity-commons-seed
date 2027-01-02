#!/usr/bin/env python3
"""
TRIZa Ingenuity Commons (TIC) — Zero-Conflict Distributed Swarm Worker (v1.0)
=============================================================================
Cross-platform (Windows / macOS / Linux), pure Python 3 standard library (zero pip installs).

Design:
  - NEVER edits shared files (`atlas/human_thought_atlas.json`, `atlas/shards/*`, `docs/index.html`).
  - Fetches high-signal landmark ancestors via polite OpenAlex single-work.
  - Enforces strict quality admission (src_year <= dst_year, min citations, canonical dedup).
  - Writes ONLY an append-only batch into `atlas/inbox/<worker_id>/<timestamp>_<domain>.jsonl`
    plus a SHA-256 `.manifest.json` for Byline contributor attribution.
  - Designed to be harvested & reviewed by `dev71` Linux ECS (`scripts/ecs_merge_coordinator.py`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_JSON = REPO_ROOT / "atlas" / "human_thought_atlas.json"
INBOX_ROOT = REPO_ROOT / "atlas" / "inbox"

# Balanced 10,000-node quotas across 10 scientific, engineering & humanities/policy pillars
DOMAIN_QUOTAS = {
    "Computing & AI": 1080,
    "Cybersecurity": 980,
    "World Models": 930,
    "Biology & Med": 1080,
    "Physics": 1080,
    "Math & GameTheory": 980,
    "Systems & Standards": 980,
    "Hardware": 980,
    "Chemistry & Materials": 930,
    "Humanities, Education & Policy": 980,
}

# Curated high-impact seeds (incl. 9th pillar Chemistry & Materials + fresh Nobel/Turing/Fields works)
EXTRA_SEEDS = {
    "Chemistry & Materials": [
        "10.1038/318162a0",      # Kroto/Smalley/Curl C60 Buckminsterfullerene (1996 Nobel)
        "10.1038/354056a0",      # Iijima Carbon Nanotubes (1991)
        "10.1038/46248",         # Yaghi MOF-5 Metal-Organic Frameworks (1999)
        "10.1126/science.1067208", # Sharpless Click Chemistry (2022 Nobel)
        "10.1021/ja00051a040",   # Grubbs Olefin Metathesis (2005 Nobel)
        "10.1038/35104644",      # Tarascon & Armand Li-ion Batteries (2001)
        "10.1038/353737a0",      # O'Regan & Gratzel Dye-Sensitized Solar Cells (1991)
        "10.1126/science.1228604", # Perovskite Solar Cells (2012)
        "10.1038/238037a0",      # Fujishima & Honda Photocatalytic Water Splitting (1972)
        "10.1002/anie.199001381", # Lehn Supramolecular Chemistry
        "10.1038/s41586-023-06735-9", # Merchant et al., GNoME AI for Materials Discovery (Nature 2023)
        "10.1038/nature26160",        # Cao et al., Magic-Angle Graphene Superconductivity (Nature 2018)
        "10.1038/nmat3066",           # Kamaya et al., LGPS Lithium Superionic Solid Electrolyte (Nat Mater 2011)
        "10.1002/anie.200701144",     # Murugan et al., LLZO Garnet Solid-State Electrolyte (Angew Chem 2007)
        "10.1126/science.1120411",    # Cote & Yaghi, Covalent Organic Frameworks COF (Science 2005)
        "10.1021/ja809598r",          # Kojima et al., Perovskite Solar Cell Breakthrough (JACS 2009)
    ],
    "World Models": [
        "10.48550/arXiv.2307.15818",  # Brohan et al., RT-2 Vision-Language-Action Embodied AI (2023)
        "10.1038/s41586-022-05172-4", # Fawzi et al., AlphaTensor RL Algorithm Discovery (Nature 2022)
        "10.1038/s41586-025-08744-2", # Hafner et al., DreamerV3 World Models (Nature 2025)
        "10.1038/s41586-020-03051-4", # Schrittwieser et al., MuZero Learned-Model Planning (Nature 2020)
        "10.1109/JPROC.2021.3058954", # Scholkopf et al., Causal Representation Learning (2021)
        "10.1038/nrn2787",            # Friston, Free-Energy Principle (Nat Rev Neurosci 2010)
    ],
    "Hardware": [
        "10.1109/JPROC.1998.658762", # Moore / Dennard scaling / CMOS
        "10.1109/4.792620",      # FinFET Hu et al. (1999)
        "10.1145/3079856.3080246", # Jouppi TPU (ISCA 2017)
        "10.1109/MM.2010.24",    # Fermi GPU Architecture
        "10.1109/JSSC.1974.1050511", # Dennard Scaling (1974)
        "10.1145/266021.266037", # RISC / Hennessy-Patterson
        "10.1109/MICRO.2016.7783723", # Eyeriss DNN Accelerator
        "10.1038/nature14539",   # Photonic / neuromorphic computing
        "10.1038/nphoton.2017.93",    # Shen et al., Coherent Nanophotonic Deep Learning (Nat Photonics 2017)
        "10.1038/nature06932",        # Strukov et al., Missing Memristor Found (Nature 2008)
        "10.1038/s41565-020-0655-z",  # Sebastian et al., In-Memory Computing Devices (Nat Nanotech 2020)
        "10.1038/s41586-022-05434-1", # Google Quantum AI, Surface Code Logical Qubit QEC (Nature 2023)
    ],
    "Math & GameTheory": [
        "10.2307/1969529",       # Nash Non-Cooperative Games (1951)
        "10.1073/pnas.36.1.48",  # Nash Equilibrium (1950)
        "10.2307/1907266",       # Arrow Impossibility / Social Choice
        "10.1109/TIT.2006.871582", # Donoho Compressed Sensing (2006)
        "10.1109/TIT.2005.862083", # Candes-Romberg-Tao Compressed Sensing (2006)
        "10.1007/BF01386390",    # Dijkstra Shortest Path (1959)
        "10.1145/800157.805047", # Cook NP-Completeness (1971)
        "10.1090/S0002-9904-1956-10058-X", # Shannon / Information
    ],
    "Physics": [
        "10.1103/PhysRevLett.116.061102", # LIGO Gravitational Waves (2016)
        "10.1016/j.physletb.2012.08.020", # ATLAS Higgs Boson (2012)
        "10.1103/PhysRev.140.A1133", # Kohn-Sham DFT (1965 Nobel)
        "10.1103/PhysRev.136.B864",  # Hohenberg-Kohn DFT (1964)
        "10.1103/PhysRev.108.1175",  # BCS Theory of Superconductivity (1957)
        "10.1103/PhysRevLett.45.494", # Quantum Hall Effect (von Klitzing 1980)
        "10.1126/science.269.5221.198", # Bose-Einstein Condensation (1995)
        "10.1103/PhysRevLett.132.065102", # Abu-Shawareb et al., NIF Fusion Ignition Q>1 (PRL 2024)
        "10.1073/pnas.0705414105",        # Lenton et al., Earth Climate Tipping Elements (PNAS 2008)
    ],
    "Biology & Med": [
        "10.1126/science.1225829", # Doudna & Charpentier CRISPR-Cas9 (2012 Nobel)
        "10.1038/s41586-021-03819-2", # AlphaFold2 (2021 Nobel)
        "10.1016/j.cell.2006.07.024", # Yamanaka iPSC (2006 Nobel)
        "10.1038/35057062",      # Human Genome Project (2001)
        "10.1056/NEJMoa2034577", # mRNA COVID-19 Vaccine (2020)
        "10.1126/science.1109980", # Next-Gen Sequencing / Single-cell
        "10.1038/s41586-023-06415-8", # Watson et al., RFdiffusion De Novo Protein Design (Nature 2023)
        "10.1038/s41586-019-1711-4",  # Anzalone et al., Prime Editing (Nature 2019)
        "10.1038/s41586-021-03506-2", # Willett et al., Handwriting Brain-Computer Interface (Nature 2021)
        "10.1038/s41586-023-06377-x", # Willett et al., Speech Neuroprosthesis BCI (Nature 2023)
    ],
    "Systems & Standards": [
        "10.1145/359545.359563", # Lamport Time, Clocks (1978 Turing)
        "10.1145/1327452.1327492", # MapReduce (2008)
        "10.1145/945445.945450", # Google File System (2003)
        "10.1145/1365815.1365816", # Bigtable (2008)
        "10.1145/2491245",       # Spanner (2013)
        "10.1145/1294261.1294281", # Dynamo (2007)
    ],
    "Humanities, Education & Policy": [
        "10.1126/science.162.3859.1243", # Garrett Hardin, Tragedy of the Commons (Science 1968)
        "10.1017/CBO9780511807763",      # Elinor Ostrom, Governing the Commons (1990 Nobel)
        "10.1126/science.159.3810.56",   # Robert K. Merton, Matthew Effect in Science (Science 1968)
        "10.1016/S0048-7333(99)00055-4", # Etzkowitz & Leydesdorff, Triple Helix (Res. Policy 2000)
        "10.1038/s42256-019-0088-2",     # Jobin, Ienca & Vayena, Global Landscape of AI Ethics (Nat. Mach. Intell. 2019)
        "10.1007/s11023-018-9482-5",     # Floridi et al., AI4People Ethical Framework (2018)
        "10.1038/s41586-019-1138-y",     # Rahwan et al., Machine Behaviour (Nature 2019)
        "10.1145/3442188.3445922",       # Bender, Gebru et al., Stochastic Parrots (FAccT 2021)
        "10.1016/j.respol.2012.03.001",  # Innovation Policy & Science Governance
        "10.1126/science.359.6379.eaao0185", # Fortunato et al., Science of Science (Science 2018)
        "10.1038/s41562-017-0184",       # Human Behaviour / Reproducibility / Open Science Policy
        "10.1126/science.aaf5023",       # Science Policy / Governance
    ],
}


def canonical_domain(name):
    return {"Biology & Medicine":"Biology & Med", "Engineering & Hardware":"Hardware"}.get(name,name)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


if __package__:
    from .tic_budget import Budget
else:
    from tic_budget import Budget
_budget=Budget(Path.home()/".tic-volunteer"/"openalex-cache")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_TRANSIENT_BACKOFFS = (3.0, 9.0)


def _sanitize_net_reason(exc: BaseException) -> str:
    raw = getattr(exc, "reason", None)
    text = f"{type(raw).__name__}: {raw}" if isinstance(raw, BaseException) else str(raw or exc)
    text = re.sub(r"https?://\S+", "<url>", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:96] or "network error"


def http_get_json(url: str, mailto: str | None = None, timeout: int = 20) -> dict | None:
    headers = {"User-Agent": f"TIC-Swarm-Worker/1.0 (mailto:{mailto or 'tic-commons@triza.cn'})"}
    req = urllib.request.Request(url, headers=headers)
    key=os.environ.get("OPENALEX_API_KEY","").strip()
    opener=urllib.request.urlopen
    if key:
        parts=urllib.parse.urlsplit(url)
        if (parts.scheme,parts.netloc)!=("https","api.openalex.org") or not re.fullmatch(r"[!-~]{1,512}",key):
            raise SystemExit("Invalid OpenAlex endpoint or key format.")
        req.add_unredirected_header("Authorization","Bearer "+key)
        opener=urllib.request.build_opener(NoRedirect()).open
    for attempt in range(len(_TRANSIENT_BACKOFFS) + 1):
        try:
            _budget.meter.requests += 1
            with opener(req, timeout=timeout) as resp:
                _budget.meter.charge(getattr(resp,"headers",None))
                value=json.loads(resp.read().decode("utf-8"))
                if not isinstance(value,dict) or not re.fullmatch(r"W[0-9]+",str(value.get("id","")).rsplit("/",1)[-1]):
                    raise SystemExit("OpenAlex returned an invalid work. No complete round.")
                return value
        except urllib.error.HTTPError as exc:
            _budget.meter.charge(exc.headers)
            if exc.code == 429:
                raise
            if exc.code in (401,403):
                raise SystemExit(f"OpenAlex HTTP {exc.code}. Stop this round and check access/quota.")
            if exc.code in (404,410):
                print(f"[SKIP] OpenAlex HTTP {exc.code}: record unavailable.")
                return None
            raise SystemExit(f"OpenAlex HTTP {exc.code}. No complete round.")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            reason = _sanitize_net_reason(exc)
            if attempt < len(_TRANSIENT_BACKOFFS):
                wait_s = _TRANSIENT_BACKOFFS[attempt]
                print(f"[RETRY {attempt + 1}/{len(_TRANSIENT_BACKOFFS)}] Transient {type(exc).__name__} ({reason}); waiting {wait_s:.0f}s...")
                time.sleep(wait_s)
                continue
            raise SystemExit(f"OpenAlex query failed ({type(exc).__name__}: {reason}). No complete round.")
        except (OSError,UnicodeError,json.JSONDecodeError) as exc:
            raise SystemExit(f"OpenAlex query failed ({type(exc).__name__}). No complete round.")


def fetch_oa_work(work_id_or_doi: str, mailto: str | None = None) -> dict | None:
    if work_id_or_doi.startswith("https://openalex.org/"):
        key = work_id_or_doi.rsplit("/", 1)[-1]
        url = f"https://api.openalex.org/works/{key}"
    elif work_id_or_doi.startswith("OA_W"):
        url = f"https://api.openalex.org/works/{work_id_or_doi[3:]}"
    elif work_id_or_doi.startswith("W") and work_id_or_doi[1:].isdigit():
        url = f"https://api.openalex.org/works/{work_id_or_doi}"
    else:
        doi = work_id_or_doi.replace("https://doi.org/", "").strip()
        url = f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi, safe='/')}"
    if mailto:
        url += f"?mailto={urllib.parse.quote(mailto)}"
    return _budget.fetch(url,lambda: http_get_json(url, mailto=mailto))


# A batch has one domain. Never relabel a conflicting reference just to fit it.
# These are review signals, not automatic reclassification decisions.
_REVIEW_FIELDS = {
    "Physics": {"physics and astronomy"},
    "Biology & Med": {"agricultural and biological sciences", "medicine", "biochemistry, genetics and molecular biology",
                      "immunology and microbiology", "neuroscience", "health professions",
                      "pharmacology, toxicology and pharmaceutics"},
    "Chemistry & Materials": {"chemistry", "materials science", "chemical engineering"},
}
_REVIEW_TOPICS = {
    "Physics": r"cosmolog\w*|cosmic strings?|superfluid\w*|magnetic monopoles?|false vacuum|dark matter|quantum cannot be cloned|particle physics",
    "Biology & Med": r"platelets?|thrombosis|neurotransmitt\w*|serotonin|arachidonic acid",
    "Chemistry & Materials": r"liquid crystals?|polymerization",
}
_REVIEW_FIELDS.update({
    "Math & GameTheory": {"mathematics", "statistics and probability"},
    "Humanities, Education & Policy": {"business, management and accounting", "psychology",
        "economics, econometrics and finance", "social sciences", "arts and humanities"},
    "Systems & Standards": {"decision sciences"},
})
_REVIEW_TOPICS.update({
    "Math & GameTheory": r"monte carlo method for factorization|prime numbers?|nombres premiers|n.th prime|quadratic forms?|analysis.of.variance|frequen(?:cy|cies) distributions?",
    "Humanities, Education & Policy": r"financial ratios?|business failure|clinical versus statistical prediction",
    "Systems & Standards": r"fuzzy (?:logic )?control(?:ler|lers)?|self.organizing process controller",
    "Hardware": r"memory access scheduling|dram(?:sim)?|fair queuing memory",
    "Computing & AI": r"kdd process|program analysis tools|service disciplines|association rules?|frequent episodes|packet fair queueing|knowledge discovery in databases",
})
_REVIEW_TOPICS["Physics"] += r"|superconducting|yang.mills|kaluza.klein|compactification|dual strings"
_SECURITY = r"\b(?:cyber\w*|cryptograph\w*|cryptoanalysis|cryptanalysis|malware|botnets?|botminer|botsniffer|bothunter|phishing|ransomware|intrusion detection|information security|network security|computer security|side.channel|key distribution|digital signatures?|encryption|decryption|authentication|access control|anonymization|data privacy|privacy.preserv\w*|security protocols?|secure communication\w*)\b"


def review_domain(node, target, topic=None):
    topic = topic if isinstance(topic, dict) else {}
    sub = topic.get("subfield")
    text = " ".join(str(x or "") for x in (
        node.get("title"), topic.get("display_name"),
        sub.get("display_name") if isinstance(sub, dict) else None))
    if re.search(_SECURITY, text, re.I):
        # Explicit evidence of an interdisciplinary security application overrides
        # a broad publisher field. Never transfer an existing node to another field.
        return None if target in ("Cybersecurity", "Computing & AI") else ["Cybersecurity"]
    field = str(node.get("field_hint") or "").strip().casefold()
    specific = [d for d, pattern in _REVIEW_TOPICS.items()
                if re.search(r"\b(?:"+pattern+r")\b", text, re.I)]
    if target in specific:
        return None
    # Broad fields alone should not suppress legitimate interdisciplinary seeds
    # outside the diagnosed security queue. Specific title signals work everywhere.
    hits = specific or [d for d, fields in _REVIEW_FIELDS.items()
                        if target == "Cybersecurity" and field in fields]
    return hits or None


def hold_for_review(node, target, worker, role, citing=None, topic=None):
    hints = review_domain(node, target, topic)
    if not hints:
        return False
    # Local only. One record per distinct relation, including the source of a held edge.
    record = dict(id=node["id"], target=target, role=role, citing=citing,
                  candidates=hints, field=node.get("field_hint"), title=node.get("title"))
    row = json.dumps(record, ensure_ascii=False, sort_keys=True)
    folder = REPO_ROOT / "atlas" / "domain-review" / slugify(worker)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / (hashlib.sha256(row.encode()).hexdigest()+".json")
    if not dest.exists():
        dest.write_text(row+"\n", encoding="utf-8")
        print("[DOMAIN_REVIEW]", node["id"], role, "→", " / ".join(hints))
    return True


def work_to_node(work: dict, domain: str, worker_id: str) -> dict | None:
    wid = (work.get("id") or "").rsplit("/", 1)[-1]
    title = (work.get("title") or "").strip()
    year = work.get("publication_year")
    if work.get("is_retracted") or not wid.startswith("W") or not title or not isinstance(year, int) or year < 1600 or year > 2027:
        return None
    cited = int(work.get("cited_by_count") or 0)
    authors = [
        a.get("author", {}).get("display_name", "")
        for a in (work.get("authorships") or [])[:5]
        if a.get("author", {}).get("display_name")
    ]
    doi = (work.get("doi") or "").replace("https://doi.org/", "") or None
    return {
        "id": f"OA_{wid}",
        "title": title,
        "year": year,
        "domain": domain,
        "authors": "; ".join(authors),
        "doi": doi,
        "cited_by_count": cited,
        "lod": 2 if cited >= 1000 else 3,
        "evidence_tier": "E0_swarm_worker",
        "submitted_by": worker_id,
        **({"field_hint": work["primary_topic"]["field"]["display_name"]}
           if isinstance(work.get("primary_topic"),dict) and isinstance(work["primary_topic"].get("field"),dict)
           and isinstance(work["primary_topic"]["field"].get("display_name"),str) else {}),
        "summary": f"Swarm-ingested landmark ({year}, cited={cited:,}) via {worker_id}.",
    }


def load_existing_state() -> tuple[dict[str, dict], set[str], dict[str, int]]:
    nodes_by_id: dict[str, dict] = {}
    existing_edges: set[str] = set()
    domain_counts: dict[str, int] = {d: 0 for d in DOMAIN_QUOTAS}
    if ATLAS_JSON.exists():
        data = json.loads(ATLAS_JSON.read_text(encoding="utf-8"))
        for n in data.get("nodes", []):
            nodes_by_id[n["id"]] = n
            dom = canonical_domain(n.get("domain", ""))
            if dom in domain_counts:
                domain_counts[dom] += 1
        for e in data.get("edges", []):
            existing_edges.add(f"{e['source']}->{e['target']}")
    return nodes_by_id, existing_edges, domain_counts


def pick_domain(requested: str, domain_counts: dict[str, int], worker_id: str = "") -> str:
    if requested != "auto":
        if canonical_domain(requested) not in DOMAIN_QUOTAS:
            raise ValueError("Unknown domain")
        return canonical_domain(requested)
    ranked = sorted(DOMAIN_QUOTAS, key=lambda d: domain_counts.get(d, 0) / DOMAIN_QUOTAS[d])
    weak = [d for d in ranked if domain_counts.get(d, 0) < DOMAIN_QUOTAS[d]][:3]
    if not worker_id or not weak:
        return ranked[0]
    return weak[shard(worker_id, "domain", len(weak))]


def shard(worker_id, namespace, size):
    key = f"tic26:{namespace}:{worker_id}".encode()
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big") % size


def seed_order(items, worker_id, domain):
    # Offset within each priority tier. Keep first tries evenly spaced,
    # even when the number of leaves is smaller than the cohort.
    ordered = sorted(items)
    if len(ordered) < 2:
        return ordered
    offset = shard(worker_id, domain, len(ordered))
    first = ordered.pop(offset)
    return [first] + sorted(ordered, key=lambda k: hashlib.sha256(f"{worker_id}:{k}".encode()).digest())


def run_one_batch(
    worker_id: str,
    contributor: str,
    domain: str,
    mailto: str | None,
    seeds_per_round: int,
    top_k: int,
    min_cites: int,
    expanded_set: set[str],
) -> tuple[Path | None, int, int]:
    nodes_by_id, existing_edges, domain_counts = load_existing_state()
    # Prior verified batches are local deduplication hints, never edits to the atlas.
    if __package__:
        from .tic_return import read_batch
    else:
        from tic_return import read_batch
    for manifest in sorted((INBOX_ROOT / slugify(worker_id)).glob("*.manifest.json")):
        info, prior_nodes, prior_edges = read_batch(manifest)
        if info["worker_id"] != worker_id:
            raise ValueError("Worker directory belongs to another ID")
        for n in prior_nodes:
            nodes_by_id.setdefault(n["id"], n)
        existing_edges.update(f"{e['source']}->{e['target']}" for e in prior_edges)
    target_domain = pick_domain(domain, domain_counts, worker_id)
    if domain_counts.get(target_domain, 0) >= DOMAIN_QUOTAS.get(target_domain, 1200):
        print(f"[SKIP] Domain {target_domain} already met quota ({domain_counts[target_domain]}).")
        return None, 0, 0

    from collections import Counter
    degree = Counter(edge.split("->")[-1] for edge in existing_edges)
    snapshot = REPO_ROOT / "atlas/expanded_global.json"
    blocked = set(json.loads(snapshot.read_text())) if snapshot.exists() else set()
    known = {str(n.get("doi")).lower().removeprefix("https://doi.org/"): n["id"]
             for n in nodes_by_id.values() if n.get("doi")}
    leaves = [i for i,n in nodes_by_id.items() if canonical_domain(n.get("domain"))==target_domain
              and i.startswith("OA_W") and i not in blocked and i not in expanded_set and degree[i]<2
              and not hold_for_review(n,target_domain,worker_id,"snapshot")]
    seeds = [doi for doi in EXTRA_SEEDS.get(target_domain,[]) if doi not in expanded_set
             and known.get(doi.lower()) not in nodes_by_id]
    candidates = []
    for tier in (0, 1):
        candidates.extend(seed_order([i for i in leaves if degree[i] == tier], worker_id, target_domain))
    candidates.extend(seed_order(seeds, worker_id, target_domain))
    if os.environ.get("TIC_LEASE_SEEDS")=="1":
        if __package__:
            from .tic_frontier import reserve
        else:
            from tic_frontier import reserve
        candidates = reserve(candidates)
        print("TIC-LEASE", len(candidates), "exclusive seeds. No automatic fallback.")
    if target_domain in ("Hardware","Humanities, Education & Policy"):
        min_cites=min(min_cites,50)
    new_nodes: dict[str, dict] = {}
    new_edges: list[dict] = []
    start_requests = _budget.meter.requests
    productive = 0
    for key in candidates[:16]:
        if productive >= seeds_per_round or _budget.meter.requests-start_requests>=52:
            break
        before = len(new_nodes)
        fw = fetch_oa_work(key, mailto=mailto)
        expanded_set.add(key)
        if not fw:
            continue
        wid="OA_"+fw["id"].rsplit("/",1)[-1]
        if wid in blocked or degree[wid]>=2 or (wid!=key and wid in expanded_set):
            continue
        expanded_set.add(wid)
        fnode = work_to_node(fw, target_domain, worker_id)
        if not fnode or (fnode["id"] not in nodes_by_id and fnode["cited_by_count"] < (30 if fnode["year"] >= 2023 else min_cites)):
            continue
        if hold_for_review(fnode,target_domain,worker_id,"seed",topic=fw.get("primary_topic")):
            continue
        if fnode["id"] not in nodes_by_id and fnode["id"] not in new_nodes:
            new_nodes[fnode["id"]] = fnode
        refs = (fw.get("referenced_works") or [])[:25]
        fetched_refs = []
        for rurl in refs:
            rwid = "OA_" + rurl.rsplit("/", 1)[-1]
            if rwid in nodes_by_id:
                rn = nodes_by_id[rwid]
                if (rn.get("year") or 9999) <= fnode["year"]:
                    fetched_refs.append(rn)
                continue
            if _budget.meter.requests-start_requests>=52:break
            rw = fetch_oa_work(rurl, mailto=mailto)
            time.sleep(0.30)
            if not rw:
                continue
            rn = work_to_node(rw, target_domain, worker_id)
            if not rn:
                continue
            # Strict chronology + quality admission bar
            if rn["year"] > fnode["year"]:
                continue
            min_bar = 30 if rn["year"] >= 2023 else min_cites
            if rn["cited_by_count"] < min_bar:
                continue
            if rn["id"] not in nodes_by_id and hold_for_review(
                    rn,target_domain,worker_id,"reference",fnode["id"],rw.get("primary_topic")):
                continue
            fetched_refs.append(rn)
            if len(fetched_refs) >= top_k * 2:
                break

        fetched_refs.sort(key=lambda x: int(x.get("cited_by_count") or 0), reverse=True)
        for rn in fetched_refs[:top_k]:
            if rn["id"] == fnode["id"]:
                continue
            if rn["id"] not in nodes_by_id and rn["id"] not in new_nodes:
                new_nodes[rn["id"]] = rn
            ekey = f"{rn['id']}->{fnode['id']}"
            if ekey not in existing_edges:
                existing_edges.add(ekey)
                new_edges.append({
                    "source": rn["id"],
                    "target": fnode["id"],
                    "relation": "cites_landmark",
                    "evidence_tier": "E0_swarm_worker",
                    "submitted_by": worker_id,
                })

        if len(new_nodes)>before:
            productive+=1

    if not new_nodes and not new_edges:
        print(f"[NOOP] {target_domain}: 0 new qualifying nodes/edges.")
        return None, 0, 0

    out_dir = INBOX_ROOT / slugify(worker_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    batch_path = out_dir / f"{ts}_{slugify(target_domain)}.jsonl"

    lines = []
    for n in new_nodes.values():
        lines.append(json.dumps({"record_type": "node", "data": n}, ensure_ascii=False))
    for e in new_edges:
        lines.append(json.dumps({"record_type": "edge", "data": e}, ensure_ascii=False))
    payload = "\n".join(lines) + "\n"
    with batch_path.open("xb") as stream:
        stream.write(payload.encode("utf-8"))

    sha = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    manifest = {
        "schema": "tic.swarm_inbox_batch.v1",
        "worker_id": worker_id,
        "contributor": contributor,
        "domain": target_domain,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "batch_file": batch_path.name,
        "batch_sha256": sha,
        "missing_doi_count": sum(not n.get("doi") for n in new_nodes.values()),
        "new_nodes": len(new_nodes),
        "new_edges": len(new_edges),
    }
    if __package__:
        from .tic_receipt import register
    else:
        from tic_receipt import register
    if os.environ.get("TIC_LOCAL_CLAIM")=="1":
        manifest["claim_commitment"]=register(worker_id,sha)
        manifest["claim_scheme"]="tic-claim-v1"
    manifest_path = batch_path.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[BATCH] {target_domain}: +{len(new_nodes)} nodes, +{len(new_edges)} edges -> {batch_path.relative_to(REPO_ROOT)}")
    return batch_path, len(new_nodes), len(new_edges)


def push_worker_branch(worker_id: str, batch_path: Path) -> None:
    # Never switch, stage or write state in the contributor's checkout.
    import tempfile
    from shutil import copyfile
    if __package__:
        from .tic_return import read_batch
    else:
        from tic_return import read_batch
    manifest=batch_path.with_suffix(".manifest.json")
    if read_batch(manifest)[0]["worker_id"] != worker_id:
        raise ValueError("Wrong batch owner")
    branch = f"worker/{slugify(worker_id)}"
    git_env={k:v for k,v in os.environ.items() if k!="OPENALEX_API_KEY"}
    origin = subprocess.check_output(["git","remote","get-url","origin"],cwd=REPO_ROOT,env=git_env,text=True).strip()
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args):
            subprocess.run(["git",*args],cwd=tmp,env=git_env,check=True)
        git("clone","--quiet","--no-checkout","--",origin,".")
        has = subprocess.run(["git","show-ref","--verify","--quiet","refs/remotes/origin/"+branch],cwd=tmp)
        base="origin/"+branch if has.returncode==0 else "origin/main"
        git("read-tree",base)
        paths=[]
        for source in (batch_path,manifest):
            rel=source.relative_to(REPO_ROOT)
            dest=Path(tmp)/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            if subprocess.run(["git","ls-files","--error-unmatch","--",str(rel)],cwd=tmp,env=git_env,capture_output=True).returncode==0:
                raise ValueError("Already submitted path")
            copyfile(source,dest)
            paths.append(str(rel))
        git("add","-f","--",*paths)
        # Point HEAD at the parent without checking out any remote files.
        git("update-ref","--no-deref","HEAD",base)
        git("commit","-m",f"inbox({worker_id}): add {batch_path.stem}")
        git("push","origin","HEAD:refs/heads/"+branch)


def main() -> None:
    ap = argparse.ArgumentParser(description="TIC Zero-Conflict Swarm Worker")
    ap.add_argument("--worker-id", required=True, help="Unique worker slug, e.g. mac-liu, hyh-codex, anqi-win")
    ap.add_argument("--contributor", default="TIC Volunteer", help="Human contributor name for Byline ledger")
    ap.add_argument("--domain", default="auto", help="Domain name or 'auto' to shard across the three least complete domains")
    ap.add_argument("--mailto", default=None, help="Polite pool email for OpenAlex/Crossref")
    ap.add_argument("--rounds", type=int, default=1, help="Number of batches to run")
    ap.add_argument("--seeds-per-round", type=int, default=2)
    ap.add_argument("--top-k", type=int, default=6)
    ap.add_argument("--min-citations", type=int, default=150)
    ap.add_argument("--interval-sec", type=int, default=0)
    ap.add_argument("--push-branch", action="store_true", help="Auto-push batch to origin/worker/<worker_id>")
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", args.worker_id):
        ap.error("Use a public, lowercase worker ID (1-48 letters, digits, _ or -)")
    state_file = INBOX_ROOT / slugify(args.worker_id) / ".expanded_frontiers.json"
    expanded = set(json.loads(state_file.read_text(encoding="utf-8"))) if state_file.exists() else set()

    tot_n = tot_e = 0
    for r in range(1, args.rounds + 1):
        print(f"=== Worker {args.worker_id} | Round {r}/{args.rounds} ===")
        _budget.begin(json.dumps([args.worker_id,args.domain,args.seeds_per_round,args.top_k,
                                  args.min_citations,sorted(expanded),os.environ.get("TIC_LEASE_SEEDS","0")]))
        try:
            bp, nn, ne = run_one_batch(
                args.worker_id, args.contributor, args.domain, args.mailto,
                args.seeds_per_round, args.top_k, args.min_citations, expanded,
            )
        finally:
            print("TIC-USAGE",json.dumps(_budget.meter.report()))
        tot_n += nn
        tot_e += ne
        state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp=state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(sorted(expanded), indent=2), encoding="utf-8")
        os.replace(tmp,state_file)
        _budget.finish()
        if bp and args.push_branch:
            push_worker_branch(args.worker_id, bp)
        if r < args.rounds and args.interval_sec > 0:
            time.sleep(args.interval_sec)

    print(f"[DONE] Worker {args.worker_id}: total +{tot_n} nodes, +{tot_e} edges queued in atlas/inbox/.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Cancelled. No further requests.")
