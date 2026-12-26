# 倕思薪火（TIC）万级节点多学科均衡协作扩充与 `dev71` ECS 协调方案

> **版本**：v1.0（2026-12-27）  
> **当前基线**：`1,690` 节点 / `2,329` 边（9 学科，`verify_pr.py PASS`，Parquet `54.43×`）  
> **阶段目标**：① 今日单机轻松破 **2,000 节点**；② 启动多机多 Agent 协同蜂群 + `dev71` Linux ECS 24 小时总控，冲刺 **10,000 节点**（九大学科均衡、严守质量准入与零冲突合并）。

---

## 一、精确产能测算：今天能到 2,000 吗？能到 10,000 吗？

### 1. 今日单机冲 2,000 节点（缺口 `+310` 节点）
- **结论：完全可行，且只需 4–5 小时（中午前即可完成）。**
- **实测依据**：昨夜单机 36 轮实际净增 `+330` 节点（均值 `9.2` 节点/轮；未饱和领域单轮稳定 `+12~14` 节点）。
- **已查明的两处瓶颈及解法**：
  1. OpenAlex 匿名 `filter=` 日配额在北京时间 **08:00 (UTC 00:00)** 自动重置；同时加上礼貌池 `--mailto` 与单篇直取 `GET /works/<id>` + Crossref/Semantic Scholar 回退后，无需消耗匿名列表配额；
  2. 旧脚本未记录已扩展前沿 ID，遇到 OpenCitations 404 会反复重挑同一对种子。新脚本 `scripts/tic_worker.py` 维护持久化已扩清单并自动扩展 2-hop 高引邻居，杜绝空转。

### 2. 今日多机多 Agent 冲 10,000 节点（缺口 `+8,310` 节点）
- **结论：技术上完全可行，但必须上「零冲突收件箱 + 均衡配额 + LOD 分离渲染」三道护栏，绝不能为了凑数灌水。**
- **算力与 API 速率账**：
  - 剩余时间 ~16 小时需净增 `8,310` 节点 = 全网均值 **`520` 节点/小时**（约 `8.7` 节点/分钟）。
  - 若调动 **8–10 台独立出口 IP 机器**（ThinkPad、macOS、hyh、anqi、kaiwen 及其他同学的 Codex / Cursor / WorkBuddy / Antigravity 节点）：
    - 每台机器仅需贡献 **`55–65` 节点/小时**（约每 10 分钟 1 轮 × 10–12 节点），等价于每 6–8 秒 1 次礼貌 API 请求——**完全在 OpenAlex 礼貌池（10 req/s）与 Crossref 礼貌池（50 req/s）安全线以内，零封禁风险**。
  - 若 6 台并发、每 5 分钟 1 轮（每轮 ~12 节点），理论产能 `864` 节点/小时，**约 10 小时内即可突破 10,000 节点**。
- **科研与战略含金量评估（“野心是否足够大？”）**：
  - **非常大，且直击三大高价值场景**：
    1. **周三（12 月 30 日）北邮宣讲现场震撼演示**：展示一个由多人类研究者 + 多异构 AI Agent 协同在单周末从 1,690 跃升至 10,000 节点的活体人类思想谱系（Parquet 压缩 12×+、DuckDB 毫秒级检索）；
    2. **1 月 6 日前递交 WDO 2027 北京世界数据大会分论坛提案**：数据规模直接迈过“万级跨学科知识图谱”门槛；
    3. **TRIZ Future 2027 FOS 实证论文**：万级节点直接提供足够大的跨学科引文桥样本，将“47.1% 跨学科杂交”升级为高统计功效的大样本实证。

---

## 二、九大学科万级均衡配额表（防 AI/安全一家独大）

| 学科领域（Domain） | 当前节点数 | 10,000 目标配额 | 净增缺口 | 建议认领节点 / 团队 |
|---|---:|---:|---:|---|
| `Computing & AI` | 441 | 1,200 | +759 | ThinkPad / macOS（自动轮换） |
| `Cybersecurity` | 491 | 1,100 | +609 | hyh（黄熠恒）/ 北邮网安节点 |
| `World Models` | 225 | 1,000 | +775 | kaiwen（王凯团队） |
| `Biology & Med` | 189 | 1,200 | +1,011 | anqi（宁安淇，生物医学背景） |
| `Physics` | 86 | 1,200 | +1,114 | Linux ECS / 通用志愿者节点 |
| `Math & GameTheory` | 62 | 1,100 | +1,038 | macOS / Codex 节点 |
| `Systems & Standards` | 122 | 1,100 | +978 | dev71 辅跑 / Cursor 节点 |
| `Hardware` | 60 | 1,100 | +1,040 | WorkBuddy / 硬件方向节点 |
| `Chemistry & Materials`（新增第 9 支柱） | 0 | 1,000 | +1,000 | 诺奖化学/材料种子包专跑 |
| **合计** | **1,676 (+14 misc)** | **10,000** | **+8,310** | **8–10 台节点 10–14 小时达标** |

