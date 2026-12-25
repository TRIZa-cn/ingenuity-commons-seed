# Convergence, Regime Jumps, and Hollow Citations in Evolving Human Knowledge Graphs

**Authors:** Wenyin Liu$^{1,2*}$, Yiheng Huang$^{1,2}$, Anqi Ning$^{1,2}$, Kai Wang$^{3*}$  
$^1$Beijing University of Posts and Telecommunications, Beijing, China. $^2$Zhongguancun Laboratory, Beijing, China. $^3$Beijing Denglu Technology Ltd, Beijing, China.  
$^*$Co-corresponding authors: Wenyin Liu (`liuwy@zgclab.edu.cn`); Kai Wang (`kaiwen@denglu.net.cn`).

**Target Venues:** *Nature Human Behaviour* / *Proceedings of the National Academy of Sciences (PNAS)* / *Science Advances*  
**Preprint Category:** `physics.soc-ph` (cross-list `cs.DL`, `cs.AI`) · **Open Commons:** **TRIZa Ingenuity Commons (TIC; Chinese: 倕思薪火)** — live interactive atlas at `https://triza-cn.github.io/ingenuity-commons-seed/` and repository at `https://github.com/TRIZa-cn/ingenuity-commons-seed` (Apache-2.0 code; CC BY-SA 4.0 data).

---

## Abstract

Scientific evaluation relies heavily on static citation counts, yet citation volume conflates smooth incremental accumulation with rare paradigm breakouts and masks whether a citing paper actually depended on the cited method. Here we formulate and test the Contribution Impact Stabilization and Jump Hypothesis (CISH), which separates realized downstream impact $R(t)$ from time-bounded prospective expectations $F(t_0, H)$ inside an append-only, multi-resolution knowledge graph (**TRIZa Ingenuity Commons, TIC**). In a ten-year causal rolling-origin backtest of 1,453 papers across artificial intelligence and world models, cybersecurity, and physics ($N = 3,484$ five-year forecast horizons), 82.2% of trajectories converged within a factor of two of pre-origin forecasts ($\text{Spearman }\rho = 0.957$), whereas 7.8% (271 observations) underwent sharp regime jumps exceeding twice predicted impact. Jump prevalence differed markedly by discipline: 16.2% in AI and world models versus 5.5% in cybersecurity and 2.5% in physics (a 6.5-fold spread). Strictly causal pre-origin dynamics and cross-domain bridging predicted unseen 2020–2025 jumps out of sample, raising ROC-AUC from 0.847 to 0.922 ($\Delta = +0.075$, bootstrap $p = 0.0005$), doubling PR-AUC from 0.275 to 0.590, and maintaining ROC-AUC of 0.851 among mature sleeping-beauty papers aged seven years or older ($n = 1,763$). Auditing the full text of 42 landmark open-access papers (268 citation edges) via ar5iv further showed that 57.5% of high-impact incoming citations appear only in introductions or related work with zero methodological reliance, causing metadata priors to misidentify the top substantive predecessor in 71.4% of papers. Finally, we pair these historical findings with a cryptographically sealed 2026–2030 prospective forecast registry for World Models (SHA-256 `60c496aa...`) and a Goodhart-resistant open-commons governance architecture.

---

## Introduction

Measuring the value of a scientific contribution is difficult because intellectual influence unfolds asynchronously. A foundational paper may attract steady incremental citations for a decade, or lie dormant before triggering a delayed paradigm shift ("sleeping beauty") when an adjacent field supplies missing tools or compute¹˒². Conventional bibliometric metrics collapse these distinct temporal regimes into a single scalar citation count, creating two systemic failures.

First, single-number impact scores encourage Goodhart's Law: once citation totals govern funding, hiring, and automated agent reward loops, contributors optimize for surface citations rather than verifiable methodological reliance³. Second, raw citation edges treat a passing mention in an introduction identically to an indispensable mathematical or algorithmic dependency. In a companion study (*TRIZa / Byline*), we examine the micro-level verification consequences of this conflation in retracted clinical reviews, software security advisories, and isolated language-model audits. Here, we investigate the macroscopic dynamics of knowledge graphs themselves: how realized influence evolves against prior expectations across disciplines, whether delayed paradigm jumps emit observable structural precursors before breakout, how severely metadata-only lineage graphs are distorted by hollow citations, and how an open public knowledge graph can remain auditable at global scale.

