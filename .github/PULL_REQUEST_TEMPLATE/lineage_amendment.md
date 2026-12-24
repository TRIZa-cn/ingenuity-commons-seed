# Ingenuity Commons — 思想谱系纠错 / 缝补 / 证据升级 PR 模板

## 1. 变更类型（请勾选）
- [ ] `ERR_AI_HALLUCINATED_EDGE`：指出并驳回 AI 自动抽取的错误依赖边
- [ ] `ERR_SEAM_MISALIGNMENT`：修正子图并入大图的**缝补处**（错挂/重复节点/跨学科错连）
- [ ] `ERR_UPGRADE_E0_TO_E1T`：将自动爬虫候选边（`E0`）升级为可复验真值（`E1-t`）
- [ ] `NEW_SUBGRAPH_EXPANSION`：认领并展开某个宏观大节点的下级微观子图
- [ ] `PLACEHOLDER_COMMIT`：提交保密期先承诺占位哈希（Commit-Now, Reveal-Later）

## 2. 受影响节点 / 边 ID 与修改说明
- 目标节点 / 边 ID：
- 发现的问题（AI 抽取偏差 / 缝补错误 / 年份倒挂等）：
- 修改方案（已按 Append-Only 原则追加至 `amendments/` 或新分片，**未删除任何历史记录**）：

## 3. 可复验独立证据（必填，至少一项）
- 原文 DOI / arXiv / IETF RFC / 标准编号：
- 原文关键段落位置（页码 / 章节 / 公式号）或 `triza-byline` 脱敏核验摘要哈希：

## 4. 审核员核验清单（由至少 2 名独立审核员勾选批准）
- [ ] 已核对 CI 自动门禁全部 PASS（无删改历史行、无时间倒挂）
- [ ] 已独立核实上述原文证据确实支撑本次纠错或缝补
- [ ] 与提交者无利益冲突（非同一人自批）
