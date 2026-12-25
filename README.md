<p align="center">
  <img src="docs/tic-logo.svg" alt="TRIZa Ingenuity Commons (TIC) Logo" width="72" height="72" />
</p>

# 倕思薪火 · TRIZ<sup>a</sup> Ingenuity Commons (TIC)

> **以倕思之法，传人类思想薪火** · *Passing the Torch of Human Ingenuity through TRIZ<sup>a</sup>*  
> **称谓层级**：计划全称 **「倕思薪火」人类思想谱系计划 / TRIZ<sup>a</sup> Ingenuity Commons（简称 TIC）**（其中「倕思」= **TRIZ<sup>a</sup> + Ingenuity** 百工巧思，「薪火」= **Commons** 人类知识公地）；交互门户称 **TIC 人类思想谱系交互全图**；本仓库为 **TIC 公共数据仓（`ingenuity-commons-seed`）**。  
> 🌐 **在线交互全图 / Live Interactive Atlas**：https://triza-cn.github.io/ingenuity-commons-seed/  
> ⚖️ **开源许可 / Licenses**：代码 **Apache-2.0** · 公共谱系数据 **CC BY-SA 4.0**

---

## 一、「倕思薪火」人类思想谱系计划（TIC）志愿者招募倡议书

过去几年，刘文印带领团队基于 TRIZ 创新理论，开发了端到端的创新构思与研发平台 **倕思（TRIZ<sup>a</sup>，[triza.cn](https://triza.cn)）**。在一系列真实科研与工程任务中，我们亲身验证了这套理论、方法和工具的有效性。如今，我们希望把用 TRIZ 结合 AI 开展创新构思与研发的经验分享给更多同行，与大家一起探索让 AI 真正提升创新效率、而不是制造信息噪声的可行路径。

为此，我们依托 TRIZ<sup>a</sup> 平台搭建了开放协作网络 **倕思网（TRIZ<sup>a</sup>Net）**，正式发起 **「倕思薪火」人类思想谱系计划（TRIZ<sup>a</sup> Ingenuity Commons，简称 TIC）**，面向科研人员、工程师、高校师生及各领域爱好者招募志愿者，共同构建一份公开、可追溯、可核查的 **人类思想谱系交互全图**。

### Call for Volunteers — TRIZ<sup>a</sup> Ingenuity Commons (TIC)

Over the past several years, Wenyin Liu and collaborators built **TRIZ<sup>a</sup> ([triza.cn](https://triza.cn))**, an end-to-end ideation and development platform grounded in TRIZ methodology. Having validated these methods across real scientific and engineering projects, we now open our experience and tooling via the collaboration network **TRIZ<sup>a</sup>Net** to launch **TRIZ<sup>a</sup> Ingenuity Commons (TIC)**—an open, append-only, verifiable **Atlas of Human Thought Lineage**. We invite researchers, engineers, students, and domain enthusiasts worldwide to co-build and audit the atlas via GitHub Pull Requests, with zero privacy leakage (unpublished manuscripts support **Commit-Now, Reveal-Later** SHA-256 placeholders).

目前，种子图谱已在线开放预览（涵盖物理、人工智能与世界模型、网络安全、生物医学、数学博弈与系统标准等 **1,150+ 核心节点、1,660+ 有向边与 670 条 Append-Only 核验/补正记录**，支持多视角搜索与双击下钻查看前序工作贡献率）：
- 🌐 **在线交互全图**：https://triza-cn.github.io/ingenuity-commons-seed/
- 📊 **CISH 跨三学科（AI/世界模型、网络安全、物理）1,453 篇论文实证四联主图**：[docs/fig_cish_p0_p1_p2.svg](docs/fig_cish_p0_p1_p2.svg)
- 📄 **CISH 论文 arXiv v1.1 完整稿**：[docs/CISH_arXiv_v1.1.pdf](docs/CISH_arXiv_v1.1.pdf) · [docs/CISH_Manuscript_v1.1_arXiv_Ready.md](docs/CISH_Manuscript_v1.1_arXiv_Ready.md)
- 🔮 **World Models 2026–2030 盲封前瞻预测协议**：[docs/WORLD-MODELS-FORECAST-2026-2030.md](docs/WORLD-MODELS-FORECAST-2026-2030.md)
- 📐 **核心架构白皮书（LOD 分层 + Snap-Rounding + Append-Only 商图）**：[docs/ARCHITECTURE-LOD-SNAP-UNIONFIND.md](docs/ARCHITECTURE-LOD-SNAP-UNIONFIND.md)

---

## 二、开源工具下载与离线使用方法（100% 本地优先，零隐私泄露）

| 工具 / 仓库 | 定位与核心功能 | 下载 / 获取地址 | 许可 |
| :--- | :--- | :--- | :---: |
| **倕思桌面端 & 插件中心** | TRIZa.cn 官方应用、TRIZaNet 协作网及全套插件（问题分析、构思、决策、谱系） | https://triza.cn/app/#downloads | 免费/开源生态 |
| **`triza-byline`** | 过程溯源与二维贡献谱系 CLI（$R(t)$ 与 $F(t_0,H)$ 分栏渲染、防刷隔离门禁） | https://github.com/TRIZa-cn/triza-byline | Apache-2.0 |
| **`triza-paper-audit` (`v1.0.1`)** | 100% 本地离线科研诚信审计器（内置 `statcheck`、`GRIM/GRIMMER`、`Carlisle`、`SPRITE`、`MT19937 RNG`、`FDRS`、`pHash/Copy-Move` 图像取证与硬件 Roofline） | https://github.com/TRIZa-cn/triza-paper-audit | Apache-2.0 |
| **`ingenuity-commons-seed` (TIC)** | 公共思想谱系数据仓、多视角交互图谱浏览器与自动 Append-Only PR 校验器 | https://github.com/TRIZa-cn/ingenuity-commons-seed | Apache-2.0 / CC BY-SA 4.0 |

### 志愿者 3 步参与指南（5 分钟上手）

```bash
# 第 1 步：克隆本地开源工具（Node.js >= 20 / Python >= 3.10）
git clone https://github.com/TRIZa-cn/triza-byline.git
git clone https://github.com/TRIZa-cn/triza-paper-audit.git
git clone https://github.com/TRIZa-cn/ingenuity-commons-seed.git

# 第 2 步：在本机离线审计草稿或生成脱敏贡献谱系（绝不上传云端）
node triza-paper-audit/bin/paper-audit.mjs --input my_audit_spec.json
node triza-byline/bin/byline-lineage.mjs --in my_lineage.json --mode contribution2d

# 第 3 步：Fork 本仓库，向 atlas/shards/ 或 atlas/amendments/ 追加记录并本地校验
cd ingenuity-commons-seed
python scripts/verify_pr.py --atlas-dir atlas --base-ref origin/main --repo-dir .
# 校验 PASS 后提交 GitHub Pull Request；经自动 CI 与 ≥2 名独立人类审核员复核（提交者不可自批，AI 仅做初筛）后永久署名并入全图！
```

> **保密期零顾虑（Commit-Now, Reveal-Later）**：尚未发表的论文或待审专利可按 `triza.ingenuity.placeholder_commitment.v1`（字段 `placeholderId` / `commitmentDigest`，详见 [VOLUNTEER-CONTRIBUTION-GUIDE.md](VOLUNTEER-CONTRIBUTION-GUIDE.md)）先仅提交含 `SHA-256` 摘要的承诺占位（不暴露正文），待正式公开后再以追加方式补全节点与边。

---

## 三、核心治理原则 / Core Principles

1. **先宏观主干，再广度与深度下钻（Macro-to-Micro & LOD `Z0–Z3`）**：从跨学科里程碑起步，支持志愿者认领大节点向微观细节下钻。
2. **证据诚实分层（Evidence-Tier Honesty）**：严格区分 `curated_pillar`（人工核验支柱）、`E0_auto_citation_crawl`（自动引文先验）与 `E1-t_fulltext_audited`（合法开放全文实证核验）。
3. **只增不删、改错留痕（Append-Only Immutability）**：禁止删除或覆盖历史提交；纠错、学科纠偏、双时间戳补正、同义节点合并（`node_alias_merge`）与 E0→E1-t 升级均以补正事件追加至 `atlas/amendments/`，由 GitHub Actions 自动拦截历史删改。
4. **合法开源数据源红线**：全文核验仅使用合法公开数据源（arXiv / ar5iv、PMC OA、OpenAlex、Crossref、高校机构库与志愿者本地合法持有文本），绝不抓取或存储盗版影子图书馆全文。

---

## 四、目录结构与许可

- `atlas/shards/`：按学科分片的 Append-Only JSONL 节点与有向边
- `atlas/amendments/`：E1-t 全文审计、学科纠偏与双时间戳补正日志
- `atlas/forecasts/`：2026–2030 World Models SHA-256 盲封前瞻预测登记表与逐年评分日志
- `docs/`：GitHub Pages 交互全图（`index.html`）、架构白皮书、CISH 实证报告与论文草稿
- `experiments/`：CISH P0（1,453 篇跨三学科论文 10 年滚动回测）、P1（78 篇 / 496 边 ar5iv `E1-t_fulltext_audited` 审计与爆发期空心引用检验）与 P2（严格时序样本外突变前兆）完全可复现脚本
- **许可协议**：代码遵循 [LICENSE](LICENSE)（Apache-2.0），公共谱系数据遵循 [DATA-LICENSE-CC-BY-SA-4.0.md](DATA-LICENSE-CC-BY-SA-4.0.md)（CC BY-SA 4.0）。
- **联系团队**：访问 https://triza.cn 或提交 GitHub Issue / PR，学术合作可联系 `liuwy@zgclab.edu.cn`。
