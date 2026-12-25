# Convergence, Regime Jumps, and Burst-Phase Hollow Citations in Evolving Human Knowledge Graphs

**Wenyin Liu$^{1,2*}$, Yiheng Huang$^{1,2}$, Anqi Ning$^{1,2}$, Kai Wang$^{3*}$**

$^1$Beijing University of Posts and Telecommunications, Beijing, China. $^2$Zhongguancun Laboratory, Beijing, China. $^3$Beijing Denglu Technology Ltd, Beijing, China.  
$^*$Co-corresponding authors: Wenyin Liu (`liuwy@zgclab.edu.cn`); Kai Wang (`kaiwen@denglu.net.cn`).

---

## Abstract

Scientific evaluation relies heavily on static citation counts, yet single-number metrics conflate steady incremental accumulation with delayed paradigm breakouts and hide whether a citing study actually depended on the cited method. Here we formulate and test the Contribution Impact Stabilization and Jump Hypothesis (CISH), which separates realized downstream impact $R(t)$ from time-bounded prospective expectations $F(t_0, H)$ inside an append-only, multi-resolution knowledge graph (TRIZ$^a$ Ingenuity Commons, TIC). In a ten-year causal rolling-origin backtest of 1,453 papers across artificial intelligence and world models, cybersecurity, and physics ($N = 3,484$ five-year forecast horizons), 82.2% of trajectories converged within a factor of two of pre-origin forecasts ($\text{Spearman }\rho = 0.957$), whereas 7.8% (271 observations) underwent sharp regime jumps exceeding twice predicted impact. Jump prevalence varied sharply by discipline: 16.2% in AI and world models versus 5.5% in cybersecurity (2.95-fold) and 2.5% in physics (6.48-fold). Strictly causal pre-origin acceleration and cross-domain graph bridging predicted unseen 2020–2025 jumps out of sample, raising ROC-AUC from 0.847 to 0.922 ($\Delta = +0.075$, bootstrap $p = 0.0005$), doubling PR-AUC from 0.275 to 0.590, reducing Brier score by 28.3% (0.0463 to 0.0332), and retaining ROC-AUC of 0.851 among mature sleeping-beauty papers aged seven years or older ($n = 1,763$). Auditing legal open-access full text across 60 landmark papers (424 incoming citation edges; 418 located, 98.6% bibliography-location recall) via ar5iv further showed that 59.1% of top-cited incoming links appear only in introductions or related work with zero methodological reliance, causing metadata priors to misidentify the top substantive predecessor in 68.3% of papers (41 of 60). Crucially, hollow citations inflated sharply during field bursts: 66.7% among 2023–2026 burst-phase papers versus 51.9% among pre-2023 works ($Z = 3.076$, $p = 0.0021$), and 65.6% in World Models versus 48.8% in non-World-Model papers ($p = 0.00064$). Independent archival survival analyses of 75,295 CRAN package-years and 249 IETF RFC surge events corroborate non-uniform structural persistence. Finally, we register a cryptographically sealed 2026–2030 prospective forecast benchmark for World Models (SHA-256 `60c496aa...`) to enable bias-free longitudinal scoring.

---

## Introduction

Evaluating the intellectual value of a scientific contribution is fundamentally a temporal inference problem. Some papers accumulate steady citations immediately and decay predictably along universal citation curves [1], whereas others remain dormant for years as "sleeping beauties" before an adjacent community supplies missing hardware, datasets, or formalisms that trigger delayed explosive adoption [2, 3, 28]. Conventional bibliometric evaluation compresses these distinct dynamical regimes into a single scalar citation total, producing two well-documented distortions.

First, scalar impact metrics invite Goodhart's Law [4, 5]: once raw citation counts govern grant allocation, career advancement, and automated AI-agent reward loops, participants optimize for surface visibility rather than verifiable methodological reuse. Second, flat citation links treat a passing framing reference in an introduction identically to an indispensable mathematical derivation, algorithm, or benchmark dependency [6, 7]. In a companion manuscript (*TRIZ$^a$ / Byline*) [8], we examine the micro-level verification consequences of flat reference lists in retracted clinical systematic reviews, software security advisories, and isolated language-model audits. Here, we ask a distinct macroscopic science-of-science question: how do realized influence and prior expectations co-evolve across scientific domains over decade timescales, do delayed regime jumps emit observable causal precursors before breakout, how severely do framing-only "hollow citations" distort automated lineage graphs during rapid field booms, and what open governance architecture can sustain a trustworthy human thought-lineage commons at global scale?