---

## 三、质量与性能三道硬护栏（绝不把 10,000 做成垃圾堆）

1. **LOD-2/3 质量准入门槛（宁缺毋滥）**：
   - 必须有规范 OpenAlex ID 或 DOI 及可核验出版年份；
   - **严格时序门禁**：任何 `src_year > dst_year` 的倒置边直接拒绝入库；
   - **影响力准入**：传统文献需 `cited_by_count >= 150`（或为已收录诺奖/图灵/菲尔兹支柱的直接上游核心引用）；`2023–2026` 前沿新论文放宽至 `cited_by_count >= 30`。
2. **零冲突分布式写入架构（Worker 只写 Inbox，ECS 单点合并）**：
   - 所有志愿者与多 Agent 机器 **严禁直接修改** `atlas/human_thought_atlas.json`、`atlas/shards/*.jsonl` 或 `docs/index.html`！
   - 每个 Worker 仅向个人独立路径追加写入批次文件：`atlas/inbox/<worker_id>/<timestamp>_<domain>.jsonl` + `.manifest.json`（含 SHA-256 与贡献者标识），推送至个人分支 `worker/<worker_id>`（或提交 PR / 上传到 `dev71` ECS）。
   - **dev71 在 Linux ECS 的独立 review/ 工作树单轮复核**（`scripts/ecs_merge_coordinator.py`）：
     1. `git fetch --all` 拉取全部 `origin/worker/*` 分支与待审 Inbox 文件；
     2. 自动执行 5 道校验（Schema → `src_year <= dst_year` → 影响力准入 → 9 学科配额检查 → 全局按 OpenAlex ID/DOI 去重）；
     3. 合入规范分片 `atlas/shards/*.jsonl`、更新 `atlas/contributor_ledger.jsonl`（精确按净增合格节点/边记入 Byline 贡献台账）；
     4. 刷新 Parquet/CSR 数据湖，运行 `python -m unittest discover -s tests` 与 `verify_pr.py PASS`，**提交独立评审 PR，验证通过后再合入**。
3. **前端万级节点防卡顿改造（请 `dev71` 在突破 2,500 节点前落地）**：
   - 当前 `1,690` 节点下 `docs/index.html` 为 `1.89 MB`（内联 JSON）；若达 `10,000` 节点内联将膨胀至 `~11 MB`，手机端会卡顿。
   - **必须拆分数据文件**：将全量数据输出至 `docs/atlas_data.json`（gzip 后约 `1.2 MB`），`docs/index.html` 轻量化至 `<80 KB`；全景 SVG 默认按 **LOD-0/1/2 渲染高引地标前 800–1,000 节点**，检索栏与下钻覆盖全部 **10,000** 节点（即把我们 `ARCHITECTURE-LOD-SNAP-UNIONFIND.md` 论文里的 LOD 架构真正吃自己的狗粮！）。

---

## 四、志愿者与多 Agent 一键接入包（Windows / macOS / Linux 通用，零依赖）

任何同学（hyh / anqi / kaiwen 等）或任何 AI Agent（Codex / Cursor / WorkBuddy / Antigravity），只需 3 条命令即可接入蜂群：

```bash
# 1. 克隆仓库（仅需 Python 3.9+ 标准库，无需 pip install 任何第三方包）
git clone https://github.com/TRIZa-cn/ingenuity-commons-seed.git
cd ingenuity-commons-seed

# 2. 启动零冲突自动扩充 Worker（自动挑选最薄弱学科，或用 --domain 指定学科）
python3 scripts/tic_worker.py \
  --worker-id "mac-liu" \
  --contributor "Wenyin Liu" \
  --mailto "your-email@domain.org" \
  --domain auto \
  --rounds 12 \
  --interval-sec 300 \
  --push-branch
```

- **无推仓权限**可使用 [志愿者启动脚本](../tools/tic-volunteer/README.md)，回传 ZIP 和 SHA-256。摘要只证明内容一致，身份以独立签名回传为准。
- **接收方**在隔离工作树执行 `python3 scripts/tic_return.py RESULT.zip SHA256`，将 SHA256 替换为原席位另行提供的摘要。不要运行来件中的代码。运行 `python3 scripts/ecs_merge_coordinator.py` 预检。
- **入库试跑**使用新建的干净 review/ 分支与独立工作树，安装 numpy、duckdb 和 pyarrow 后执行 `python3 scripts/ecs_merge_coordinator.py --apply`。出现校验失败就放弃该工作树，保留原件复核。检查台账、节点和边、来源与分类后才申请合并。脚本不会推送主干。
- **生成候选**可运行 `python3 scripts/package_tic_worker.py TIC-Worker.zip`。在线版同时交付 `python3 scripts/render_explorer.py --split` 生成的 index.html、atlas_data.json 与现有 tic-logo.svg。直接双击使用的单文件版请在独立副本省略 --split 生成。
