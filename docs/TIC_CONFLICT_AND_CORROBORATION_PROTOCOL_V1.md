# TIC 碰撞强化与分歧仲裁机制协议（v1.0）

> **核心理念**：独立 Agent 之间、独立人类学者之间、以及人机之间对同一篇文献或同一条引用产生不同判断，是科学认知演化的常态而非“系统故障”。**相同的结果应当沉淀为独立复现强化（Corroboration），不同的结果应当自动分流进结构化分歧仲裁（Constructive Conflict Resolution）**——让每一次碰撞都朝着提升图谱纯度与数据质量的方向发挥作用。

---

## 一、为什么把“防撞丢弃”升级为“碰撞提质引擎”？

在旧版合入流程中，当两位独立贡献者触及同一节点或同一条边时，存在两类隐性浪费：
1. **静默丢弃（Silent Drop）**：后来的独立复现被直接 `continue` 丢弃，既浪费了“多源独立证实”的强化信号，也丢掉了后来者携带的缺失元数据（如 DOI、`field_hint`）与学科分歧线索；
2. **一刀切拒批（All-or-Nothing Reject）**：只要一批 10 个节点里出现 1 条 DOI/同名异版冲突，整批其余 9 个干净节点就被连带拦下。

自 `v1.0` 起（实现模块：`scripts/tic_conflict_resolver.py`，已接入 `scripts/ecs_merge_coordinator.py`），所有碰撞按**独立性校验 → 分型路由 → 仅追加落账**三步处理。

---

## 二、五大碰撞分型与数据质量提升规则

### 1. 防自刷铁律（Independence Gate）
- 同一 `worker_id` / 同一席位重复提交自己此前已入库的节点或边，统一标为 `self_repeat`，**绝不计入独立强化，也不触发分歧队列**。
- 只有来自**不同独立主体**（`agent_vs_agent` / `human_vs_agent` / `human_vs_human`）的碰撞才产生有效认知信号。

### 2. 同向碰撞：独立复现强化（`CORROBORATION` → `atlas/corroborations.jsonl`）
| 碰撞双方证据层级 | 认知意义与质量提升动作 | 严守防通胀红线 |
| :--- | :--- | :--- |
| **Agent(E0) × Agent(E0)** | 确认书目与索引稳定性，小幅提升该边进入人工盲审池的优先级；在 `contributor_ledger.jsonl` 中透明记录 `corroborated_nodes/edges`（不让独立撞车白跑） | **`auto_tier_promotion = false`**：两个 E0 爬虫撞车绝不自动晋升为 `E1-t` 或 `E2` |
| **Agent(E1-t) × Human(E2)** | 标记 `human_agent_evidence_alignment`（人机证据一致），高置信推进至双盲终点 | 仍需第 2 位独立人类盲核完成 `E2_consensus_gold` |
| **Human(E2) × Human(E2)** | 两位独立人类盲核一致，记为 `e2_dual_blind_consensus`（黄金基准级可信度） | 双方必须互相隔离、无利益冲突 |

### 3. 非冲突互补：无损元数据补强（`METADATA_ENRICHMENT` → `atlas/conflicts/enrichment_candidates.jsonl`）
- 当后来的碰撞节点携带了旧节点缺失的 **`doi`**、**`field_hint`** 或更完整的 **`authors`**，引擎自动产出仅追加补强建议单，让撞车直接把历史稀疏节点补完整。

### 4. 单条别名/版本冲突：精准隔离不炸整批（`ALIAS_DOI_CONFLICT` / `EDITION_CONFLICT`）
- 遇到“不同 ID 共享同一 DOI”或“同题异年版本（如 *Bigtable* 2006 OSDI 会议版 vs 2008 ACM TOCS 期刊版）”，**不再拒绝整批数据**：只将这一条冲突节点写入 `atlas/conflicts/conflict_queue.jsonl`（`review_channel: "alias_curator"`，优先级 `75–80`），同批其余干净节点正常入库；经复核确认后以 append-only `node_alias_merge` 修订记录完成归并并保留首版年份谱系。

### 5. 实质分歧：高优盲审仲裁与挑错加权记功（`DOMAIN_DISAGREEMENT` / `DIRECTION_CONFLICT` / `RELATION_CONFLICT`）
| 分歧类型 | 典型场景 | 优先级 | 自动路由渠道 | 防锚定盲审设计 |
| :--- | :--- | :---: | :--- | :--- |
| **`RELATION_CONFLICT`** | Agent 判 `core_method` vs 人类判 `background_mention`；或两位人类独立结论相反 | **100（最高）** | `citation_e2m_arbitration`（官网 `#review`） | 双方原立场封存于 `sealed_positions`，**对第 3 位独立仲裁者完全隐藏** |
| **`DIRECTION_CONFLICT`** | `A -> B` 与 `B -> A` 方向相反 | **95** | `citation_e2m_arbitration` | 联动发表年份与施引原段落盲审裁决 |
| **`DOMAIN_DISAGREEMENT`** | 独立主体对同一论文给出不同规范支柱（如 `Hardware` vs `Physics`） | **60–80** | `field_review`（官网「核对分类」） | 附 OpenAlex `field_hint` 证据线索，裁决后生成 `metadata_patch` |

- **激励对齐（衔接到《TIC 贡献协议 v1.2》）**：在分歧仲裁中，凡是以一手原文证据证实并修正既有误判（如推翻 E0/E1 错连或方向倒置）的贡献者，按 **`1.0×–1.5×` 加权记入 Byline 贡献与课程认证**，把“不同意见与挑错”正式变成全网最高价值的质量引擎。

---

## 三、标准数据文件与下游对接（全部仅追加 JSONL）

1. **`atlas/corroborations.jsonl`**（`schema: "tic.corroboration.v1"`）：记录所有独立复现强化事件；
2. **`atlas/conflicts/conflict_queue.jsonl`**（`schema: "tic.conflict.v1"`）：供官网 `https://triza.cn/tic/#review` 动态拉取高价值分歧题包（按 `priority` 降序，仅展示题面与原文、严禁透出 `sealed_positions`）；
3. **`atlas/conflicts/enrichment_candidates.jsonl`**（`schema: "tic.enrichment_candidate.v1"`）：供维护者批量审核生成 `metadata_patch` 补丁；
4. **`atlas/contributor_ledger.jsonl`**：每批除 `accepted_nodes / accepted_edges` 外，同步透明记录 `corroborated_nodes / corroborated_edges / conflicts_opened / enrichments_proposed`，完整体现志愿者在**拓展、复现、纠错**三维度的真实贡献。