To formalize this problem, we introduce the **Contribution Impact Stabilization and Jump Hypothesis (CISH)**. Rather than collapsing retrospective credit and prospective promise into one mutable score, CISH enforces a strict two-dimensional separation that is never summed:
1. **Realized impact $R(t)$**: contribution value verified retrospectively from observable downstream reliance and credit backpropagation up to time $t$.
2. **Horizon-bounded prospective expectation $F(t_0, H)$**: a time-stamped expectation formed strictly from information available at origin $t_0$ for a specified future horizon $H > t_0$.

Under CISH, most knowledge contributions follow a stabilization trajectory in which the convergence residual $\Delta(t) = |R(t) - F(t_0, H)|$ narrows predictably, punctuated by heavy-tailed **regime jumps** ($R > 2F$) when cross-field recombination or architectural convergence unlocks latent utility. Separating $R(t)$ from $F(t_0, H)$ prevents speculative optimism from inflating realized credit and prevents hindsight from rewriting earlier predictions.

---

## Results

### 1. Ten-year cross-domain rolling backtest reveals stabilization and heavy-tailed regime jumps (P0)

To evaluate CISH without hindsight leakage or celebrity-only selection bias, we assembled a balanced longitudinal cohort of **1,453 unique papers** spanning three contrasting scientific ecosystems via the OpenAlex Polite Pool API [9]: **AI & World Models** (482 papers), **Cybersecurity** (484 papers), and **Physics** (487 papers). Within each domain, curated atlas seeds were combined with a deterministic stratified OpenAlex sample drawn equally from high-impact works ($>300$ citations) and mid-impact works ($30$–$300$ citations, fixed random seed `20261225`) published between 2008 and 2019. At three historical forecast origins ($t_0 \in \{2016, 2018, 2020\}$), we generated a strictly causal damped-growth five-year forecast $F(t_0, t_0+5)$ using solely citation counts accrued at or before $t_0$, and evaluated it against realized five-year forward citations $R(t_0+5)$ in 2021, 2023, and 2025 ($N = 3,484$ paper-origin observations; **Fig. 1a,b** and **Table 1**).

Across all 3,484 observations, causal five-year forecasts tracked realized downstream impact with high rank consistency ($\text{Spearman }\rho = 0.9571$, median $R/F = 0.984$, median $|\log_{10}(R/F)| = 0.1331$), and **82.2%** of trajectories stabilized inside the $[0.5F, 2.0F]$ convergence corridor. Yet **7.8% (271 of 3,484)** experienced sharp regime jumps ($R > 2.0F$ and $R \ge 100$ forward citations), while 10.0% decayed below $0.5F$.

**Table 1 | Cross-domain ten-year causal rolling-origin backtest ($t_0 \in \{2016, 2018, 2020\}$, horizon $H = t_0 + 5$).**

