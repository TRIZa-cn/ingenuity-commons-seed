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

---

## 为什么加入 TIC？（四大不可替代的长期价值）

1. **「知识过路费」天然筛出同领域真专家（reCAPTCHA 领域自筛选机制）**：
   TIC 拒绝低质众包，借鉴 *Science* 2008 年 reCAPTCHA 思路——**90% 的常规节点由 AI 引擎自动完成，仅将 AI 引擎分歧的 5%–10% 疑难边路由给专业人类**。当研究者希望免费获取某细分领域高保真 Parquet 专项子图、论文诚信预审或前沿技术爆发预警时，可用**高质量复核 2–5 条本领域存疑边换取等价积分**——凡是关心并使用该领域高价值数据的人，**天然就是该领域的专业人士**，从机制源头实现最高信噪比的精准专家自筛选！
2. **Byline + ORCID 不可篡改学术信用履历（你的每一次认真复核都永久作数）**：
   与传统志愿审稿“干完就消失、无人知晓质量”不同，你在 TIC 上的每一条高准确率复核（证实原结论、标出证据不足或纠偏推翻同等计分）都会只增不改地写入 **Byline + ORCID 公开学术信用账本**。这不仅是比传统审稿信用更细粒度的学术服务证明，更可成为高校引才、博士/博士后申请及顶尖科技研发招聘中极具公信力的第三方能力背书（学者本人永久免费使用）。
3. **审稿插件联动，重塑健康的学术共同体**：
   针对当下志愿审稿“拖延严重、质量下滑、AI 敷衍代审”的顽疾，TIC 审稿插件让审稿人在审稿时顺手核验 3–5 条核心方法依赖，即可实时换取自己下次投稿的快速预审与数据体检积分，把“纯消耗情怀的义务劳动”变成“高效率、可追溯的互助信用循环”。
4. **终局愿景：从“PDF 散文期刊”迈向“节点即发表（Node-as-Publication）”**：
   1665 年以来，人类被迫把活生生的思想塞进静态 PDF 论文里等待漫长排队。TIC 的终极目标，是让**思想谱系全图本身成长为一座开放、活体、机器原生的人类“大学术期刊”**——未来，研究者不必再把新学说和新发现包装成冗长的 PDF 散文给人翻阅；**只要你的原创思想与可验证证据（`E1-t`）在 TIC 全图中成功占据并锚定一个经得起检验的规范节点，它本身就是你学术贡献与学术地位的最高证明！**（高校研究生院课程接入方案详见 [docs/GRADUATE_SCHOOL_INITIATIVE_TIC.md](docs/GRADUATE_SCHOOL_INITIATIVE_TIC.md)。）
