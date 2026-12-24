# Xinhuo–TRIZa Ingenuity Commons · 薪火倕思人类思想谱系公地 (`ingenuity-commons-seed`)

> An open, append-only, verifiable atlas of human scientific and engineering thought lineage — **薪火倕思思想谱系** (`Xinhuo–TRIZa Ingenuity Commons`), powered by **TRIZᵃNet** & **Byline** (`Apache-2.0` code + `CC BY-SA 4.0` public graph data).
>
> 📐 **核心架构白皮书（解决叶子粒度与同义异表缝合）**：[docs/ARCHITECTURE-LOD-SNAP-UNIONFIND.md](docs/ARCHITECTURE-LOD-SNAP-UNIONFIND.md)（`LOD Z0–Z3` 多分辨率分层 + TRIZ 受控签名 Snap-Rounding + Append-Only Union-Find 商图）

## 核心理念 / Core Principles

1. **先宏观主干，再广度与深度展开（Macro-to-Micro）**：从跨 6 大学科的高价值历史里程碑（如相对论、信息论、图灵机、DNA 双螺旋、CRISPR、Transformer、TCP/IP、TLS 1.3 等）起步，支持志愿者认领大节点向微观细节下钻。
2. **证据诚实分层（Evidence-Tier Honesty）**：
   - `curated_pillar`：人工核验的宏观范式里程碑；
   - `E0_auto_citation_crawl`：自动爬虫沿 OpenAlex 参考文献回溯得到的候选前驱边（**默认待核验**）；
   - `E1-t_verified`：经志愿者人工或本地 `triza-byline` 工具核验原文实质依赖并经多人 PR 批准升级的可复验真值。
3. **只增不删、改错留痕（Append-Only Immutability）**：禁止删除或覆盖历史节点与边；所有纠错、缝补处重绑（`seam_rebind`）与证据升级均以补正事件追加至 `atlas/amendments/`，由 GitHub Actions 自动拦截删改。
4. **保密期零顾虑（Commit-Now, Reveal-Later）**：未公开论文或专利可先提交 `SHA-256` 承诺占位，公开后再以追加方式补齐明文，不覆盖历史承诺。

## 目录结构 / Repository Layout

```text
ingenuity-commons-seed/
├── atlas/
│   ├── index.json                  # 轻量总索引与各分片 SHA-256
│   ├── human_thought_atlas.json    # 合并快照（供浏览器与分析脚本读取）
│   ├── crawl_history.jsonl         # 每轮自动回溯记录（Append-Only）
│   ├── shards/                     # 按学科分片的 JSONL（天然适配 Git PR）
│   │   ├── nodes_physics.jsonl
│   │   ├── nodes_computing_ai.jsonl
│   │   ├── nodes_biology_medicine.jsonl
│   │   ├── nodes_math_gametheory.jsonl
│   │   ├── nodes_systems_standards.jsonl
│   │   ├── nodes_engineering_hardware.jsonl
│   │   └── edges_all.jsonl
│   └── amendments/                 # 纠错、缝补重绑与 E0→E1-t 升级补正日志
├── docs/
│   └── index.html                  # GitHub Pages 交互式宏观全图浏览器
├── scripts/
│   ├── crawl_round.py              # 增量式 OpenAlex 自动向前追溯爬虫（每轮 1 领域）
│   └── verify_pr.py                # 本地与 CI 共用的 Schema / 时间顺序 / Append-Only 门禁
├── .github/
│   ├── CODEOWNERS                  # 分学科多人审核路由
│   ├── PULL_REQUEST_TEMPLATE/lineage_amendment.md
│   └── workflows/verify-lineage-pr.yml
├── LICENSE                         # Apache-2.0（代码与脚本）
├── DATA-LICENSE-CC-BY-SA-4.0.md    # CC BY-SA 4.0（公共思想谱系图谱数据）
├── VOLUNTEER-CONTRIBUTION-GUIDE.md # 志愿者 3 步接入指南
└── VERSIONING-AND-REVIEW-GOVERNANCE.md # 版本控制与分级多人审批规范
```

## 快速开始 / Quickstart

```bash
# 1. 本地校验全图 Schema、时间逻辑与 Append-Only 完整性
python scripts/verify_pr.py --atlas-dir atlas

# 2. 执行一轮增量自动向前追溯（默认轮换高影响力学科，调用 OpenAlex 公开 API）
python scripts/crawl_round.py

# 3. 浏览器打开 docs/index.html 查看最新交互式思想谱系全图
```

## 许可协议 / Licensing
- **代码与脚本**：Apache License 2.0（见 `LICENSE`）
- **思想谱系图谱数据**：Creative Commons Attribution-ShareAlike 4.0 International（见 `DATA-LICENSE-CC-BY-SA-4.0.md`）
