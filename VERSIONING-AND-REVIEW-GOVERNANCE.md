# 倕思薪火 · TRIZᵃ Ingenuity Commons (TIC) — 版本控制、纠错与多人审核治理规范 (v1.1)

> **核心原则**：AI 自动抽取的大图、子图以及新旧图谱的「缝补处（Seam / Stitching Edges）」**天然默认可能出错**。所有自动抽取结果一律标为 `E0_auto_citation_crawl`（待核验候选），只有经过**志愿者（人工或自动工具）提交标准化补正 PR + CI 自动门禁 + 多人独立审核批准**后，才能进入主干并升级为 `E1-t_fulltext_audited`（已见证真值）或标记为 `disputed / superseded`。**历史记录永不删除、永不覆盖，所有纠错以 Append-Only 补正事件永久留痕。**

---

## 一、四类可纠错对象（重点盯防“缝补处”）

| 错误类型代码 | 典型场景 | 纠错方式（Append-Only，禁止删旧行） |
|---|---|---|
| `ERR_AI_HALLUCINATED_EDGE` | AI 自动抽取或参考文献爬虫误把“顺带提及/无关引用”标成实质依赖 | 追加 `amendment` 事件，将边状态置为 `retracted_edge` 或降级为 `passing_mention`，附原文页码/段落引文证据。 |
| `ERR_SEAM_MISALIGNMENT` | **子图并入大图的缝补处出错**（挂载到错误父节点、重复建节点未合并、跨学科桥接张冠李戴） | 追加 `seam_rebind` 或 `node_alias_merge` 事件，把原错误缝补边标为 `superseded`，同时新增正确缝补边与对齐证据。 |
| `ERR_CHRONOLOGY_OR_METADATA` | 年份倒挂（后发论文指向先发论文）、DOI/作者/标题错误 | 追加 `metadata_patch` 事件，附 Crossref/OpenAlex/官方公告原始 URL 与哈希。 |
| `ERR_UPGRADE_E0_TO_E1T` | 志愿者用人工阅读或本地 `triza-byline` 验证了某条 `E0` 候选边确为实质思想继承 | 追加 `evidence_upgrade` 事件，将 `E0_auto_citation_crawl` 升级为 `E1-t_fulltext_audited`，附可复验引文片段与 `byline` 摘要哈希。 |

---

## 二、分层多人审核门禁（Quorum + 利益回避）

GitHub 启用 **Branch Protection (`main` 分支禁止直接 push)** + **CODEOWNERS** + **CI 强门禁**，按修改的影响半径自动决定需要几人批准：

| PR 风险等级 | 触发条件 | CI 自动校验 | 最少独立批准人数（Quorum） | 利益回避规则 |
|---|---|---|---:|---|
| **Tier A · 常规补全/单点纠错** | 新增普通子节点、修补元数据、对单条 `E0` 边做 `E1-t` 核验或纠错 | 必须 100% PASS | **≥ 2 名独立审核员**（`1` 位领域维护者 + `1` 位非同机构志愿者） | PR 提交者不可自批；AI 代理不能作为最终人类批准者 |
| **Tier B · 缝补处变更（Seam PR）** | 修改或新增连接**宏节点与子图**或**跨学科桥接**的缝补边、节点合并（`node_alias_merge`） | 必须 100% PASS + 缝补时间一致性与连通性检查 | **≥ 2 名跨领域审核员**（源学科 1 人 + 目标学科 1 人） | 强制要求至少 1 条独立第三方证据（DOI/原文段落/标准号） |
| **Tier C · 宏观主干变更（L0 Pillar）** | 修改/新增/驳回 `L0_Paradigm` 宏观里程碑节点或推翻已认证的 `E1-t` 边 | 必须 100% PASS + 7 天公示冷静期 | **≥ 3 名核心维护者**（超过 2/3 同意且无未解决 `dispute`） | 若存在学术争议，**不得强行覆盖**，改为保留双视角 `disputed` 分支并列展示 |

---

## 三、如何保证“修改过程和版本历史”永不丢失？

采用 **三层版本锁定（Git Commit + Append-Only Event Log + Release Snapshot）**：

1. **文件层（Append-Only 铁律）**：
   - `atlas_v0.2/shards/nodes_*.jsonl`、`edges_all.jsonl` 为主干实体表；
   - 所有纠错、驳回、改绑缝补边、证据升级都写入 `atlas_v0.2/amendments/amendments_YYYYMM.jsonl`（每条记录带 `amendment_id`, `target_id`, `action`, `prev_state_hash`, `reason`, `evidence`, `pr_number`, `proposer`, `reviewers`, `timestamp`）；
   - **CI 脚本硬校验**：在 PR 的 `git diff` 中，**严禁删除或修改历史 JSONL 中已存在的任何一行**（只允许在文件末尾追加新行）。这样即使 10 年后，任何人都能完整回放“某条 AI 错误边在何时被谁发现、提供了什么证据、由哪几位审稿人批准修正”。
2. **视图层（Current View vs Time-Travel View）**：
   - 浏览器默认渲染“应用全部已批准 `amendments` 后的当前最新真值图谱”（被驳回的错误边默认折叠隐藏，但可勾选「显示历史纠错轨迹」一键透视）；
   - 任何时候可按版本号（如 `v0.2.0`、`v0.2.1`）或日期回放历史任意时刻的图谱状态。
3. **发布层（语义化版本 + Merkle Root + Zenodo DOI）**：
   - `MAJOR.MINOR.PATCH`：`PATCH`（日常纠错与 `E0→E1-t` 升级）、`MINOR`（新增子图或宏观分片）、`MAJOR`（本体/Schema 升级）；
   - 每次合并 PR 后，GitHub Actions 自动重算全库 `atlas_merkle_root` 并写入 `RELEASE_LEDGER.jsonl`；每季度打包 Parquet 快照发布到 **GitHub Releases + Zenodo（永久 DOI）**。