To address these questions, we propose the **Contribution Impact Stabilization and Jump Hypothesis (CISH)**. Rather than combining past achievement and future promise into one composite score, CISH mandates a strict two-dimensional separation:
1. **Realized impact $R(t)$**: impact verified retrospectively through observable downstream reliance and credit backpropagation up to time $t$;
2. **Horizon-bounded prospective expectation $F(t_0, H)$**: a cryptographically sealed expectation formed strictly from information available at origin $t_0$ for a fixed future horizon $H > t_0$.

Under CISH, most scientific contributions exhibit monotonic convergence in which the residual $\Delta(t) = |R(t) - F(t_0, H)|$ narrows toward steady decay, punctuated by heavy-tailed **regime jumps** ($R > 2F$) when cross-domain recombination unlocks latent value. Because $R(t)$ and $F(t_0, H)$ are never summed, speculative optimism cannot inflate realized credit, and retrospective luck cannot retroactively rewrite earlier forecasts.

---

## Results

### 1. Cross-domain convergence and heavy-tailed regime jumps over ten years (P0)

To test CISH without hindsight leakage, we conducted a ten-year historical rolling-origin backtest across three distinct scientific domains: **AI & World Models** (482 papers), **Cybersecurity** (484 papers), and **Physics** (487 papers). To avoid celebrity-only selection bias, each domain combined curated and open-atlas works with a deterministic stratified OpenAlex sample drawn equally from high-impact ($>300$ citations) and mid-impact ($30$–$300$ citations) papers published between 2008 and 2019 (1,453 unique papers total). At three forecast origins ($t_0 \in \{2016, 2018, 2020\}$), we constructed a strictly causal damped-growth forecast $F(t_0, t_0 + 5)$ using only citations accrued up to year $t_0$, and evaluated it against realized five-year forward citations $R(t_0 + 5)$ in 2021, 2023, and 2025 ($N = 3,484$ paper-origin observations; **Fig. 1a,b**).

Across all 3,484 observations, causal five-year forecasts tracked realized citation volume closely ($\text{Spearman }\rho = 0.9571$, median $R/F = 0.984$, median $|\log_{10}(R/F)| = 0.1331$), with **82.2%** of trajectories converging inside the $[0.5F, 2.0F]$ stabilization corridor (**Table 1**). However, **7.8% (271/3,484)** experienced major regime jumps ($R > 2.0F$ and $R \ge 100$), while 10.0% decayed below $0.5F$.

