# IMRaD+L：面向 AI 时代的「谱系原生科学出版框架」观点文规划与 CISH v2.2 伏笔定稿

> **目标体裁**：*Nature Comment*（~1,800–2,200 词，1–2 张概念图，≤20 篇文献）或 *Science Policy Forum*（~2,500 词）  
> **战略定位**：作为 `CISH v2.2`（实证发现静态引文图 70%+ 失灵的根源是制度化出版体例结构）的**直接制度解药篇**——先在 `CISH v2.2` Discussion 末段埋下 ~175 词伏笔锁定首发权，再独立成文冲击高影响力政策与出版改革栏目。

---

## 1. 核心论点（Elevator Pitch）

- **痛点**：现行 **IMRaD（Introduction, Methods, Results, and Discussion）** 体例是 20 世纪为人类线性阅读纸质期刊发明的格式。我们的跨生态实证（`667` 篇全文 / `4,900` 条边）证明，正是这种制度化散文体例把“背景门面引用”和“真实方法依赖”混在同一张平面参考文献表里，导致**同行评审也修不好超过七成的静态方法谱系误判**，并正在系统性误导新一代 AI Scientist / GraphRAG 工具。
- **破局**：推翻 IMRaD 不现实，靠事后 NLP 黑箱去猜论文引文意图治标不治本。正确解法是**双层解耦的「谱系原生出版（Lineage-Native Publishing, IMRaD+L）」**——保留人类可读的 IMRaD 叙事层，同时在投稿与出版源头强制附带一个轻量、确定性 CI 可校验的 **机器原生谱系层（`+L`）**。

---

## 2. `IMRaD+L` 精简三大机器原生核心模块（吸收 `#51` + `R394` 建议，编辑 3 分钟可读完）

| 模块 | 英文名称 | 解决的核心病灶 | 机器原生字段（JSON-LD / Parquet / JATS 扩展） |
| :--- | :--- | :--- | :--- |
| **L1** | **分型依赖与增量卡**<br>`Typed Dependency & Delta Card` | 合并原依赖清单与增量卡片，保留**同文多角色**，明确区分“尝试过的方法 vs 写入正文结果的选择”，消除 70% 背景噪声 | 每条文献标 1 个或多个角色（`background` / `method_adopted` / `baseline_compared` / `refuted_or_amended`）+ 结构化增量四元组 `[parent P, contradiction C -> delta Δ, verifiable metric M]` |
| **L2** | **可验证证据锚点**<br>`Witnessed / Executable Anchors (E1-t)` | 解决 R394 实证揭示的“双算法舍入同值无法判断采用哪一个”及“纸面可信、运行静默回归”问题 | 绑定代码 commit、容器/WASM 执行指纹（如 WebR）、具体结果选用指针（Result-Selection Pointer）与统计校验哈希，优先标注存在多候选来源的关键输出 |
| **L3** | **只增不改活体修订流**<br>`Append-Only Living Provenance` | 打破“论文一经发表即成死 PDF”的局限，防止撤稿或边界失效静默传播 | 挂靠于 DOI 的时间戳事件流：记录复现成功/失败、撤稿警报、边界修正与后续衍生连边，只增不删 |

### 首期实测试点计划（采纳 `R393/R394` + `#51` 共同建议）
- **规模**：先行 **30 篇真实论文试点（每篇抽取 2 条核心主张，共 60 条主张）**，允许同篇参考文献在不同主张下承担多个角色；
- **联合记录指标**：在严格相同时间预算下对比常规审读 vs `IMRaD+L`，联合记录 **正确识别率、误升格率、弃权率、以及作者填表与审稿人复核的真实分钟负担**（绝不单凭覆盖率上升即宣称省工时）。

### 最小可行 JSON-LD 示例（每篇论文仅增加 ~2–5 KB，作者 5 分钟可用工具自动半生成并人工确认）
```json
{
  "@context": "https://triza-cn.github.io/ingenuity-commons-seed/schema/imrad-l-v1.jsonld",
  "schema": "triza.imrad_l.manifest.v1",
  "work_doi": "10.xxxx/example.2026.001",
  "typed_dependencies": [
    {"ref": "10.1126/science.1237825", "role": "baseline_compared", "anchor": "Methods:Causal-WSB"},
    {"ref": "10.1126/science.aao0185", "role": "background", "anchor": "Intro:P1"}
  ],
  "delta_card": {
    "parent": "Static citation-graph lineage & single-corpus citation classifiers",
    "contradiction": "Institutional IMRaD prose inflates background citations while hiding Methods dependencies; catalog survival hides silent software regressions",
    "delta": "Cross-ecosystem E0-vs-E1-t full-text & executable WebR audit + causal damped baseline",
    "verifiable_metric": "Top-1 match 21.9%-23.3%; PMC-ar5iv +9.39 pp (P=2.53e-6)"
  },
  "witnessed_anchors": [{"type": "webr_script", "sha256": "...", "env": "webr-0.5.3/R-4.5.1"}],
  "living_provenance_uri": "https://triza-cn.github.io/ingenuity-commons-seed/atlas/machine_first/manifest.json"
}
```

