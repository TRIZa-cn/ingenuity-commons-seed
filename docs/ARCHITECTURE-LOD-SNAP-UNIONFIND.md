# Ingenuity Commons Core Architecture: Multi-Resolution LOD, TRIZ Canonical Snap-Rounding, and Append-Only Union-Find Quotient Graphs

> **Purpose**: This specification addresses the two deepest foundational critiques of any global Human Thought Lineage Atlas:
> 1. **The Leaf-Granularity / Admission Problem** (*"Just as computing the intersection of two lines requires choosing a decimal precision, which granular paper/idea leaves deserve to enter the global atlas?"*)
> 2. **The Synonymous-Representation Stitching Problem** (*"When two independent contributors describe the exact same idea in different words, naive graph stitching creates two disjoint nodes so incoming/outgoing lineage lines fail to meet at a single intersection."*)

---

## 1. Multi-Resolution Level-of-Detail (`Z0–Z3` LOD) — Solving Leaf Granularity Without Gatekeeping Bias

Rather than enforcing a brittle binary admission filter (*"in vs. out"*), Ingenuity Commons adopts a **Google-Maps-style 4-tier Level-of-Detail (LOD) hierarchy** coupled with **evidence-driven upward promotion**:

| LOD Tier | Scope & Typical Scale | Default Macro Visibility | Admission & Promotion Rule |
|---|---|---|---|
| **`Z0` Paradigm Pillars** | ~100–500 cross-century breakthroughs (Relativity, Shannon, Turing, DNA, Transformer, RSA) | Always visible in global view | Core-maintainer Quorum (Tier C, ≥3 reviewers + 7-day notice) |
| **`Z1` Methodological Hubs** | ~5,000 reusable primitives (DANN, GraphSAGE, GCN, SimCLR, ResNet, BERT, LoRA) | Visible at domain zoom | Cross-domain external reliance across ≥2 independent venues |
| **`Z2` Sub-Domain Milestones** | ~50,000 sub-field benchmarks & architectures (ET-BERT, FlowScope, DCI, AFLFast) | Visible on sub-domain zoom | Verified `E1-t` lineage + sustained sub-field adoption |
| **`Z3` Domain Application Leaves** | All valid, integrity-passing peer-reviewed papers, preprints, RFCs, or commits (e.g., individual PhD papers) | **Stored in full (`~0.6 KB/node`), collapsed under `Z1/Z2` parents by default** | **Automatic low-friction admission** once `byline-audit` passes (`creditStatus = eligible_for_attribution`); **automatically promoted** to `Z2/Z1` if future external non-homogeneous realized impact `R_ext(t)` crosses the promotion threshold! |

**Why this eliminates both false rejection and graph bloat**:
- A seemingly modest `Z3` leaf today is never arrogantly excluded (preserving historical priority if it sparks a breakthrough 5 years later, where backward-propagated `R_ext(t)` automatically promotes it);
- Macro views (`Z0/Z1`) stay crisp, readable, and immune to flood-spamming.

---

## 2. Artifact vs. Canonical Concept Separation + TRIZ Snap-Rounding

In computational geometry, **Snap Rounding** prevents floating-point intersection drift by snapping vertices within radius $\varepsilon$ onto a canonical grid. Ingenuity Commons applies the exact semantic analogue:

1. **Strict Two-Layer Entity Separation**:
   - **Artifact Nodes (`Artifact`)**: Concrete immutable records anchored to external IDs (`DOI`, `arXiv`, `IETF RFC`, `Git SHA-256`). Artifacts are **never merged** — Paper A and Paper B remain distinct artifacts forever.
   - **Canonical Idea Nodes (`Concept`)**: Abstract reusable ideas, mechanisms, or problem-solving operators extracted from artifacts. Multiple artifacts can instantiate or refine the same `Concept`.
2. **Three-Part Canonical Signature (TRIZ Snap-Rounding Key)**:
   Every `Concept` node carries a deterministic canonical signature:
   $$\text{Sig}(c) = \big(\underbrace{\text{TRIZ\_Tuple}(c)}_{\text{Contradiction} \times \text{Object} \times \text{Principle}},\ \underbrace{\text{IO\_Schema}(c)}_{\text{Input}\to\text{Output Type}},\ \underbrace{\text{Anc}(c)}_{\text{Top-}k\text{ Upstream Ancestor IDs}}\big)$$
   Mapping free-form natural-language titles onto the controlled TRIZ contradiction/principle vocabulary collapses superficial wording differences onto the same semantic grid cell.

---

## 3. Append-Only Union-Find Quotient Graph — Lossless Stitching & Reversible Merging

When a volunteer opens a PR to stitch a new subgraph onto the macro atlas:

1. **Pre-Merge CI Seam Deduplication Probe**:
   - `verify_pr.py` / `byline-audit.mjs` computes combined similarity between each new `Concept` and existing concepts:
     $$S(c_{\text{new}}, c_{\text{old}}) = 0.55 \cdot \text{Jaccard}_{\text{lex+TRIZ}}(c_{\text{new}}, c_{\text{old}}) + 0.45 \cdot \text{Jaccard}_{\text{anc}}(\text{Anc}(c_{\text{new}}), \text{Anc}(c_{\text{old}}))$$
   - If $S \ge \tau_{\text{snap}}$ (default `0.55`) and $c_{\text{old}}$ is not already cited, CI flags `POTENTIAL_UNATTRIBUTED_IDEA_OVERLAP` and prompts the contributor either to cite/differentiate or to snap onto `c_old`.
2. **Post-Hoc Lossless Merging via Union-Find (`node_alias_merge`)**:
   - If two synonymous ideas were previously admitted as separate nodes `IDEA_A` and `IDEA_B`, **neither historical node is ever deleted** (strict Append-Only immutability).
   - Instead, contributors submit a Tier B **Seam PR** (requiring ≥2 cross-domain reviewers) appending a `node_alias_merge(alias=IDEA_B, canonical=IDEA_A, evidence=...)` record to `atlas/amendments/`.
   - At render and attribution time, the engine computes the **Union-Find Quotient Graph** $G / \!\sim$: all incoming and outgoing edges of `IDEA_A` and `IDEA_B` converge cleanly onto the single canonical intersection `find(IDEA_A) == find(IDEA_B)`.
   - **100% Reversible**: If future scholarship proves `IDEA_A` and `IDEA_B` have a genuine structural divergence, a subsequent `alias_split` amendment cleanly separates them without losing any historical provenance.
3. **Explicit Uncertainty (`R1` Soft Edge)**:
   - Borderline pairs ($0.40 \le S < 0.55$) are neither force-merged nor treated as unrelated; they are linked by a dashed `near_equivalent_candidate` edge pending community adjudication.