| Scientific Domain | Observations ($n$) | Unique Papers | Spearman $\rho(F, R)$ | Median $R/F$ | Converged $[0.5F, 2F]$ | **Regime Jump ($R > 2F, \ge 100$)** | Decayed ($<0.5F$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **AI & World Models** | 1,100 | 482 | 0.9442 | 1.097 | 76.8% | **16.2% (178)** | 7.0% |
| **Cybersecurity** | 1,135 | 484 | 0.9605 | 0.965 | 87.2% | **5.5% (62)** | 7.3% |
| **Physics** | 1,249 | 487 | 0.9334 | 0.918 | 82.4% | **2.5% (31)** | 15.1% |
| **Overall** | **3,484** | **1,453** | **0.9571** | **0.984** | **82.2%** | **7.8% (271)** | **10.0%** |

Regime-jump dynamics displayed striking disciplinary heterogeneity (**Fig. 1b**). In AI and World Models, 16.2% of five-year trajectories broke above twice their causal forecast, **6.5 times the rate in Physics (2.5%)** and **2.95 times the rate in Cybersecurity (5.5%)**. Conversely, Physics showed the highest post-peak decay rate (15.1%), while Cybersecurity exhibited the tightest stabilization (87.2% converged). The largest realized breakouts captured classic delayed paradigm catalysts, including *Gaussian Error Linear Units (GELUs)* (2016; $F = 36 \to R = 3,676$, a **103.1-fold** jump over 2018–2023), Sohl-Dickstein et al.'s *Deep Unsupervised Learning using Nonequilibrium Thermodynamics* (2015; $F = 92 \to R = 8,006$, an **86.6-fold** jump over 2020–2025 as diffusion models took off), *Conditional GANs* (42.6-fold), Farhi et al.'s *Quantum Approximate Optimization Algorithm (QAOA)* in Physics (38.2-fold), and *Adam* (32.1-fold). These academic findings mirror our independent ten-year CRAN software-ecosystem backtest (`Exp-CISH-2`), where dependency impact likewise partitions into a stable majority and a heavy-tailed breakout minority.

### 2. Causal pre-origin precursors predict regime jumps out of sample (P2)

A central question for the science of science is whether regime jumps are purely exogenous shocks or emit measurable precursors prior to breakout. Using strictly pre-$t_0$ observables, we tested four candidate early-warning indicators across all 3,484 observations (base jump rate 7.78%): two-year citation acceleration $c(t_0)/c(t_0-2)$, one-year acceleration $c(t_0)/c(t_0-1)$, momentum freshness $[c(t_0)+c(t_0-1)]/\text{Cum}(t_0)$, and cross-domain bridging ratio in the local citation graph, contrasted against static OpenAlex topic diversity (entropy) as a negative control.

All dynamic pre-origin precursors separated upcoming regime jumps strongly (2,000-trial permutation tests, all $p = 0.0005$): two-year acceleration achieved $\text{ROC-AUC} = 0.8891$ ($\text{PR-AUC} = 0.4662$; median jump acceleration $6.50\times$ versus $1.20\times$ for non-jumps), one-year acceleration achieved $\text{ROC-AUC} = 0.8659$, and momentum freshness reached $\text{ROC-AUC} = 0.8648$. A composite causal precursor index flagged the top 10% highest-risk papers at $t_0$ with a **45.7% realized jump rate (159/348)**, representing a **5.87-fold lift** over the base rate. By contrast, static topic entropy carried zero predictive value ($\text{ROC-AUC} = 0.4512$, $p = 0.9975$), whereas dynamic cross-domain graph bridging was significantly informative ($p = 0.0005$).

Because recently published papers naturally exhibit higher citation growth, we performed three strict confounder controls (**Fig. 1c**):
1. **Age stratification**: Precursor discrimination persisted across every age cohort, including young papers (age 2–3 years, $n = 766$, YoY $\text{AUC} = 0.8553$), mid-age papers (age 4–6 years, $n = 955$, two-year acceleration $\text{AUC} = 0.8998$), and **mature sleeping-beauty papers aged 7 years or older ($n = 1,763$, jump rate 2.8%)**, where momentum freshness achieved **$\text{ROC-AUC} = 0.8507$** and two-year acceleration achieved **$\text{ROC-AUC} = 0.8067$**.
2. **Within-domain stability**: Two-year acceleration exceeded 0.85 independently inside every discipline: **0.8962** in AI & World Models, **0.8539** in Cybersecurity, and **0.8519** in Physics.
3. **Strict temporal out-of-sample validation**: Fitting a regularized logistic model exclusively on historical origins $t_0 \in \{2016, 2018\}$ and predicting completely unseen 2020–2025 jumps, adding causal precursors to a strong baseline (paper age, domain, and cumulative citations) increased out-of-sample **ROC-AUC from 0.8467 to 0.9220** ($\Delta\text{AUC} = +0.0753$, 95% bootstrap CI $[+0.0480, +0.1050]$, $p = 0.0005$), more than doubled **PR-AUC from 0.2754 to 0.5904 (+114.4%)**, and reduced **Brier score by 28.5%** (0.0463 to 0.0332).

### 3. Full-text E1-t auditing exposes widespread hollow citations in metadata graphs (P1)

Citation counts alone cannot verify whether a downstream work genuinely built on an upstream idea. Inside our live open knowledge graph (**TRIZa Ingenuity Commons, TIC**, expanded over 50+ automated bidirectional OpenAlex rounds to >1,050 nodes and >1,470 edges), we audited **42 landmark open-access papers** spanning AI, World Models, and Cybersecurity (including *CLIP*, *Dreamer*, *DreamerV2*, *DreamerV3*, *MuZero*, *Genie*, *UniSim*, *GameNGen*, *I-JEPA*, *Spectre*, *Carlini & Wagner*, *ET-BERT*, *BERT*, *GPT-3*, *ViT*, *RAG*, and *XGBoost*) using legal public LaTeXML full text from ar5iv (**Fig. 1d**).

Across **268 incoming high-impact predecessor edges**, our deterministic parser located **266 edges (99.3% recall)** in the full-text bibliographies and honestly abstained (`R1`) on 2 unlocated preprint references. Scoring each reference by section role (Methods, Architecture, Attack, or Experiments = $3\times$; Background = $2\times$; Introduction or Related Work = $1\times$, plus substantive dependency verb weight) produced verified full-text contribution shares (`E1-t`) that diverged sharply from metadata-based priors (`E0`):
- **Low concordance with metadata priors**: E0 and E1-t shares correlated only modestly ($\text{Spearman }\rho = 0.4437$, $\text{Pearson }r = 0.4567$, mean absolute error **8.43 percentage points**).
- **Frequent misidentification of the primary predecessor**: E0 metadata priors agreed with E1-t full-text verification on the #1 predecessor in only **12 of 42 papers (28.6%)**, meaning static citation heuristics misidentified the primary methodological ancestor **71.4% of the time**.
- **Prevalence of hollow citations**: Among the 266 audited top-cited incoming links, **153 (57.5%) were framing-only or hollow citations** mentioned exclusively in introductions, related work, or bibliographies with zero appearances in method or experiment sections; only **107 (40.2%)** represented core methodological dependencies. Because metadata priors weight global citation fame, E0 inflated hollow citations by 58.5% relative to E1-t (mean 14.9% versus 9.4%). All 255 newly verified edge audits were appended non-destructively to the public Atlas (`atlas/amendments/e1t_batch_audit_20261225.jsonl`).

### 4. Cryptographically sealed prospective testbed: World Models 2026–2030

Historical backtests alone cannot eliminate subtle researcher degrees of freedom. To evaluate CISH prospectively, we focused our live crawler on **World Models**, an active subfield exhibiting a 6.61-fold annual OpenAlex title surge from 2025 (551 works) to 2026 (3,641 works), including a 29.5-fold surge in papers combining "world model" and "JEPA" (19 to 560 works). On December 25, 2026 ($t_0$), we publicly committed a SHA-256-sealed registry of **eight machine-auditable, falsifiable 2027–2030 predictions** (`WM-P01` through `WM-P08`, registry SHA-256 `60c496aa2921810373b9293cace67d5a0d77b2629da94d87348fa3cb03052dce`) covering five structural trajectories: (T1) JEPA-latent and pixel-diffusion convergence (`WM-P01`, `WM-P02`, testing whether I-JEPA + V-JEPA citations overtake DreamerV2 + DreamerV3 from a 0.760 baseline by 2028, $P_0 = 0.70$), (T2) explicit 3D/4D Gaussian-splat spatial world memory (`WM-P03`), (T3) interactive world simulators and VLA closed-loop robotics (`WM-P04`, `WM-P05`), (T4) physical-consistency auditing and differentiable-physics hybrids (`WM-P06`, `WM-P07`), and (T5) scientific world models as hypothesis sandboxes (`WM-P08`). An open scoring script (`scripts/score_forecasts.py`) logs live annual Brier scores and convergence residuals $\Delta(t)$ to an append-only ledger through 2030.

---

## Discussion

### Resolving granularity, synonymy, and Goodhart gaming in an open knowledge commons

Building a global human thought lineage graph raises three foundational objections: where to stop splitting leaf ideas, how to prevent identical concepts expressed in different jargon from fragmenting into disconnected nodes, and how to prevent contributors from gaming credit metrics. Our open architecture (**TRIZa Ingenuity Commons, TIC; Chinese: 倕思薪火**) resolves all three through three structural mechanisms documented alongside our public repository:

1. **Level-of-Detail (LOD) resolution strata (`Z0`–`Z3`)**: Like cartographic map tiles, paradigms (`Z0`), domain hubs (`Z1`), standard methods (`Z2`), and specialized doctoral/leaf contributions (`Z3`) coexist without forcing every specialized paper onto the global top-level canvas; nodes promote across tiers only via verified downstream reuse.
2. **Controlled-signature Snap-Rounding and Append-Only Union-Find quotient graphs**: Analogous to snap-rounding in computational geometry, each idea node is mapped to a normalized functional signature (`Subject–Action–Object–Constraint`). Synonymous expressions never overwrite history; instead, peer-reviewed Pull Requests append immutable `node_alias_merge` equivalence records whose transitive closure defines the live quotient graph.
3. **Dual-timestamp chronology and Goodhart resistance**: Separating formal print/issue year (`published_year`, e.g., Crossref `published-print`) from earliest public priority (`first_public_year`, e.g., arXiv or IEEE Early Access) prevents false backward-time errors while preserving exact bibliographic display. Keeping $R(t)$ and $F(t_0, H)$ strictly non-additive, restricting `E1-t` credit to externally witnessed open-access full text (such as arXiv/ar5iv, PMC, and institutional repositories rather than unlicensed shadow libraries), and requiring Commit-Now-Reveal-Later hashes for unpublished work prevent retroactive credit inflation.

### Relationship to companion work and limitations

This study intentionally separates macroscopic knowledge dynamics from the micro-level provenance verification protocols examined in our companion paper (*TRIZa / Byline*), sharing only the foundational distinction between coarse metadata (`E0`) and witnessed full-text provenance (`E1-t`). Several limitations remain. First, our historical backtest relies on OpenAlex citation counts as a macroscopic proxy for $R(t)$ because full-text E1-t auditing currently covers 42 open-access papers rather than all 1,453 backtest works; scaling E1-t across PMC and ACL Anthology is ongoing. Second, our causal precursor model identifies papers with high breakout probability (5.87-fold top-decile lift), yet cannot deterministically forecast exogenous hardware breakthroughs. Third, our sealed 2026–2030 World Models forecast registry will yield final Brier calibration only as each horizon closes between 2027 and 2030.

---

## Methods

### Rolling-origin dataset and causal forecasting (P0 & P2)
All works were retrieved via the public OpenAlex Polite Pool API (`mailto` header, zero scraping of closed repositories). Each domain bucket (`AI & World Models`, `Cybersecurity`, `Physics`) was balanced to ~485 eligible pre-2019 works by combining Atlas seeds with deterministic OpenAlex stratified samples (`cited_by_count:>300` and `cited_by_count:30-300&sample=N&seed=20261225`). At each origin $t_0 \in \{2016, 2018, 2020\}$, papers published after $t_0 - 2$ or with fewer than 5 cumulative citations by $t_0$ were excluded. The damped-growth forecast computes $v_0 = 0.6 c(t_0) + 0.4 c(t_0-1)$, clamped acceleration $g = \text{clip}(0.45 [c(t_0)-c(t_0-2)] / \max(4, \frac{c(t_0-1)+c(t_0-2)}{2}), -0.25, 0.35)$, and $F(t_0, t_0+5) = \sum_{k=1}^{5} v_0 (1 + g \cdot 0.75^k)^k$. Regime jumps are defined as $R(t_0+5) > 2F$ and $R(t_0+5) \ge 100$. Temporal out-of-sample evaluation trained an L2-regularized logistic classifier on standardized features strictly from $t_0 \in \{2016, 2018\}$ and evaluated ROC-AUC, PR-AUC, Brier score, and 2,000-replicate paired bootstrap confidence intervals on unseen $t_0 = 2020$ ($H = 2025$).

### Full-text ar5iv E1-t auditing (P1)
Target papers in the Atlas with $\ge 2$ incoming edges and an open-access arXiv identifier were fetched from `ar5iv.labs.arxiv.org/html/<id>` (fallback `arxiv.org/html/<id>`). LaTeXML bibliography items (`ltx_bibitem`) were matched to Atlas predecessor nodes via normalized title-token overlap, author surname, and publication year. Exact anchor citations (`href="...#<bib_id>"`) were tabulated per document section prior to the References heading, weighted by section class ($3\times$ core methods/experiments, $2\times$ background, $1\times$ intro/related work) plus $+1\times$ per mention containing substantive dependency verbs, and normalized across located predecessors per target paper. Unmatched predecessors were logged explicitly as `R1_unlocated_in_preprint`.

### Reproducibility and Data Availability
All code, raw JSON snapshots, verification scripts (`scripts/verify_pr.py`, `scripts/score_forecasts.py`), Append-Only amendments, and vector figures (`docs/fig_cish_p0_p1_p2.svg`) are publicly archived under Apache-2.0 and CC BY-SA 4.0 licenses as part of **TRIZa Ingenuity Commons (TIC)** at `https://github.com/TRIZa-cn/ingenuity-commons-seed`, alongside our local offline CLI tools (`triza-byline`, `triza-paper-audit` v1.0.1, and platform packages at `https://triza.cn/app/#downloads`) and live interactive explorer `https://triza-cn.github.io/ingenuity-commons-seed/`.

---

## References (Selected Core Anchors)
1. Ke, Q., Ferrara, E., Radicchi, F. & Flammini, A. Defining and identifying Sleeping Beauties in science. *Proc. Natl Acad. Sci. USA* **112**, 7426–7431 (2015).
2. Fortunato, S. et al. Science of science. *Science* **359**, eaao0185 (2018).
3. Strathern, M. 'Improving ratings': audit in the British University system. *Eur. Rev.* **5**, 305–321 (1997).
4. Wang, D., Song, C. & Barabási, A.-L. Quantifying long-term scientific impact. *Science* **342**, 127–132 (2013).
5. Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. Atypical combinations and scientific impact. *Science* **342**, 468–472 (2013).
6. Liu, W., Huang, Y., Ning, A. & Wang, K. Towards a verifiable lineage map of science, standards and human–AI collaboration. *Companion Preprint* (2026).