| Scientific Domain | Observations ($n$) | Unique Papers | Spearman $\rho(F, R)$ | Median $R/F$ | Median $|\log_{10}(R/F)|$ | Converged $[0.5F, 2F]$ | **Regime Jump ($R > 2F, R \ge 100$)** | Decayed ($<0.5F$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **AI & World Models** | 1,100 | 482 | 0.9442 | 1.097 | 0.1483 | 76.8% | **16.2% (178)** | 7.0% |
| **Cybersecurity** | 1,135 | 484 | 0.9605 | 0.965 | 0.1303 | 87.2% | **5.5% (62)** | 7.3% |
| **Physics** | 1,249 | 487 | 0.9334 | 0.918 | 0.1268 | 82.4% | **2.5% (31)** | 15.1% |
| **Overall** | **3,484** | **1,453** | **0.9571** | **0.984** | **0.1331** | **82.2%** | **7.8% (271)** | **10.0%** |

*Table 1 Note: Unique papers represent distinct OpenAlex works eligible for at least one origin ($t_0 \ge \text{year} + 2$, cumulative citations $\ge 5$); observations ($n$) count all eligible `(paper, t_0)` pairs across the three origins. Regime Jump requires both relative breakout ($R > 2F$) and absolute scale ($R \ge 100$) to avoid small-denominator artifacts.*

Disciplinary phase structure diverged starkly (**Fig. 1b**). In AI and World Models, 16.2% of five-year horizons broke above twice their pre-origin forecast, **6.48 times the jump rate in Physics (2.5%)** and **2.95 times the jump rate in Cybersecurity (5.5%)**. Physics showed the largest post-peak decay share (15.1%), while Cybersecurity exhibited the tightest stabilization (87.2%). The top realized jumps recovered textbook delayed catalysts across fields: *Gaussian Error Linear Units (GELUs)* [25] (2016; $F = 35.6 \to R = 3,676$, **103.1-fold** jump in 2018–2023), Sohl-Dickstein et al.'s *Deep Unsupervised Learning using Nonequilibrium Thermodynamics* [26] (2015; $F = 92.4 \to R = 8,006$, **86.6-fold** jump in 2020–2025 as diffusion models matured), *Conditional Generative Adversarial Nets* (42.6-fold), Farhi et al.'s *Quantum Approximate Optimization Algorithm (QAOA)* [27] in Physics (38.2-fold), and *Adam* (32.1-fold).

### 2. Causal pre-origin precursors predict regime jumps out of sample (P2)

We next tested whether delayed regime jumps emit measurable warning signals 1–5 years before breakout using strictly pre-$t_0$ observables across all 3,484 observations (base jump rate 7.78%). Every dynamic citation-momentum feature separated upcoming jumps strongly in 2,000-trial permutation tests (all $p = 0.0005$): two-year pre-origin acceleration $c(t_0)/c(t_0-2)$ achieved $\text{ROC-AUC} = 0.8891$ ($\text{PR-AUC} = 0.4662$; median jump acceleration $6.50\times$ versus $1.20\times$ for non-jumps), one-year acceleration $c(t_0)/c(t_0-1)$ achieved $\text{ROC-AUC} = 0.8659$, and momentum freshness $[c(t_0)+c(t_0-1)]/\text{Cum}(t_0)$ achieved $\text{ROC-AUC} = 0.8648$. A composite causal precursor score flagged the top decile at $t_0$ with a **45.7% realized jump rate (159 of 348)**, delivering a **5.87-fold lift** above baseline. As an informative negative control, static OpenAlex topic diversity (entropy) carried zero predictive power ($\text{ROC-AUC} = 0.4512$, $p = 0.9975$), whereas dynamic cross-domain bridging ratio in the citation graph was significantly above chance ($\text{ROC-AUC} = 0.5547$, $p = 0.0005$).

Because recently published papers naturally display higher growth rates, we ran three strict confounder controls (**Fig. 1c**):
1. **Paper-age stratification**: Precursor discrimination persisted across every age stratum, including young works (age 2–3 years, $n = 766$, YoY $\text{AUC} = 0.8553$), mid-age works (age 4–6 years, $n = 955$, two-year acceleration $\text{AUC} = 0.8998$), and **mature sleeping-beauty papers aged 7 years or older ($n = 1,763$, jump rate 2.8%)**, where momentum freshness achieved **$\text{ROC-AUC} = 0.8507$** and two-year acceleration achieved **$\text{ROC-AUC} = 0.8067$**.
2. **Within-domain stability**: Two-year acceleration exceeded 0.85 independently inside all three fields: **0.8962** in AI & World Models, **0.8539** in Cybersecurity, and **0.8519** in Physics.
3. **Strict temporal out-of-sample validation**: Training a regularized logistic model strictly on historical origins $t_0 \in \{2016, 2018\}$ and predicting completely unseen 2020–2025 jumps, adding causal precursors to an Age + Domain + Cumulative-Citations baseline raised out-of-sample **ROC-AUC from 0.8467 to 0.9220** ($\Delta\text{AUC} = +0.0753$, 95% paired bootstrap CI $[+0.0480, +0.1050]$, $p = 0.0005$), more than doubled **PR-AUC from 0.2754 to 0.5904 (+114.4%)**, and lowered **Brier score by 28.3%** (0.0463 to 0.0332).

### 3. Full-text E1-t auditing exposes burst-phase hollow-citation inflation (P1)

Metadata citation counts cannot reveal whether a downstream work actually depended on a cited predecessor's method [6, 7]. Inside our live open knowledge graph (**TRIZ$^a$ Ingenuity Commons, TIC**, expanded over 62 automated bidirectional OpenAlex rounds to 1,096 nodes and 1,582 edges), we audited **60 open-access landmark papers** spanning World Models, AI, and Cybersecurity (including *V-JEPA 2*, *NVIDIA Cosmos* [20], *Dreamer*, *DreamerV2*, *DreamerV3* [17], *MuZero* [14], *Genie* [18], *UniSim* [21], *GameNGen* [22], *DIAMOND* [23], *TD-MPC2* [24], *OccWorld*, *AETHER*, *OpenVLA*, *$\pi_0$*, *$\pi_{0.5}$*, *CLIP*, *BERT*, *GPT-3*, *ViT*, *RAG*, *Spectre*, *Carlini & Wagner*, and *ET-BERT*) using legal public LaTeXML full text from ar5iv [10] (**Fig. 1d** and **Table 2**).

Across **424 incoming top-cited predecessor edges**, our deterministic parser achieved **98.6% bibliography-location recall (418 of 424)** while honestly abstaining (`R1_unlocated_in_preprint`) on 6 edges absent from the arXiv preprint. Weighting every in-text anchor citation by document section role (Methods, Architecture, Attack, or Experiments = $3\times$; Background = $2\times$; Introduction or Related Work = $1\times$, plus $+1\times$ for explicit dependency verbs) yielded full-text verified contribution shares (`E1-t`) that diverged sharply from metadata-based priors (`E0`):
- **Low metadata concordance**: E0 priors correlated only modestly with E1-t verified shares ($\text{Spearman }\rho = 0.4677$, $\text{Pearson }r = 0.4631$, MAE = **8.25 percentage points**).
- **Primary-predecessor misidentification**: E0 agreed with E1-t on the #1 substantive predecessor in only **19 of 60 papers (31.7%)**, misidentifying the true primary methodological ancestor in **68.3%** of audited works.
- **Widespread hollow citations and burst-phase inflation**: Overall, **59.1% (247 of 418)** of located top-cited incoming links were **hollow / framing-only citations** appearing exclusively in introductions, related work, or bibliographies with zero mentions in method or experiment sections, whereas only **38.8% (162 of 418)** represented core methodological dependencies. Splitting the 418 audited edges chronologically and topically revealed a pronounced **Burst-Phase Hollow-Citation Inflation** effect (**Table 2**): **2023–2026 burst-phase papers exhibited 66.7% hollow citations (136 of 204)** versus **51.9% (111 of 214) among pre-2023 works** (+14.8 percentage points, two-proportion $Z = 3.076$, two-sided $p = 0.0021$). Comparing domains directly, **World Models papers showed 65.6% hollow citations (168 of 256)** versus **48.8% (79 of 162) in non-World-Model papers** (+16.8 percentage points, $p = 0.00064$). All 411 newly audited edge upgrades were appended non-destructively to the public Atlas (`atlas/amendments/e1t_batch_audit_20261225.jsonl`).

**Table 2 | Full-text E1-t ar5iv citation audit across 60 landmark papers (418 located edges) and Burst-Phase Hollowness test.**

| Audit Stratum | Located Edges ($n$) | Hollow / Intro-Only Edges | **Hollow Citation Rate** | Comparison & Two-Sided Test |
| :--- | :---: | :---: | :---: | :--- |
| **All Audited Papers (60 works)** | 418 | 247 | **59.1%** | Core method dep.: 38.8%; E0 Top-1 agree: 31.7% (19/60) |
| **Burst-Phase Works (2023–2026)** | 204 | 136 | **66.7%** | vs Pre-2023: **+14.8 pp** ($Z = 3.076$, **$p = 0.0021$**) |
| **Pre-2023 Works ($\le 2022$)** | 214 | 111 | **51.9%** | Baseline steady-state / classic works |
| **World Models Subfield** | 256 | 168 | **65.6%** | vs Non-WM: **+16.8 pp** (**$p = 0.00064$**) |
| **Non-World-Model Works (AI / Cyber)** | 162 | 79 | **48.8%** | General AI & Cybersecurity benchmarks |

*Table 2 Note: Because the 60 audited targets are high-impact open-access arXiv papers parseable via ar5iv, these rates estimate hollow-citation prevalence inside landmark open-access literature rather than an unweighted global average across closed-access journals.*

### 4. Independent corroboration in software and standards ecosystems (CRAN & IETF)

To check whether non-uniform persistence and structural-support sensitivity extend beyond academic citations, we audited two non-bibliometric public dependency ecosystems (archived in our companion experimental bundle `Exp-CISH-2` and `Exp-CISH-3`):
- **CRAN decade package survival (2017–2026, 75,295 package-years)**: Packages exposed to an archived upstream dependency ($n = 1,130$ package-years) faced a 1-year downstream archival rate of **56.37% (637/1,130)** versus **10.15% (7,527/74,165)** in unexposed controls ($\text{RR} = 5.554$, $Z = 49.60$, $p < 10^{-300}$) and a 3-year rate of **60.35%** versus **20.63%** ($\text{RR} = 2.926$). Within exposed packages, losing all intact dependencies ($S = 0$) raised 3-year archival to **87.93% (51/58)** versus **58.86% (631/1,072)** ($p = 1.04 \times 10^{-5}$), widening among mature packages ($\ge 3$ years tenure: **93.18%** vs **60.86%**, $p = 1.68 \times 10^{-5}$). Excluding concurrent same-year co-archivals (`Exp-CISH-3` strict survival), $S = 0$ survivors still archived within 3 years at **46.15% (6/13)** versus **11.80% (59/500)** ($\text{RR} = 3.911$, $p = 0.00024$).
- **IETF RFC distributed versus burst surges (`Exp-CISH-3 H2`)**: Across 249 RFC surge node-years, multi-month distributed update surges sustained 3-year continuation at **48.65% (36/74)** versus **20.00% (35/175)** for single-month concentrated batches ($\text{RR} = 2.432$, $Z = 4.576$, $p = 4.74 \times 10^{-6}$).

We state an explicit scope boundary: archival package manifests and RFC metadata establish strong structural persistence correlations, whereas direct runtime functional-failure ground truth (`true_H1_functionality`) and independent protocol-adoption ground truth (`true_H2_independent_use`) remain unverified from archival manifests alone.

### 5. Cryptographically sealed 2026–2030 prospective testbed for World Models

Retrospective backtests cannot eliminate subtle researcher degrees of freedom. To test CISH prospectively, we targeted **World Models** [11–18], a fast-moving subfield whose OpenAlex annual title count surged 6.61-fold from 2025 (551 works) to 2026 (3,641 works), with works combining "world model" and "JEPA" [15, 16] rising 29.5-fold (19 to 560). On December 25, 2026 ($t_0$), we publicly committed an immutable, SHA-256-sealed registry (`atlas/forecasts/world_models_forecast_20261225.json`, SHA-256 `60c496aa2921810373b9293cace67d5a0d77b2629da94d87348fa3cb03052dce`) containing **eight machine-auditable 2027–2030 propositions (`WM-P01`–`WM-P08`)** across five TRIZ-derived trajectories:
- **(T1) Latent-predictive $\times$ pixel-diffusion convergence (`WM-P01`, `WM-P02`)**: testing whether 2027 `"world model" AND "JEPA"` works reach $\ge 1,120$ (`p0_probability = 0.75`) and whether combined I-JEPA + V-JEPA citations surpass DreamerV2 + DreamerV3 from a `0.760` baseline by end of 2028 (`p0_probability = 0.70`).
- **(T2) Explicit 3D/4D persistent world memory (`WM-P03`)**: testing 2027–2028 `"world model" AND "gaussian splatting"` volume ($\ge 350$ vs 67 in 2026).
- **(T3) Interactive world simulators & VLA closed-loop robotics (`WM-P04`, `WM-P05`)**: testing combined citations of Genie + GameNGen + UniSim + NVIDIA Cosmos ($\ge 12,000$ vs 4,477 baseline) and 2027–2028 `"world model" AND "vision-language-action"` output ($\ge 1,500$ vs 330).
- **(T4) Physics-consistency auditing & differentiable-physics hybrids (`WM-P06`, `WM-P07`)**: testing 2027–2029 `"physical consistency"` ($\ge 450$ vs 54) and `"differentiable physics"` ($\ge 120$ vs 7).
- **(T5) Scientific world models (`WM-P08`)**: testing 2027–2030 `"scientific discovery"` intersections ($\ge 600$ vs 52).

An open scorer (`scripts/score_forecasts.py`) verifies the registry SHA-256 and appends annual Brier scores and CISH convergence residuals $\Delta(t)$ to `atlas/forecasts/scoring_log.jsonl` through 2030.

---

## Discussion

### Relation to prior science-of-science literature and alternative explanations

Our findings extend universal citation-dynamics models [1, 3] and sleeping-beauty identification [2] in three directions. First, while Wang et al. [1] demonstrated that individual papers collapse onto a rescaled log-normal curve once fitness and immediacy parameters are fitted retrospectively, our rolling-origin test quantifies how often strictly *causal* pre-origin forecasts break down (7.8% overall, 16.2% in AI) and shows that pre-breakout acceleration plus cross-domain bridging predicts those jumps out of sample ($\text{ROC-AUC} = 0.922$). Second, an important alternative explanation for the 6.48-fold AI-versus-Physics jump gap is disciplinary differences in publication volume growth and citation half-life. Yet our age-stratified ($\ge 7$ years, $\text{AUC} = 0.851$) and within-domain checks (Physics $\text{AUC} = 0.852$, Cybersecurity $\text{AUC} = 0.854$, AI $\text{AUC} = 0.896$) confirm that precursor predictability is not an artifact of field-level volume inflation alone. Third, our discovery of **Burst-Phase Hollow-Citation Inflation** (+14.8 pp in 2023–2026, $p = 0.0021$; +16.8 pp in World Models, $p = 0.00064$) explains a paradox observed by Uzzi et al. [19] and Fortunato et al. [3]: during rapid conceptual booms, ceremonial citation to marquee papers grows faster than genuine methodological borrowing, degrading raw citation graphs exactly when funders and researchers rely on them most.

### Open-commons architecture: granularity, synonymy, and Goodhart resistance

Constructing a public global thought-lineage graph (**TRIZ$^a$ Ingenuity Commons, TIC**) requires addressing three structural challenges:
1. **Level-of-Detail (LOD) resolution strata (`Z0`–`Z3`)**: Paradigms (`Z0`), domain hubs (`Z1`), standard methods (`Z2`), and specialized leaf contributions (`Z3`) coexist cleanly without cluttering top-level views; leaf contributions promote only via verified downstream reliance.
2. **Controlled-signature Snap-Rounding & Append-Only Union-Find quotient graphs**: To prevent synonymous ideas from fragmenting into disconnected nodes without rewriting history, canonical functional signatures (`Subject–Action–Object–Constraint`) map near-duplicate concepts into immutable `node_alias_merge` PR events whose transitive closure forms the live quotient graph.
3. **Dual timestamps, legal provenance, and Goodhart defense**: Separating formal print year (`published_year`) from earliest public priority (`first_public_year`) prevents false backward-time errors on arXiv/Early-Access works. Keeping $R(t)$ and $F(t_0, H)$ strictly non-additive, restricting `E1-t` audits strictly to legal open-access full text (arXiv/ar5iv, PMC, institutional repositories, never unlicensed shadow libraries), and supporting Commit-Now-Reveal-Later SHA-256 placeholders protect both copyright compliance and unpublished researcher priority.

### Limitations

Four limitations bound our conclusions. First, our 1,453-paper rolling backtest uses OpenAlex citations as a macroscopic proxy for $R(t)$ because full-text E1-t auditing currently covers 60 open-access papers rather than all 1,453 works; scaling E1-t across PMC and ACL Anthology is ongoing to close the statistical loop between E1-t and $R(t)$. Second, our 60-paper ar5iv cohort reflects high-impact open-access preprints rather than closed-access journals. Third, as noted above, CRAN and RFC archival analyses verify structural exposure correlations rather than runtime failure or independent deployment ground truth. Fourth, our sealed 2026–2030 World Models forecast registry will yield final prospective Brier calibration only as horizons close in 2027–2030.

---

## Methods

### Observational study design and sample-size determination
This study performs secondary observational analyses of public scholarly metadata, open-access full text, and public software/standards archives; no human subjects, randomization, or blinding of human participants were involved. Sample sizes were determined by pre-specified stratified sampling rules documented in our repository: ~500 eligible 2008–2019 works per domain in P0 (50% high-impact $>300$ citations, 50% deterministic OpenAlex random sample `cited_by_count:30-300&sample=N&seed=20261225`), all arXiv-anchored Atlas works with $\ge 2$ incoming edges parseable by ar5iv in P1 (60 papers, 424 edges), and full 10-year archival snapshots in CRAN (`75,295` package-years) and IETF (`249` surge node-years).

### Causal rolling-origin forecasting and out-of-sample precursor modeling (P0 & P2)
At each origin $t_0 \in \{2016, 2018, 2020\}$, works published after $t_0 - 2$ or accruing $< 5$ cumulative citations by $t_0$ were excluded. Using strictly citations $\le t_0$, baseline velocity $v_0 = 0.6 c(t_0) + 0.4 c(t_0-1)$, clamped acceleration $g = \text{clip}(0.45[c(t_0)-c(t_0-2)]/\max(4, [c(t_0-1)+c(t_0-2)]/2), -0.25, 0.35)$, and five-year damped forecast $F(t_0, t_0+5) = \sum_{k=1}^{5} v_0 (1 + g \cdot 0.75^k)^k$ were computed. Regime jumps were defined by $R(t_0+5) > 2F$ and $R(t_0+5) \ge 100$. Temporal out-of-sample evaluation fitted an L2-regularized logistic classifier strictly on standardized features from $t_0 \in \{2016, 2018\}$ and evaluated ROC-AUC, PR-AUC, Brier score, and 2,000-replicate paired bootstrap 95% confidence intervals on completely unseen $t_0 = 2020$ ($H = 2025$).

### Full-text ar5iv E1-t auditing and Burst-Phase Hollowness test (P1)
Public HTML from `ar5iv.labs.arxiv.org/html/<id>` (fallback `arxiv.org/html/<id>`) was parsed deterministically to extract LaTeXML bibliography items (`ltx_bibitem`) and pre-References sections. Atlas predecessor nodes were matched by normalized title tokens, author surnames, and year. Exact anchor citations (`href="...#<bib_id>"`) were weighted by section role ($3\times$ core method/experiment, $2\times$ background, $1\times$ intro/related work) plus $+1\times$ for substantive dependency verbs, and normalized across located predecessors per target. Predecessors cited exclusively outside core/background sections were classified as hollow citations and tested across strata using two-sided two-proportion $Z$-tests.

---

## Figure Legends

- **Fig. 1 | Cross-domain CISH knowledge dynamics, causal regime-jump precursors, and full-text E1-t citation auditing.** **a**, Log-log comparison of strictly causal five-year forecasts $F(t_0, H)$ against realized citations $R(H)$ across $N = 3,484$ rolling-origin observations ($1,453$ unique papers in AI & World Models, Cybersecurity, and Physics; $\text{Spearman }\rho = 0.957$, 82.2% inside the shaded $[0.5F, 2F]$ convergence corridor, 7.8% regime jumps with iconic delayed breakouts annotated). **b**, Disciplinary phase split showing AI & World Models jumping 6.48$\times$ more often than Physics (16.2% vs 2.5%) and 2.95$\times$ more often than Cybersecurity (5.5%). **c**, Pre-$t_0$ causal regime-jump prediction ROC-AUC across strict temporal out-of-sample validation (`2020->2025`: baseline 0.847 vs +causal precursors 0.922, $\Delta = +0.075$, $p = 0.0005$; PR-AUC 0.275 to 0.590; Brier $-28.3\%$) and age strata including mature sleeping beauties ($\ge 7$ years, $n = 1,763$, $\text{AUC} = 0.851$). **d**, Full-text ar5iv E1-t audit across 60 landmark papers (418 located edges), contrasting metadata E0 priors against verified E1-t shares ($\rho = 0.468$, Top-1 agreement 31.7%) and highlighting Burst-Phase Hollow-Citation Inflation (2023–2026: 66.7% vs pre-2023: 51.9%, $p = 0.0021$; World Models: 65.6% vs non-WM: 48.8%, $p = 0.00064$).

---

## Ethics, Authorship, Data & Code Availability

- **Ethics Statement**: This study analyzes exclusively publicly available scholarly metadata (OpenAlex, Crossref), legal open-access preprints (arXiv/ar5iv), and public software/standards archives (CRAN, IETF). No human-subjects interventions, personal private data, or unlicensed shadow-library texts were collected or used.
- **Funding & Acknowledgements**: This work was supported by the National Key Research and Development Program of China (Grant No. 2026YFE0234700). We thank the open scholarly indexing, ar5iv, Europe PMC, CRAN, and IETF communities for maintaining public archival infrastructure.
- **Author Contributions (CRediT)**: W.L. (conceptualization, methodology, supervision, writing: original draft and review); K.W. (platform architecture, TRIZ$^a$Net/TIC operations, review and editing); Y.H. and A.N. (empirical validation, lineage explorer review, manuscript auditing). Non-author AI execution and independent forensic audit agents assisted with script execution and independent numerical cross-checking under full human PI accountability.
- **Competing Interests**: K.W. is COO of Beijing Denglu Technology Ltd, which operates the open collaboration platform `triza.cn`. All TIC code and public atlas data are released under non-proprietary Apache-2.0 and CC BY-SA 4.0 licenses.
- **Data Availability**: All raw longitudinal JSON datasets (`experiments/cish_p0_p1_p2/*.json`), Append-Only E1-t amendments (`atlas/amendments/e1t_batch_audit_20261225.jsonl`), and the sealed 2026–2030 World Models forecast registry (`atlas/forecasts/world_models_forecast_20261225.json`) are publicly archived under CC BY-SA 4.0 at `https://github.com/TRIZa-cn/ingenuity-commons-seed` and live interactive browser `https://triza-cn.github.io/ingenuity-commons-seed/`.
- **Code Availability**: All deterministic analysis, auditing, and figure-generation scripts are openly available under Apache-2.0 at `https://github.com/TRIZa-cn/ingenuity-commons-seed` (`experiments/cish_p0_rolling_backtest.py`, `experiments/cish_p1_ar5iv_e1t_batch.py`, `experiments/cish_p1_incremental_burst_hollowness.py`, `experiments/cish_p2_age_controlled.py`, `experiments/plot_cish_figure.py`, `scripts/verify_pr.py`, and `scripts/score_forecasts.py`), alongside companion offline CLI tools `triza-byline` (`https://github.com/TRIZa-cn/triza-byline`), `triza-paper-audit` v1.0.1 (`https://github.com/TRIZa-cn/triza-paper-audit`), and packaged downloads at `https://triza.cn/app/#downloads`.

---

## References

1. Wang, D., Song, C. & Barabási, A.-L. Quantifying long-term scientific impact. *Science* **342**, 127–132 (2013).
2. Ke, Q., Ferrara, E., Radicchi, F. & Flammini, A. Defining and identifying Sleeping Beauties in science. *Proc. Natl Acad. Sci. USA* **112**, 7426–7431 (2015).
3. Fortunato, S. et al. Science of science. *Science* **359**, eaao0185 (2018).
4. Goodhart, C. A. E. Problems of monetary management: the UK experience. In *Papers in Monetary Economics* (Reserve Bank of Australia, 1975).
5. Strathern, M. 'Improving ratings': audit in the British University system. *Eur. Rev.* **5**, 305–321 (1997).
6. Teufel, S., Siddharthan, A. & Tidhar, D. Automatic classification of citation function. In *Proc. EMNLP* 103–110 (2006).
7. Jurgens, D., Kumar, S., Hoover, R., McFarland, D. & Jurafsky, D. Measuring the evolution of a scientific field through citation frames. *Trans. Assoc. Comput. Linguist.* **6**, 391–406 (2018).
8. Liu, W., Huang, Y., Ning, A. & Wang, K. Towards a verifiable lineage map of science, standards and human–AI collaboration. *Companion Preprint* (2026; arXiv v1 ID to be linked upon posting).
9. Priem, J., Piwowar, H. & Orr, R. OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. *arXiv:2205.01833* (2022).
10. Ginev, D. ar5iv: HTML5 renderings of arXiv articles via LaTeXML. *SIGMathLing / arXiv Labs* (2022).
11. Sutton, R. S. Dyna, an integrated architecture for learning, planning, and reacting. *ACM SIGART Bull.* **2**, 160–163 (1991).
12. Friston, K. The free-energy principle: a unified brain theory? *Nat. Rev. Neurosci.* **11**, 127–138 (2010).
13. Ha, D. & Schmidhuber, J. Recurrent world models facilitate policy evolution. *Adv. Neural Inf. Process. Syst.* **31** (2018).
14. Schrittwieser, J. et al. Mastering Atari, Go, chess and shogi by planning with a learned model. *Nature* **588**, 604–609 (2020).
15. Assran, M. et al. Self-supervised learning from images with a joint-embedding predictive architecture. In *Proc. IEEE/CVF CVPR* 15619–15629 (2023).
16. Bardes, A. et al. Revisiting feature prediction for learning visual representations from video (V-JEPA). *arXiv:2404.08471* (2024).
17. Hafner, D., Pasukonis, J., Ba, J. & Lillicrap, T. Mastering diverse control tasks through world models. *Nature* **640**, 647–653 (2025).
18. Bruce, J. et al. Genie: Generative interactive environments. In *Proc. ICML* (2024).
19. Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. Atypical combinations and scientific impact. *Science* **342**, 468–472 (2013).
20. NVIDIA et al. Cosmos world foundation model platform for physical AI. *arXiv:2501.03575* (2025).
21. Yang, M. et al. Learning interactive real-world simulators (UniSim). In *Proc. ICLR* (2024).
22. Valevski, D. et al. Diffusion models are real-time game engines (GameNGen). *arXiv:2408.14837* (2024).
23. Alonso, E. et al. Diffusion for world modeling: visual details matter in Atari (DIAMOND). *Adv. Neural Inf. Process. Syst.* **37** (2024).
24. Hansen, N., Su, H. & Wang, X. TD-MPC2: Scalable, robust world models for continuous control. In *Proc. ICLR* (2024).
25. Hendrycks, D. & Gimpel, K. Gaussian error linear units (GELUs). *arXiv:1606.08415* (2016).
26. Sohl-Dickstein, J., Weiss, E., Maheswaranathan, N. & Ganguli, S. Deep unsupervised learning using nonequilibrium thermodynamics. In *Proc. ICML* 2256–2265 (2015).
27. Farhi, E., Goldstone, J. & Gutmann, S. A quantum approximate optimization algorithm. *arXiv:1411.4028* (2014).
28. van Raan, A. F. J. Sleeping Beauties in science. *Scientometrics* **59**, 467–472 (2004).