---

## 3. 零阻力落地路线图（为什么期刊和学者愿意采用？）

1. **阶段 1（预印本插件先行，零修改期刊系统）**：提供开源插件（`triza-byline` / LaTeX `\cite[method]{...}` 宏包 / Word 插件），作者投稿 arXiv / bioRxiv 前 5 分钟生成 `imrad-l.json` 附在补充材料中——**作者立刻获益**：自动完成论文自检（防漏引/防数据笔误）并提升被 AI 检索与准确归因的概率。
2. **阶段 2（顶刊与资助机构试点）**：像 *Nature* 的 Reporting Summary 和 *CRediT* 作者贡献分类一样，由期刊在投稿系统增加一步“确认由工具预填的 4 类引用角色 + 1 张增量卡片”，审稿人瞬间看清真增量与真依赖，审稿负担反而下降。
3. **阶段 3（机器优先全网联机）**：Europe PMC / ar5iv / OpenAlex / TIC 节点自动收割 `+L` 清单并物化为全球 Parquet/CSR 机器优先图谱，真正实现“**人类写一次，AI 精准推理一百年**”。
4. **终局跃迁（Node-as-Publication｜节点即发表）**：当机器优先的活体思想谱系全图（TIC）具备充分公信力、防篡改 DNS 联邦安全与 Byline+ORCID 学术信用背书后，**TIC 本身即成为超越传统 PDF 的“活体大学术期刊”**——研究者无需再为了证明学术地位而撰写冗长的静态 PDF 散文；在谱系全图中锚定一个经 `E1-t` 见证的原创思想节点，本身就是最高规格的学术发表，人类读者仅在需要时按需触发个性化视图渲染。

---

## 4. 观点文建议章节大纲（~2,000 词）
1. **Opening Hook（250 词）**：AI 科学家时代已经到来，但我们仍在用 1960 年代为纸质印刷设计的 IMRaD 散文喂养它们；引用本文实证数据（70%+ Top-1 方法源头认错，同行评审修不好）。
2. **Why Post-Hoc NLP Fails（350 词）**：为什么给死 PDF 打事后分类补丁注定遭遇天花板——体例结构把背景和核心方法物理混合，且代码/试剂/统计的执行状态根本不在正文里。
3. **The IMRaD+L Architecture（600 词）**：详述 L1–L4 四个轻量模块 + 图 1（传统 IMRaD 散文管道 vs `IMRaD+L` 人机双层解耦架构对比图）。
4. **Machine-First Storage & Federated Trust（400 词）**：底层 Parquet/CSR 机器优先存储 + 人类按需渲染 + 借鉴 DNS 分域多签与 `MartXData`“数据不动程序动”的开源可持续生态。
5. **Actionable Call to Publishers, Funders, and Preprint Servers（400 词）**：给期刊、基金委与预印本平台的 3 条 12 个月内可落地的低门槛改革清单。

---

## 5. 准备直接埋入 `CISH v2.2` Discussion 末段的精炼伏笔（~175 词，Nature 风格，0 AI 腔）

> Our finding that institutional writing norms, rather than temporary field hype, drive static citation-graph failure points beyond post-hoc text mining toward a publishing-level remedy. Today's IMRaD article structure was designed for linear human reading and leaves every reference flattened into an untyped bibliography, forcing both human evaluators and emerging AI research agents to guess which cited works supplied background framing versus executable methodology. Rather than replacing narrative articles, journals and preprint servers could adopt a lightweight, machine-readable **Lineage-Native Publishing (`IMRaD+L`)** layer alongside the manuscript: a typed dependency manifest distinguishing background, adopted methods, compared baselines and refutations; a structured delta card stating the inherited parent, bottleneck and verifiable increment; executable or witnessed evidence anchors (`E1-t`); and an append-only provenance stream linked to the article DOI for subsequent replications, retractions and boundary updates. Separating human narrative from a verifiable, machine-first provenance layer would let automated synthesis tools read technical inheritance directly at the source while preserving the flexibility of prose for human readers.
