# TIC v1.2 Protocol Roadmap: Unified Epistemic Governance & Cross-Realm Evolution Atlas

**Status**: Approved Roadmap Specification (v1.2-draft)  
**Target**: Evolving The Ingenuity Commons (TIC) into a **Unified Evolutionary Atlas of Human Science, Engineering, and Cultural Imagination**  
**Date**: 2026-12-28

---

## 1. Vision & First-Principles Premise

Academic peer-reviewed journals do **not** guarantee eternal truth—retractions, errata, and misidentified experimental lineages (e.g., MC38 cell-line drift) happen routinely. Conversely, non-traditional web sources (specialized wikis such as Fandom, technical standards blogs, open-source documentation, oral histories, and cross-civilization archives) capture rich cultural, historical, and imaginative lineages that traditional citation databases ignore.

TIC v1.2 therefore rejects binary gatekeeping by "publication prestige alone" and unifies **science, engineering, humanities, and cultural imagination** under one auditable, evidence-tiered governance protocol—while strictly isolating empirical ground truth from fictional/cultural layers.

---

## 2. Four Core Governance Mechanisms (TIC v1.2)

### Mechanism 1: Two Orthogonal Axes (`realm` × `evidence_tier`) + Web Snapshot Archiving
Every node and edge carries two independent, machine-readable axes:

1. **Epistemic Realm (`realm`) — Hard Firewall Against Contamination**
   - `empirical_science`: Peer-reviewed science, engineering, code, standards, datasets, clinical/lab protocols.
   - `humanities_civilization`: History of science, philosophy, education, technology policy, cross-civilization classics.
   - `cultural_fictional`: Fictional worlds, sci-fi literature, mythology, and cultural canons (e.g., *Harry Potter*, *Dune*, *Snow Crash*, *Three-Body Problem*).
   - **Firewall Rule**: Default scientific search, WDO high-purity exports, and foundation-model training slices load **only** high-evidence tiers from `empirical_science` and `humanities_civilization`. Cross-realm inspiration links (e.g., *Snow Crash* → Metaverse, *Foundation* → Complex Systems / Psychohistory) are explicitly typed as `cultural_inspiration` bridges and opt-in in UI views.
2. **Evidence Tier & Snapshot Provenance (`evidence_tier` + `web_archive_hash`)**
   - Regardless of source (Nature or Fandom), automated extractions enter as `E0` (dashed candidate edge).
   - Promotion to `E1-t` (anchored passage), `E1-v` (≥2 independent verified reviewers), or `E2` (reproducible code/experiment/primary archive) requires verifiable evidence.
   - **Web Snapshot Anchoring**: Non-DOI web sources must attach `source_url`, `captured_at_utc`, an exact `evidence_quote`, and a content `web_archive_hash` (SHA-256 of normalized excerpt or Wayback/Perma.cc snapshot URI) to prevent link rot and silent post-hoc edits.

### Mechanism 2: Append-Only Errata, Retraction & Falsification Propagation
- **Zero Silent Deletion**: Whether a journal retracts a paper, a reagent lineage is invalidated, or a cultural wiki entry is contradicted by primary canon, historical nodes are **never** silently erased.
- **Explicit Typed Correction Edges**: Corrections are appended as immutable, timestamped, evidence-backed edges: `retracted_by`, `corrected_by`, or `falsified_by` (linking directly into TIC's `amendments` log).
- **Downstream Propagation Flags**: When an upstream node receives a verified retraction/falsification edge, all direct downstream edges automatically inherit a `upstream_amended` warning badge prompting re-verification.
- **Equal/Higher Credit for Falsification**: Validated negative results and evidence-backed falsifications earn equal or higher Byline credit than positive confirmations, countering publication bias.

### Mechanism 3: Multi-Perspective Coexistence (`perspective` Forking vs. Edit Wars)
- Traditional wikis force one canonical prose article per topic, triggering endless "edit wars" across cultural, historiographical, or canon/fanon lines.
- TIC's graph model enables **shared nodes with perspective-tagged parallel edges** (`perspective`: e.g., `western_historiography`, `chinese_historiography`, `primary_canon`, `expanded_universe`).
- Users switch or overlay perspectives in the UI—preserving civilizational and scholarly plurality while keeping every claim anchored to explicit primary evidence.

### Mechanism 4: Fandom-Inspired Community Quality Engine + Mandatory Evidence + AI-Assisted Multi-Reviewer Quorum
TIC adapts Fandom's proven low-friction community participation (clear roles, belonging, and badges) while enforcing strict scientific auditability:

1. **Community Roles & Badges**
   - **Patroller (巡查员)**: Performs 30-second evidence-backed micro-checks and flags unsupported `E0` edges or realm leaks.
   - **Domain Custodian (领域维护者)**: Curates high-signal pillars, maintains topic taxonomy, and resolves routine disputes.
   - **Epistemic Arbiter (争议仲裁者)**: Reviews high-complexity disputes and cross-realm/retraction escalations.
2. **Mandatory Evidence Rule (No Naked Votes)**
   - Both micro-edits and falsification/flagging challenges **must** cite a verifiable source (DOI, ISBN/page, primary archive, or `web_archive_hash` snapshot quote). Naked opinions without evidence are rejected at submission.
3. **Complexity-Scaled Quorum (≥2 Reviewers) with AI Assistance**
   - AI assistants pre-locate candidate passages, verify URLs/DOIs, check chronology, and surface counter-evidence to slash human review time—**never** replacing human sign-off on disputed or high-impact edges.
   - **Tier-1 (Low Complexity — Direct Passage Check)**: `≥2` independent human reviewers agree (reCAPTCHA-style consensus).
   - **Tier-2 (Medium Complexity — Cross-Domain / Non-Formal Source)**: `≥3` independent reviewers (at least 1 Domain Custodian) with AI-assisted evidence cross-check.
   - **Tier-3 (High Complexity — Retraction Propagation / Historiographical Dispute)**: `≥5–7` independent reviewers (including ≥2 Arbiters) or dual-blind paired teams.
4. **Progressive Byline Credit Scaling**
   - Byline credit scales monotonically with **verified review count, task complexity, and independent consensus survival**: the more independent reviewers confirm a submitted correction/falsification (or the more complex the audited edge), the higher the contributor's immutable Byline credit and academic/community badge progression.

---

## 3. Pilot Milestones

| Milestone | Scope | Status |
|---|---|---|
| **M1 (v1.2-MVP)** | Cross-realm **Sci-Fi → Real-World Tech** interactive pilot (`docs/pilot-scifi-tech.html`) demonstrating `realm` firewall, `web_archive_hash`, mandatory-evidence micro-flagging, AI-assisted ≥2 reviewer quorum, and Byline credit scaling | Delivered in this release |
| **M2 (v1.2-HistSci)** | **History of Science & Philosophy of Technology** evolutionary river (`docs/river-sci-history.html`) anchored on Prof. Wu Guosheng (*Shi yu Si* / Tsinghua DHS) and international historiography of science | Delivered in this release |
| **M3 (v1.2-Schema)** | Formalize `realm`, `perspective`, `web_archive_hash`, and `review_quorum` fields in `scripts/verify_pr.py` and `triza.cn/tic/` task pool | Planned with `dev71` |
