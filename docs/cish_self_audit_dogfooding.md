# CISH v2.2 Dogfooding Self-Audit & Study Evolutionary Lineage

> Generated automatically from `docs/CISH_v2.1_Manuscript.md` on `2026-12-26T01:34:29Z` using the exact unified `E0` vs `E1-t` formulas.

## 1. Self-Audit of This Study's Own 28 References ("Eating Our Own Dogfood")

- **Static Metadata `E0` Top-1 Pick**: **Ref [16] Jumper et al. (2021) Nature AlphaFold2** (`E0 = 5.98%`, actual role: **Background / Domain Cohort Example** — cited only as a domain example, 0 times in Methods!).
- **Full-Text `E1-t` Top-1 Pick**: **Ref [2] Wang, Song & Barabasi (2013) Science WSB** (`E1-t = 13.48%`, actual role: **Core Method (Causal WSB Baseline)** — directly implemented in Methods & Table 2!).
- **Result on Our Own Paper**: **`top1_match = False`** — our own paper directly reproduces the core empirical finding: static metadata mistakes a mega-cited framing example for the primary methodological parent, while `E1-t` recovers the true methodological/infrastructure spine (`WSB 2013`, `OpenAlex`, `ar5iv`, `Europe PMC`, `WebR`, `Teufel/Jurgens`, `Decan`).
- **Own-Paper Hollow Ratio**: `24/28` (`85.7%`) background/example references vs `4/28` core Methods/infrastructure citations.

### Top-8 Comparison: Static `E0` Ranking vs Full-Text `E1-t` Ranking on This Manuscript

| Rank | Static `E0` Pick (Global Citations + Recency) | True Role in Our Paper | Full-Text `E1-t` Pick (Body + Methods + Usage) | True Role in Our Paper |
|---:|---|---|---|---|
| #1 | Ref [16] Jumper et al. (2021) Nature AlphaFold2 (`5.98%`) | Background / Domain Cohort Example | Ref [2] Wang, Song & Barabasi (2013) Science WSB (`13.48%`, 8x / 1m) | Core Method (Causal WSB Baseline) |
| #2 | Ref [15] Polack et al. (2020) NEJM BNT162b2 mRNA (`5.29%`) | Background / Domain Cohort Example | Ref [11] Ginev (2024) ar5iv HTML5 Corpus (`6.96%`, 2x / 1m) | Core Infrastructure (arXiv Full-Text Parser Input) |
| #3 | Ref [28] Brooks et al. (2024) Sora World Simulators (`4.73%`) | Background / Prospective Benchmark Domain | Ref [12] Ferguson et al. (2021) NAR Europe PMC (`6.96%`, 2x / 1m) | Core Infrastructure (PMC JATS XML Input) |
| #4 | Ref [14] Anzalone et al. (2019) Nature Prime Editing (`4.49%`) | Background / Domain Cohort Example | Ref [18] Priem et al. (2022) OpenAlex Open Catalog (`6.96%`, 2x / 1m) | Core Infrastructure (Longitudinal Data Source) |
| #5 | Ref [25] LeCun (2022) JEPA Autonomous Intelligence (`4.49%`) | Background / Prospective Benchmark Domain | Ref [7] Teufel et al. (2006) EMNLP Citation Function (`5.22%`, 3x / 0m) | Core Method (Citation Function Taxonomy) |
| #6 | Ref [19] Hendrycks & Gimpel (2016) GELU (`4.42%`) | Background / Breakout Case Example | Ref [8] Jurgens et al. (2018) TACL Citation Frames (`5.22%`, 3x / 0m) | Core Method (Citation Frame Baseline) |
| #7 | Ref [24] Hafner et al. (2023) DreamerV3 (`4.4%`) | Background / Prospective Benchmark Domain | Ref [1] Fortunato et al. (2018) Science of science (`4.35%`, 5x / 0m) | Background / Framing |
| #8 | Ref [18] Priem et al. (2022) OpenAlex Open Catalog (`4.3%`) | Core Infrastructure (Longitudinal Data Source) | Ref [24] Hafner et al. (2023) DreamerV3 (`4.35%`, 2x / 0m) | Background / Prospective Benchmark Domain |

### Methodological Provenance of Core Formulas (`R`, `F_damped`, `F_naive`, `F_wsb`)

- **Original / Constructed by This Study**: 5-year realized increment `R(t0+5)`, closed-form damped-acceleration baseline `F_damped` (validated #1 across an 8-model causal benchmark & 27-point hyperparameter grid), minimal persistence `F_naive = 5*c(t0)`, and the cross-ecosystem `E0` vs `E1-t` deterministic auditing pipeline.
- **Adopted & Adapted from Prior Literature**: Causal pre-`t0` truncated fit of the Wang–Song–Barabási log-normal model (`Ref 2`); citation-function conceptual taxonomy (`Ref 7, 8`); software dependency survival framework (`Ref 3`, extended here from catalog metadata to WebR executable verification `Ref 21`).

## 2. Evolutionary Idea & Human-AI Collaboration Lineage of This Study (`v0.9 -> v2.2`)

```mermaid
flowchart TD
    EVO_01["v0.9 Problem Formulation (Human PI)<br/>E0 static vs E1-t witnessed provenance"]
    EVO_02["v1.0 TIC Seed Atlas (PI + Antigravity)<br/>LOD + TRIZ Snap-Rounding + Append-Only Union-Find"]
    EVO_03["v1.5 Empirical Scale-Up<br/>P0 3,484 obs + P1 443 papers + CRAN WebR + 8 WM forecasts"]
    EVO_04["v2.0 Independent Adversarial Audit<br/>Cursor + WorkBuddy #48 catch formula drift & clustering"]
    EVO_05["v2.1 Closed Rigor Release<br/>10k Cluster Bootstrap + WSB Baseline + 150-Edge Blind Gold Kit"]
    EVO_06["v2.2 Overnight Scale-Up (24 Rounds)<br/>667 Papers / 4,900 Edges (+50.6%) + 1,226 Atlas Nodes"]
    EVO_07["v2.2 Strategic & Systems Synthesis (PI + Antigravity)<br/>8-Model F_damped Ablation + Dogfooding + IMRaD+L<br/>+ TIC v2.0 Machine-First Parquet/DNS/Foundation/MartXData"]
    EVO_01 --> EVO_02 --> EVO_03 --> EVO_04 --> EVO_05
    EVO_05 --> EVO_06 --> EVO_07
    EVO_05 --> EVO_07
```

*(Note on authorship compliance: Per Nature Portfolio policy, AI systems are never listed as authors; this provenance graph serves purely as a transparent, auditable demonstration of step-by-step human-directed research lineage for Extended Data and the editorial Cover Letter.)*
