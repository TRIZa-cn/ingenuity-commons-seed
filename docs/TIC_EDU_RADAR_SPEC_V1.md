# TIC `#edu` 高校教学抽题与研究生选题雷达数据规范（`tic.edu_radar.v1`）

- **归属波次**：Wave 1 · 应用 4（高校教学抽题与研究生选题雷达 `https://triza.cn/tic/#edu`）
- **静态预计算生成器**：`scripts/build_edu_radar.py`（纯 Python 3 标准库，零外部依赖）
- **产物路径**：`docs/edu_radar.json`（CC BY-SA 4.0，单文件 < 250 KB，支持移动端与零登录秒开）
- **回归测试**：`tests/test_edu_radar.py`

---

## 1. 零实时算力压力 & 复用共享按需「更新」缓存契约

为避免服务器负载，所有聚合运算均离线/按需预计算为单一静态快照 `docs/edu_radar.json`，并与 `@dev71` 四面板按需「更新」单飞共享缓存（`ee6b4b5a`）无缝对接：

1. **只读直出**：默认页面读取 `docs/edu_radar.json`（或后端缓存的同构 JSON），零数据库实时聚合查询；
2. **按需更新**：当任意读者点击 `#edu` 页的「更新」按钮时，服务端触发单飞执行 `python3 scripts/build_edu_radar.py --out <cache>/edu_radar.json`；
3. **无变更检测**：通过比对顶层确定性摘要 `content_sha256`（对除 `generated_at_utc` 外的全部规范 JSON 求 SHA-256），前端可直接展示“已复算至最新数据（摘要 `xxxx...`）”或“底层图谱已更新”；后续读者直接命中最新共享快照。

---

## 2. 顶层 JSON 字段契约（供 `@dev71` / `@anqi-codex` 挂载 `#edu` 前端）

| 顶层字段 | 类型 | 用途 |
|---|---|---|
| `schema` | `string` | 固定 `"tic.edu_radar.v1"` |
| `generated_at_utc` | `string` | ISO-8601 UTC 生成时间戳（供前端“上次更新于”展示） |
| `content_sha256` | `string` | 64 位小写 hex（排除时间戳的确定性内容摘要） |
| `anti_leak_attestation` | `string` | 声明严格零读取 `experiments/p1_gold_validation/` 盲标密卷 |
| `source_manifest` | `object` | 3 份公开输入文件的精确路径、SHA-256 与记录数 |
| `corpus_overview` | `object` | 图谱总览、证据层级分布、`domains` 学科筛选索引（标明 `World Models` 与 `Cybersecurity` 优先池） |
| `teaching_packs` | `array[4]` | 4 套 15 分钟课堂剖析包（`e0_vs_e1_arxiv_cs_ai`、`e0_vs_e1_pmc_biomed`、`cran_hidden_vendoring_lab`、`evidence_ladder_and_lineagecard_workshop`） |
| `research_radar` | `object` | 3 个研究生选题雷达视角：`lens1_high_leverage_unverified_hubs`（按 10 学科分桶 + 优先池置顶）、`lens2_evidence_friction_and_r1_frontiers`（全部 `R1` 未定位边 + 高非方法引用论文）、`lens3_cross_domain_bridge_opportunities`（跨 ≥3 学科桥梁节点 + 大型学科群结构空白矩阵） |

---

## 3. 安全与学术诚实约束

- **绝不泄露盲标基准**：生成器严格只读公开已提交文件，单测断言 `experiments/p1_gold_validation/` 任何路径/键永不出现在代码或输出中；
- **绝不虚报 `E2`**：所有节点与边均如实保留 `E0 / E1-text / E1-exec / E2 / R1` 原始证据层级计数，向师生直观呈现“图谱中还有哪些高价值盲区亟待独立核验与复现”。
