# 志愿者接入指南：先承诺占位、公开再补齐（零隐私/零机密泄露）

欢迎加入 **「倕思薪火」人类思想谱系计划（TRIZᵃ Ingenuity Commons，简称 TIC）**！  
很多研究者担心“我的论文还没发、专利还没报，现在提交子图会泄露核心思路”。为此，我们专门设计了 **“双阶段接入模式（Commit-Now, Reveal-Later）”**——你在保密期内**不需要公开任何未发表细节**，只需先交一枚不可逆哈希承诺占位，等论文发表或专利公开后再按时限展开补齐！

---

## 模式 A：成果尚未公开（保密期推荐——先承诺占位，0 机密泄露）

### 第 1 步：本机离线生成子图与承诺摘要（数据不出本机）
- 在本机安装开源 `triza-byline`（`1.0.0-rc6+`，Node.js >= 20，完全离线运行），整理你当前工作的 `my_lineage.json`（原始对话、未公开方法与代码全部留在你自己的电脑里）。
- 运行本机校验，生成不可逆承诺哈希 `lineageDigest`：
  ```bash
  node bin/byline-lineage.mjs --in my_lineage.json --out my_rollup.json --mode contribution2d --horizon 2030
  ```

### 第 2 步：只提交一枚“未拆分占位承诺回执”（不含任何内容细节）
- 你**无需上传** `my_lineage.json` 原文，只需提交如下极简占位回执（仅 8 行 JSON）：
  ```json
  {
    "schema": "triza.ingenuity.placeholder_commitment.v1",
    "placeholderId": "UNSPLIT-2026-XXXX",
    "contributor": "公开署名或匿名代号",
    "commitmentDigest": "<本机算出的64位 lineageDigest>",
    "publicAnchors": ["doi:10.1016/0005-1098(83)90046-8"],
    "revealDeadline": "2027-06-30（或：论文发表/专利公开后 30 日内）",
    "dataLicenseOnReveal": "CC-BY-SA-4.0"
  }
  ```
- **立刻获得的好处**：① 零商业机密与隐私泄露风险；② 立刻在公共谱系全图上为你的原创思想锁死一个**公开可验真的首发时间戳（Priority Timestamp）**。

### 第 3 步：成果可公开时，在承诺时限内“延迟展开补齐”
- 等你的论文上线 arXiv/期刊、或专利正式提交/公开后，在约定 `revealDeadline` 内补交脱敏后的完整子图 `my_lineage_sanitized.json`；
- 公共全图自动核对补交子图的 `lineageDigest` 与阶段 2 承诺完全一致后，将你的占位节点平滑展开为完整公开谱系子图，永久保留原始时间戳与 CC BY-SA 4.0 署名！
- **历史不可篡改原则（有错可补正、有新进展可发展，绝不删除覆盖）**：公开展开时，即便你后来有了新的补充实验、或发现原承诺子图里有错误，**也绝不能覆盖或删除原已承诺的提交**——必须先原样展开验证通过原承诺，再通过 `triza-byline` 追加一条链接原 `priorDigest` 的 **`erratum`（补正）** 或 **`extension`（发展）** 记录，让人类思想的真实试错与演进链条完整留存。
- *(若项目最终取消或决定永久保密，也可声明到期放弃展开，占位节点自动归档，绝不强制公开任何私有信息。)*

---

## 模式 B：成果已公开发表（直接 3 步并入全图）

1. **整理脱敏子图**：把已发表论文的核心创新节点（5–15 个）及其关键参考文献（写公开 DOI / arXiv / RFC 编号）整理为 `my_lineage_sanitized.json`；
2. **本机生成回执与交互图自查**：
   ```bash
   node bin/byline-lineage.mjs --in my_lineage_sanitized.json --out my_rollup.json --mode contribution2d --horizon 2030
   node bin/byline-render.mjs  --in my_lineage_sanitized.json --out my_explorer.html --view unified
   ```
   打开 `my_explorer.html` 确认无 API Key、无原始聊天正文、无私人联系方式；
3. **提交 PR / 上传至 `triza.cn`**：仅提交 `my_lineage_sanitized.json` + `my_rollup.json`，系统按 **CC BY-SA 4.0** 自动校验哈希并按 DOI/arXiv/RFC 锚点并入 **TIC 人类思想谱系交互全图**（经自动 CI 与 ≥2 名独立人类审核员复核后合并）。
