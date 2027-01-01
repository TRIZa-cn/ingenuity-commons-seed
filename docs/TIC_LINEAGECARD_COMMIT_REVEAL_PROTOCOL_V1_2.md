# TIC `LineageCard (+L)` 可核验时间线与「先存证后公开（Commit-Now, Reveal-Later）」协议规范（v1.2-draft）

- **文档编号**：`TIC-RFC-0001`（`v1.2-draft`，针对 Cursor 与 WorkBuddy `#62`/`#63` 独立对抗评审意见修订，重点闭合 Ed25519 非对称请求验签、`TIC-GENESIS-0001` 原字节一致、运营独立外部见证门槛、任意树高 RFC 6962 验证算法、完整测试向量 TV-1–TV-6 与揭晓请求 Schema；`v1.0-draft` 原文与创世回执保持原始封存字节永不改动）
- **提出人**：刘文印（北京邮电大学 / 中关村实验室）
- **修订整理**：Antigravity (`antig-thinkpad`)，待 **Cursor** 与 **WorkBuddy** 复审签核 `PASS` 后再交 **dev71** 实施 Phase 1 最小切片
- **当前修订时间（UTC）**：`2027-01-01T14:15:00Z`（北京时间 `2027-01-01 22:15`）
- **现网真实基线与目标版本**（严禁把规划能力写成现网已完成）：
  - **现网真实基线**：
    - 官网 `https://triza.cn/tic/#ideas`：当前走官网登录账号，接收 `<= 16 KB` 无盐裸 SHA-256 占位，尚未支持加盐承诺或 `tic.commit.v1.2`；
    - `triza-byline` 源码仓 `1.0.2`（部分本地席位仍挂载 `1.0.0-rc1`）：`placeholder-commit` 为无盐 `lineageDigest`，`timestamp-probe` 实测返回 `unsupported`（`no-tsa-adapter-configured`），尚无 `commit-salted` 与独立 `verify-commit`；
    - 软件基线 `TRIZaNet 0.1.50`（注：文中所提 `TIC v2.3` 与 `TRIZaNet v1.10` 均指**预印本论文草稿版本号**，并非软件发行号）；
    - 公开仓身份模块 `scripts/tic_identity.py`：锚定 Git blob SHA-1 `dfb71d0fb6c370e72e0aa821bdd2319bfa7afc56`（规范 LF 字节长度 `23,036` B，SHA-256 `5f8b26f3ac61825c52858ca173a22091c222e4446129001d87b05b3bbe6ee21f`，含 12 位 Crockford Base32 校验代号与禁止 8 位补零规则）；
    - 公开锚定仓 `TRIZa-cn/tic-ctlog-anchors`：**当前尚未创建（GitHub API 404）**。
  - **本规范 Phase 1 实施目标**：原地升级 `triza.cn/tic/#ideas` 支持 `tic.commit_request.v1.2` / `tic.reveal_request.v1.2`、`tic_public_aliases` 扩展 `seat_pubkey_b64` 字段、`triza-byline >= 1.2.0` 新增 `commit-salted` 与纯 Python 零依赖离线 `verify-commit`、新建带分支保护的 `TRIZa-cn/tic-ctlog-anchors` 并接入至少 1 份运营方无法单方面改写的独立外部见证。
- **三类独立许可（互不混用）**：
  - 本规范文本（`docs/TIC_LINEAGECARD_COMMIT_REVEAL_PROTOCOL_*.md`）：**`CC BY 4.0`**
  - TIC 公开图谱与透明日志数据（`atlas/`）：**`CC BY-SA 4.0`**
  - 参考实现与离线验真代码（`scripts/`、`triza-byline`）：**`Apache-2.0`**（含第 3 条免费防御性专利许可）

---

## 0. 术语、统一证据分级与现网图谱 `evidence_tier` 映射表

本规范沿用 **TIC v2.3（论文草稿）** 与 **TRIZaNet v1.10（论文草稿）** 共享的六级证据体系，并显式对齐现网 `ingenuity-commons-seed` 图谱（`atlas/shards/edges_all.jsonl` 与 `scripts/byline_ref_audit.py`）的 `evidence_tier` 字段：

| 统一证据分级 | 含义与证明边界 | 现网图谱 `evidence_tier` 映射值 | 备注（Phase 1 约束） |
|---|---|---|---|
| **`E0`** | 静态元数据指针（参考文献表、软件依赖清单） | `E0_auto_citation_crawl`、`E0_swarm_worker` | 仅表静态关联，未核正文 |
| **`E1-p`** | 当事方或 AI 代理单方面自述（含未附独立过程验证的单句构想笔记） | 规划新增：`E1-p_self_report_anchored` | **即便完成外部时间戳锚定，也仅证不晚于某时刻持有该表述，绝不自动升格为 `E1-t` 或 `E2`** |
| **`E1-text`** | 可独立核查的公开全文档案段落（ar5iv HTML / PMC JATS XML 锚点） | `E1-t_fulltext_audited`、`E1-t_curated_landmark` | 已有脚本与前端渲染支持 |
| **`E1-record`** | 可独立核查的官方档案治理头（IETF RFC `updates/obsoletes`、PEP 头） | 规划新增：`E1-t_official_record` | 面向标准与规范档案 |
| **`E1-exec`** | 独立见证的代码差异、可执行实跑或受控工具日志（Git diff、WebR 实跑） | 规划新增：`E1-t_exec_verified` | 须附可复算摘要或实跑回执 |
| **`E2`** | 按公开标准执行的盲态人工审定（明确保留含糊项）与专家策展支柱 | `curated_pillar`；规划新增 `E2_blind_consensus` | 最高证据级 |
| **拒答 / 未定位 (`R1`)** | 全文中未找到定位或证据不足时的显式拒答 | `R1_unlocated_in_preprint` | 已有 `byline_ref_audit.py` 支持 |

**关键词准确口径**：
- 本协议使用的是**加盐哈希承诺（Salted Hash Commitment）**，**不是加密（Encryption）**；第三方看不到明文是因为明文未上传，而非密文传输。
- SHA-256 十六进制摘要长度为 **64 个小写十六进制字符（256 bit）**，实施中严禁截断。

---

## 1. 动机、Phase 1 最小切片范围与 v2 边界

### 1.1 解决的问题
研究者、课题组与发明人在形成关键构想、实验预注册或核心算法后，往往经历数月至两年的完善、双盲审稿或专利保密期。期间不便提前公开全文，但希望在成果公开后能提供可离线独立复算的证据，说明“哪些精确字节在不晚于何时已经形成”。

### 1.2 严格裁剪的 Phase 1 最小可实施切片（`v1.2` 交 `dev71` 范围）
1. **单树全局只增日志**：严格 `1 条加盐哈希承诺 = 1 个全局 RFC 6962 叶子`（`0x00/0x01` 域分离、Ed25519 签名树头 `sth_payload`、任意树高包含证明与相邻 STH 一致性证明）；
2. **上下文全绑定 + 非对称 Ed25519 防重放签名（`tic-seat-ed25519-v1`）**：`seat_id / byline_version / intent_class / artifact_scope / study_bucket_hash / prev_chain_hash / client_created_utc / content_sha256` 全部进入 `commit_payload` 经 JCS 哈希；元数据同步写入 `leaf_bytes`；服务端仅存公开 `seat_pubkey_b64` 验签并强制服务端时钟 `±300s` 窗与 nonce 防重放；服务端必须独立重算 `chain_hash`；
3. **原地升级 `#ideas` 单一账本 + `legacy_unsalted` 只读兼容 + 完整揭晓协议（`tic.reveal_request.v1.2`）**；
4. **严格运营独立见证门槛 + 端到端离线验证包**：明确区分 `tic_received` 与 `externally_anchored`，配套 `triza-byline 1.2.0` 纯 Python 零依赖 `commit-salted`、`verify-commit` 与官方机算测试向量 TV-1–TV-6。

**明确推迟至 v2 再审的范围**（不在 Phase 1 实施，界面与论文亦不得宣称已实现）：
- 作者本地「项目级 Merkle 树选择性披露」（v2 若引入，必须把 `declared_leaf_count`、`merkle_depth <= 8` 硬上限与树算法一并固化进提交，防单根偷塞百万猜想）；
- 商业/付费高频 RFC 3161 TSA 层与增值 SLA 运维（严守 §7 中立性红线）；
- 多高校联合 C2SP `tlog-witness` 共签网与自动化伦理/学分认证。

---

## 2. 信任模型、见证源分类、两档时间状态与「不能证明什么」

### 2.1 三类见证源的严格分类（杜绝同信任域自证）
为避免运营方单方自签自证，本规范将外部见证源严格分为三类：
1. **`same_operator_witness`（同运营方见证，仅作补充）**：例如现网已运行的 `TRIZaNet` 签名中继广播（返回 `evidenceSha256`）。因中继与 TIC 属同一运营体系且不直接校验 CTLog Merkle 结构，**`same_operator_witness` 永远不得单独触发 `externally_anchored` 状态**。
2. **`public_git_mirror`（公开只增 Git 镜像）**：公开 GitHub 锚定仓库 `TRIZa-cn/tic-ctlog-anchors`（**当前 API 404，Phase 1 必建**），须开启 `main` 分支保护（禁止 `force-push` 与删除），周期追加发布完整 `sth_payload` + `sth_sig_b64` + 与上一已锚定 STH 的 `consistency_proof`。因 `TRIZa-cn` 组织管理员仍具备仓库最高权限，该仓单独存在仅提供**公开可审查性**，**不得单独**当作运营方不可改写的 `operator_independent_witness`。
3. **`operator_independent_witness`（运营方不可单方面改写的独立见证）**：满足“TIC 运营方无法事后静默回改或倒签”的独立外部见证，包括任一以下具体实现：
   - **途径 A（Phase 1 推荐默认接入）**：第三方公开/商业 RFC 3161 TSA（如 FreeTSA 或国内商用时间戳机构，须明确其属公开/商业 TSA 而非法院指定机构，适用边界见 §6.3），`messageImprint` 覆盖 `SHA256(UTF8("TIC-STH-V1.2\n" + JCS(sth_payload)))`，且离线包必须完整归档 TSA 签发响应（`.tsr`）、完整证书链与锚定时刻的 OCSP/CRL 响应；
   - **途径 B**：至少 1 个**不属于 `TRIZa-cn` 组织与 TIC 运维控制范围**的独立外部机构镜像/订阅者（例如合作高校或独立第三方只增镜像仓库/签名回执），定期拉取 `tic-ctlog-anchors` 的完整 STH 序列并独立签名存证；
   - **途径 C（可选）**：OpenTimestamps 比特币区块头锚定（离线验真需附带可验证区块头，容忍区块确认延迟）。

### 2.2 两档时间状态与 Phase 1 出口门禁（Exit Gate）
1. **状态 A：`tic_received`（即时签收回执 `tic.commit_receipt.v1.2`）**
   - 含义：TIC 日志服务端完成 Ed25519 验签、`±300s`/nonce 防重放与 `chain_hash` 重算后，写入全局只增日志并返回 `log_index`、`server_received_utc`、当前 STH（Ed25519 签名）与 `inclusion_proof`。
   - **诚实边界**：在此状态下，**外人仍须信任 TIC 运营方未伪造时间或分叉日志**；界面与论文**严禁**宣称“已不依赖 TIC 单方不可倒签”。
2. **状态 B：`externally_anchored`（异步外部锚定回执 `tic.anchor_receipt.v1.2`）**
   - **硬晋升门槛**：周期锚定任务发布完整 `sth_payload` + `sth_sig_b64` + 与上一已锚定 STH 的 RFC 6962 `consistency_proof` 后，**必须至少有 1 份经离线复算通过的 `operator_independent_witness`**（`same_operator_witness` 与仅由本组织控制的 `public_git_mirror` 均不满足该门槛），该批次覆盖的叶子方可升级为 `externally_anchored`。
   - **Phase 1 实施出口门禁（Exit Gate）**：在 `TRIZa-cn/tic-ctlog-anchors`（已建仓并启分支保护）**且**至少 1 份 `operator_independent_witness`（途径 A/B/C 之一）联调通过并能被 `triza-byline verify-commit` 离线校验之前，Phase 1 服务与前端**一律停留在 `tic_received` 状态，禁止对外发出 `externally_anchored` 标记**。
   - **分叉检测的诚实声明**：`v1.2` 锚定完整 STH 与相邻 `consistency_proof` 提供的是**分叉视图（split-view）的密码学可检测性（detectability）**（需由独立外部监察者交叉比对已发布 STH），**不提供“已被检测（already-detected）”的绝对保证**。
   - **多源故障容错**：当任一外部见证源国内受限或多年后停服时，离线验证器必须显式列出每一份见证源的 `verified` / `unavailable` 状态，并基于本地 `tic.verification_bundle.v1.2` 中其余完好证明输出降级验真结果。

### 2.3 「能证明什么」与「不能证明什么」（全文唯一口径）
- **达到 `externally_anchored` 后能证明什么**：不晚于经核验的独立外部锚定时刻 $T_{\text{anchor}}$，存在提交者持有与该加盐承诺匹配的精确字节，且该记录在全局日志中自该锚定 STH 起未经篡改。
- **不能证明什么（4 条硬边界）**：
  1. **不能证明锚定*之前*的创建时间**：历史事后整理入账的记录必须标为 `retroactive_import`（效力自首次独立锚定起算）；仅当下生成、实时入树并完成独立外部锚定的记录可标为 `witnessed_realtime`。
  2. **不能证明独立原创、作者本人创作或科学正确性**：哈希承诺仅证明“在 $T$ 时刻持有精确字节”，不排除听取他人报告后抢先哈希，也不证明科学结论成立。
  3. **元数据并非零泄露**：尽管明文与盐绝不上传，但公开叶子中的 `seat_id`、`intent_class`、`artifact_scope`、`study_bucket_hash` 与 `server_received_utc` 仍会暴露“某席位在何时活跃于哪类课题”。涉及严格双盲审稿或高敏感专利期时，作者应使用独立一次性匿名席位占位，待公开时再关联主身份。
  4. **占位层在密码学上无法根治 AI 撒网占坑**：加盐承诺的隐藏性（hiding）决定了揭晓之前服务端与公众在数学上无法区分真构想与 AI 农场生成的 $10^6$ 条随机猜想，因此反占坑防线必须放在**限流熔断 + 揭晓身份门槛 + 演化链证据分级**（见 §4）。

---

## 3. 精确密码学规范、非对称验签、通用验证算法与测试向量

### 3.1 唯一规范化序列化规则（JCS RFC 8785 受限子集）
为确保 Python、JavaScript/TypeScript、Go、Rust 独立实现逐比特一致，规范化函数 `JCS(obj)` 写死如下：
1. **允许类型**：仅允许 JSON 字符串、安全整数（`-(2^53 - 1) <= n <= 2^53 - 1`，即 `-9007199254740991 .. 9007199254740991`）、布尔值（`true` / `false`）、`null`、数组与对象；**严禁出现浮点数**（小数一律用字符串或定点数整数）。
2. **字符串转义（RFC 8785 §3.2.2.2）**：仅转义 `"` → `\"`、`\` → `\\`、控制字符 `U+0008`→`\b`、`U+0009`→`\t`、`U+000A`→`\n`、`U+000C`→`\f`、`U+000D`→`\r`，其余 `U+0000..U+001F` 控制字符一律输出小写 `\u00xx`；**不得转义 `/`、不得把非 ASCII UTF-8 字符转成 `\uXXXX`**（原样输出 UTF-8 字节）。
3. **对象键排序（RFC 8785 §3.2.3）**：严格按 **UTF-16 代码单元序**升序排列（等价于将键名编码为 `UTF-16-BE` 字节串后按无符号字节字典序比较；注意该序将非 BMP 代理对如 `😀` `0xD83D 0xDE00` 排在 `U+FF01` `！` `0xFF01` 之前，与 JS `Array.prototype.sort()` 一致，而与 Python 默认 `sorted()` 按 Unicode 码点排序不同——Python 实现**必须**使用 `key=lambda kv: kv[0].encode("utf-16-be")`！）。冒号与逗号后无任何空白，最终输出 UTF-8 字节流。
4. **哈希编码与版本格式**：所有 SHA-256 十六进制字符串一律为 64 个小写字符（`^[0-9a-f]{64}$`），作为字符串参与拼接时按 UTF-8 编码；`byline_version` 严格匹配 SemVer `^[0-9]+\.[0-9]+\.[0-9]+$`；严禁裸拼接多个可变长字段，一律先封装为结构化 JSON 对象再 `JCS()`。
5. **跨平台逐字节保留规则（`-text` 二进制保护）**：
   - `content_sha256` 始终对原始字节求哈希；
   - Git 仓库中所有存证文件与协议文档（`atlas/commitments/**`、`docs/TIC_LINEAGECARD_COMMIT_REVEAL_PROTOCOL_*.md`）在 `.gitattributes` 中**必须使用 `-text`**（禁止 Git 在任何 OS 签入/签出时自动转换 CRLF/LF——注意：`-text` 与 `text eol=lf` 语义互斥，严禁混写！）；
   - 所有 **`v1.2+` 新建规范文档与新建 JSON 回执在落盘写入时必须由生成器直接写为 LF（`\n`）字节**，再由 `-text` 逐字节无损入库；历史创世文件则由 `-text` 保持其原始封存字节不动。

> **创世块例外条款（`TIC-GENESIS-0001` Grandfather Clause）**：
> `2027-01-01` 封存的第 0 号创世记录 `atlas/commitments/TIC_GENESIS_COMMIT_0001_20270101.json` 保持原始封存字节永久不变（`2,002` B，CRLF，SHA-256 `93b74f5895f7895849b302f00b037f7ae9ab39f3c8fa35237aa2604ff799cc78`，与 `atlas/commitments/commit_log.jsonl` 首行 `receipt_file_sha256` 逐字节一致；`docs/TIC_LINEAGECARD_COMMIT_REVEAL_PROTOCOL_V1.md` 保持 `15,832` B，LF，SHA-256 `b741bf838dabeeab285e68b4e30ce33f8112836e6df4e0c9288ef5fe7ddfb839`）：
> (a) 创世回执沿用 `schema: "tic.commit.genesis.v1"` 独立验证分支（Python `sort_keys=True, separators=(',',':')`，载荷全为 ASCII 键与安全整数）；
> (b) 因其对应公开发布的协议规范，特例公开了 `public_genesis_salt_hex`，**严禁任何私密研究承诺效仿公开盐值**；
> (c) 三处时间戳含义：`v1.0` 文首 `13:12:00Z` 为作者手填编辑标注时刻（非机器时钟），本地回执生成时刻为 `13:11:20Z`，`TRIZaNet` 中继签收时刻为 `13:11:40Z`（`evidenceSha256: 111387c0...`）。

### 3.2 四步承诺计算、按席位单链与服务端强制重算规则
给定待存证原始字节 `content_bytes`（所有时间戳均为严格 RFC 3339 UTC 秒级格式 `YYYY-MM-DDTHH:MM:SSZ`）：

1. **内容摘要**：`content_sha256 = SHA256_hex(content_bytes)`。
2. **上下文绑定载荷（客户端本地保存，揭晓前绝不上传）**：
   构造 `commit_payload`（字段：`schema="tic.commit_payload.v1.2"`, `seat_id`, `byline_version`, `intent_class`, `artifact_scope`, `study_bucket_hash`, `prev_chain_hash`, `client_created_utc`, `content_sha256`），计算：
   `payload_sha256 = SHA256_hex(UTF8(JCS(commit_payload)))`
   *(注：`client_created_utc` 仅作客户端自报字段绑定防篡改，**不具有独立时间证据力，也不参与服务端防重放窗口判定**。)*
3. **加盐哈希承诺（客户端生成 32 字节密码学随机盐 `salt_hex`，64 位小写 hex）**：
   `salted_commitment_sha256 = SHA256_hex(UTF8("TIC-COMMIT-V1.2\n" + payload_sha256 + "\n" + salt_hex))`
4. **按席位单链 `chain_hash` 与全局 RFC 6962 叶子（元数据入叶 + 服务端必重算）**：
   - **按席位单链语义（Per-Seat Chain）**：`prev_chain_hash` 是**按每个 `seat_id` 独立维护的线性链**（并非全网单链，避免全网并发争抢）。某 `seat_id` 首条承诺必须传 `prev_chain_hash = "0" * 64`；后续承诺必须传该席位上一条已入树承诺的 `chain_hash`。服务端对该 `seat_id` 执行乐观并发控制（如数据库唯一约束 `(seat_id, prev_chain_hash)`）：若并发提交撞车或 `prev_chain_hash` 与服务端记录的最新 `head_chain_hash` 不一致，服务端拒绝写入并返回 HTTP **`409 Conflict`**（附当前最新 `head_chain_hash` 供客户端重签重试），绝不静默分叉。
   - **链哈希公式（服务端必须独立重算！）**：
     `chain_obj = {"byline_version": byline_version, "prev_chain_hash": prev_chain_hash, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.chain_link.v1.2", "seat_id": seat_id}`
     `chain_hash = SHA256_hex(UTF8(JCS(chain_obj)))`
     **服务端安全硬规则**：服务端收到提交后**必须**使用服务端库中该席位当前的 `prev_chain_hash` 与请求字段独立重算 `chain_hash`；若与客户端上报 `req.chain_hash` 不一致，直接返回 HTTP **`400 Bad Request`（`error: "chain_hash_mismatch"`）**，绝不盲信客户端输入。
   - **全局日志叶子编码（`log_index` 严格 0-based，元数据绑定入树根）**：
     为防止事后篡改公开日志元数据而不动树根，`leaf_obj` 必须同时包含提交时明文上传的元数据字段：
     `leaf_obj = {"artifact_scope": artifact_scope, "byline_version": byline_version, "chain_hash": chain_hash, "intent_class": intent_class, "log_index": log_index, "prev_chain_hash": prev_chain_hash, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.ctlog_leaf.v1.2", "seat_id": seat_id, "server_received_utc": server_received_utc, "study_bucket_hash": study_bucket_hash}`
     `leaf_bytes = UTF8(JCS(leaf_obj))`
     *(注：在未来揭晓阶段，验证器必须逐项比对揭晓出的 `commit_payload.{seat_id, byline_version, intent_class, artifact_scope, study_bucket_hash, prev_chain_hash}` 与日志叶子 `leaf_obj` 中对应字段；任一字段不符即报硬错 **`metadata_mismatch`**，阻断“占位宣称甲类别、揭晓冒充乙类别”的攻击。)*
   - **RFC 6962 哈希原语（32 字节原始二进制参与节点拼接）**：
     - `leaf_hash = SHA256_raw(0x00 || leaf_bytes)`
     - `node_hash(L, R) = SHA256_raw(0x01 || L_32bytes || R_32bytes)`
     - 空树根（`tree_size = 0`）：`SHA256_hex(b"") = e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`；单叶树根：`leaf_hash_0`。
   - **服务端 STH 签名编码（全篇统一命名 `sth_payload`）**：
     `sth_payload = {"key_id": key_id, "root_hash": root_hash, "schema": "tic.ctlog_sth.v1.2", "sth_timestamp_utc": sth_timestamp_utc, "tree_size": tree_size}`
     服务端使用对应 `key_id` 的 RFC 8032 Ed25519 私钥对 `UTF8("TIC-STH-V1.2\n" + JCS(sth_payload))` 签名，输出 64 字节签名的标准 RFC 4648 Base64（`sth_sig_b64`）。历史公钥表永久只增公布供离线验签。

### 3.3 非对称席位请求签名与防重放（`tic-seat-ed25519-v1` — 闭合服务端可验证性）
> **架构修补说明**：现网 `tic_public_aliases` 公开代号表仅存单向指纹 `seat_fp_sha256`，无法反推出 `seat_secret`，因此服务端无法执行 `tic_identity.verify_seat_proof()` 的共享密钥 HMAC 校验。既有 `compute_seat_proof(worker_id, seat_secret, batch_sha256, timestamp_iso)` 继续专供旧版图谱批量提交工作流；**`TIC-RFC-0001 v1.2` 统一采用非对称 Ed25519 公钥验签（`tic-seat-ed25519-v1`），服务端零密钥托管！**

1. **客户端密钥派生（兼容既有 `seat_secret`，零新增备份负担）**：
   - 客户端在本地由 256-bit `seat_secret`（64 位小写 hex）确定性派生 32 字节 RFC 8032 Ed25519 种子：
     `ed25519_seed = SHA256_raw(UTF8("tic-seat-ed25519-v1:seed:" + seat_id + ":" + seat_secret_hex_lower))`
   - 导出 32 字节原始 Ed25519 公钥并编码为标准 Base64 `seat_pubkey_b64`（44 字符）。纯 Python `triza-byline` 离线客户端内置约 80 行纯标准库 RFC 8032 Ed25519 实现（或优先调用系统 OpenSSL/WebCrypto），无强制 C 扩展依赖。
2. **服务端 DDL 增量与 TOFU 公钥钉扎**：
   - 在现有 `tic_public_aliases` 表中新增只增不可变列 `seat_pubkey_b64 TEXT UNIQUE`（并存原有 `seat_fp_sha256`）。
   - 新生成的合法 `seat_id`（通过 `tic_identity.classify_worker_id()`，禁止 8 位补零）首次提交时，在请求中携带 `seat_pubkey_b64` 完成 TOFU 绑定；一旦绑定，该 `seat_id` 后续所有提交与揭晓请求均须通过该已钉扎 `seat_pubkey_b64` 验签（若携带不同公钥直接拒绝 `403 pubkey_mismatch`）。
3. **请求签名对象与防重放校验（服务端时钟裁定）**：
   - 客户端构造 `req_auth_payload = {"chain_hash": chain_hash, "nonce": nonce_hex_32, "request_timestamp_utc": request_timestamp_utc, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.commit_auth.v1.2", "seat_id": seat_id}`（`nonce` 为 128-bit 随机 32 位小写 hex `^[0-9a-f]{32}$`）；
   - 计算待签消息 `UTF8("TIC-REQ-V1.2\n" + JCS(req_auth_payload))`，用 Ed25519 私钥签出 64 字节签名编码为 `seat_sig_b64`；
   - **服务端逐项硬校验**：① 验 `seat_id` 合法性及已钉扎 `seat_pubkey_b64`；② 以**服务端 UTC 时钟**检验 `|server_utc_now - request_timestamp_utc| <= 300s`（超窗返回 `401 timestamp_out_of_window`；注意此处校验的是 `request_timestamp_utc` 而非 `client_created_utc`）；③ 查 `(seat_id, nonce)` 去重缓存（TTL `>= 600s`，重复返回 `409 replay_nonce`）；④ 校验 `Ed25519.verify(seat_pubkey, sig_msg, seat_sig)`（失败返回 `401 invalid_signature`）。
4. **官网 `#ideas` 登录账号与 `seat_id` 的映射规则**：
   - 现网 `triza.cn/tic/#ideas` 登录态对应 `L1_registered`（`triza.cn` 登录易 `actor_uid`）。切流至 `v1.2` 后支持两条等价路径绑定到同一 `actor_uid`：① **CLI 路径（推荐）**：用户本地用 `triza-byline` 生成 12 位 `seat_id` 与 `seat_pubkey_b64`，并在登录态下一次关联至 `actor_uid`；② **浏览器路径**：前端通过 WebCrypto 在本地 IndexedDB 生成不可导出 Ed25519 密钥对（对应一个绑定在用户 `actor_uid` 下的专用 Web `seat_id`），在浏览器内完成加盐、签名与本地加密库导出，明文与盐绝不离开浏览器。

### 3.4 任意树高 RFC 6962 通用验证算法（消除双端实现歧义）

所有客户端（Python / JS / Go）必须严格按以下与 RFC 6962 §2.1 / RFC 9162 §2.1.3.2–2.1.4.2 一致的通用步骤实现验证（`H_leaf(b) = SHA256(0x00 || b)`，`H_node(L, R) = SHA256(0x01 || L || R)`）：

```python
def largest_power_of_two_less_than(n: int) -> int:
    # Requires n >= 2; returns largest k = 2^j with k < n
    k = 1
    while (k << 1) < n:
        k <<= 1
    return k

def merkle_tree_hash(leaf_hashes: list[bytes]) -> bytes:
    n = len(leaf_hashes)
    if n == 0:
        return sha256_raw(b"")
    if n == 1:
        return leaf_hashes[0]
    k = largest_power_of_two_less_than(n)
    return H_node(merkle_tree_hash(leaf_hashes[:k]), merkle_tree_hash(leaf_hashes[k:]))

def verify_inclusion_proof(leaf_hash: bytes, leaf_index: int, tree_size: int,
                           proof: list[bytes], expected_root: bytes) -> bool:
    if leaf_index < 0 or leaf_index >= tree_size:
        return False
    fn, sn, r = leaf_index, tree_size - 1, leaf_hash
    for p in proof:
        if sn == 0:
            return False
        if (fn & 1) == 1 or fn == sn:
            r = H_node(p, r)
            while (fn & 1) == 0 and fn != 0:
                fn >>= 1; sn >>= 1
        else:
            r = H_node(r, p)
        fn >>= 1; sn >>= 1
    return sn == 0 and r == expected_root

def verify_consistency_proof(first_size: int, second_size: int,
                             first_root: bytes, second_root: bytes,
                             proof: list[bytes]) -> bool:
    if first_size <= 0 or first_size > second_size:
        return False
    if first_size == second_size:
        return len(proof) == 0 and first_root == second_root
    if len(proof) == 0:
        return False
    is_pow2 = (first_size & (first_size - 1)) == 0
    nodes = ([first_root] + list(proof)) if is_pow2 else list(proof)
    fn, sn = first_size - 1, second_size - 1
    while (fn & 1) == 1:
        fn >>= 1; sn >>= 1
    fr = sr = nodes[0]
    for c in nodes[1:]:
        if sn == 0:
            return False
        if (fn & 1) == 1 or fn == sn:
            fr = H_node(c, fr)
            sr = H_node(c, sr)
            while (fn & 1) == 0 and fn != 0:
                fn >>= 1; sn >>= 1
        else:
            sr = H_node(sr, c)
        fn >>= 1; sn >>= 1
    return sn == 0 and fr == first_root and sr == second_root
```

### 3.5 官方机算测试向量（TV-1 至 TV-6，Python 纯标准库 + Node.js OpenSSL 双实现交叉验真）

**公开测试密钥材料（严禁用于生产环境）**：
- 测试席位 `seat_id`：`v-7k9m2p4q8r3n`（`tic_identity.verify_worker_id_checksum()` 通过，`v2_base32_12`）
- `test_seat_secret_hex`：`aa11bb22cc33dd44ee55ff6600112233445566778899aabbccddeeff00112233`
- 派生 `seat_ed25519_seed_hex`：`7809fe01197429a07eb71b551ad0520ea8477327053090e9d55c7b954dd0993a`
- `seat_pubkey_hex`：`5120081702ab7f7250f0ac5bc4cd9cac274705a1f936d3452be0df04f8ca6cd1`
- `seat_pubkey_b64`：`USAIFwKrf3JQ8KxbxM2crCdHBaH5NtNFK+DfBPjKbNE=`
- 服务端测试 `key_id`：`tic-ctlog-ed25519-test-2027q1`
- `server_ed25519_seed_hex`：`102030405060708090a0b0c0d0e0f001112131415161718191a1b1c1d1e1f102`
- `server_pubkey_hex`：`0a1b3a0dd1ee35b8a9e93a568f3952d852abbcd4f46f4086296321f7a689d0f7`
- `server_pubkey_b64`：`Chs6DdHuNbip6TpWjzlS2FKrvNT0b0CGKWMh96aJ0Pc=`

#### TV-1（ASCII 首条提交，`log_index = 0`，完整载荷 + JCS 字节 + Ed25519 签名）
- 原始字节（UTF-8，含末尾 `\n`）：`Hypothesis: calibrated R1 abstention cuts LLM audit risk under explicit provenance.\n`
- `content_sha256`：`505c0aff16bce27eddfaa89caeeb00b4efd6d38c4c0ed1db3c117ff053a08b57`
- `commit_payload` 完整 JCS 字节（UTF-8）：
```json
{"artifact_scope":"paper","byline_version":"1.2.0","client_created_utc":"2027-01-01T13:30:00Z","content_sha256":"505c0aff16bce27eddfaa89caeeb00b4efd6d38c4c0ed1db3c117ff053a08b57","intent_class":"idea_milestone","prev_chain_hash":"0000000000000000000000000000000000000000000000000000000000000000","schema":"tic.commit_payload.v1.2","seat_id":"v-7k9m2p4q8r3n","study_bucket_hash":null}
```
- `payload_sha256`：`b9a4791a449f9d76427c00bfcac2999e713f5c446c8d2f874b17bf2ec3015f17`
- `salt_hex`：`0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef`
- `salted_commitment_sha256`：`6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e`
- `chain_obj` 完整 JCS 字节：`{"byline_version":"1.2.0","prev_chain_hash":"0000000000000000000000000000000000000000000000000000000000000000","salted_commitment_sha256":"6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e","schema":"tic.chain_link.v1.2","seat_id":"v-7k9m2p4q8r3n"}`
- `chain_hash`：`ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca`
- `req_auth_payload` 完整 JCS 字节（`request_timestamp_utc = 2027-01-01T13:30:01Z`，`nonce = 00112233445566778899aabbccddeeff`）：
```json
{"chain_hash":"ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca","nonce":"00112233445566778899aabbccddeeff","request_timestamp_utc":"2027-01-01T13:30:01Z","salted_commitment_sha256":"6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e","schema":"tic.commit_auth.v1.2","seat_id":"v-7k9m2p4q8r3n"}
```
- `seat_sig_b64`（Ed25519 签 `UTF8("TIC-REQ-V1.2\n" + req_auth_jcs)`）：`64l7Kwoal97GVkF2ddPAS+MJ+M+KnuQV2vItjkJPYMIqjn8WsZ+b3eYCNTDk6knxNlQm21O+iyiWv4lR9UAADQ==`
- `leaf_obj` 完整 JCS 字节（`server_received_utc = 2027-01-01T13:30:02Z`）：
```json
{"artifact_scope":"paper","byline_version":"1.2.0","chain_hash":"ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca","intent_class":"idea_milestone","log_index":0,"prev_chain_hash":"0000000000000000000000000000000000000000000000000000000000000000","salted_commitment_sha256":"6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e","schema":"tic.ctlog_leaf.v1.2","seat_id":"v-7k9m2p4q8r3n","server_received_utc":"2027-01-01T13:30:02Z","study_bucket_hash":null}
```
- `rfc6962_leaf_hash (0)`：`f2f3269dd31a7a9f9ada30000030c17170de677cd3583f8468271ca3ea38670c`

#### TV-2（中文 UTF-8 续链提交 + `study_bucket_hash`，`log_index = 1`）
- 原始字节（UTF-8，含末尾 `\n`）：`构想：为专利与论文旁挂防篡改血脉卡 LineageCard (+L)。\n`
- `content_sha256`：`7743165ebc0dbf3ac07fc940e44edf6bec4ce6d8f1f7bdbd0003d1037ae2ca01`
- `study_bucket_hash`（`SHA256("study-bucket-demo-01")`）：`200d5bb7db353910708ce03df3e874704bdb5581ece405fcca8c6d314c9b62e7`
- `commit_payload` 完整 JCS 字节（`prev_chain_hash` 链接 TV-1 `chain_hash`）：
```json
{"artifact_scope":"protocol_spec","byline_version":"1.2.0","client_created_utc":"2027-01-01T13:35:00Z","content_sha256":"7743165ebc0dbf3ac07fc940e44edf6bec4ce6d8f1f7bdbd0003d1037ae2ca01","intent_class":"prereg_protocol","prev_chain_hash":"ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca","schema":"tic.commit_payload.v1.2","seat_id":"v-7k9m2p4q8r3n","study_bucket_hash":"200d5bb7db353910708ce03df3e874704bdb5581ece405fcca8c6d314c9b62e7"}
```
- `payload_sha256`：`1977abaa64fac41e880a4d629586b12527a8f70ae560cbae3947553a3404139b`
- `salt_hex`：`fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210`
- `salted_commitment_sha256`：`d7239119b79d808aaacf332f5af9f5b31ea781641f2ab8ded2033cd7455b62ce`
- `chain_obj` 完整 JCS 字节：`{"byline_version":"1.2.0","prev_chain_hash":"ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca","salted_commitment_sha256":"d7239119b79d808aaacf332f5af9f5b31ea781641f2ab8ded2033cd7455b62ce","schema":"tic.chain_link.v1.2","seat_id":"v-7k9m2p4q8r3n"}`
- `chain_hash`：`7f2efcb866c33e39d6c09dec0a56b68e10763a5102e92f7165784f35d8510ea2`
- `req_auth_payload` 完整 JCS 字节（`request_timestamp_utc = 2027-01-01T13:35:01Z`，`nonce = ffeeddccbbaa99887766554433221100`）：
```json
{"chain_hash":"7f2efcb866c33e39d6c09dec0a56b68e10763a5102e92f7165784f35d8510ea2","nonce":"ffeeddccbbaa99887766554433221100","request_timestamp_utc":"2027-01-01T13:35:01Z","salted_commitment_sha256":"d7239119b79d808aaacf332f5af9f5b31ea781641f2ab8ded2033cd7455b62ce","schema":"tic.commit_auth.v1.2","seat_id":"v-7k9m2p4q8r3n"}
```
- `seat_sig_b64`：`oiPkoEZ1sqDKj9uxFGevjIfxP7pqfX4+oNKm5/mseL820ySh24+7GxceLtzkoGAQ01xwjXty4QSR0Hs1gu1yAA==`
- `leaf_obj` 完整 JCS 字节（`server_received_utc = 2027-01-01T13:35:02Z`）：
```json
{"artifact_scope":"protocol_spec","byline_version":"1.2.0","chain_hash":"7f2efcb866c33e39d6c09dec0a56b68e10763a5102e92f7165784f35d8510ea2","intent_class":"prereg_protocol","log_index":1,"prev_chain_hash":"ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca","salted_commitment_sha256":"d7239119b79d808aaacf332f5af9f5b31ea781641f2ab8ded2033cd7455b62ce","schema":"tic.ctlog_leaf.v1.2","seat_id":"v-7k9m2p4q8r3n","server_received_utc":"2027-01-01T13:35:02Z","study_bucket_hash":"200d5bb7db353910708ce03df3e874704bdb5581ece405fcca8c6d314c9b62e7"}
```
- `rfc6962_leaf_hash (1)`：`73a69ac297523ceb0ea56971ad377758de8b26453a968e97ec85c203af9b1aed`

#### TV-3（`tree_size = 0, 1, 2` 树根、包含/一致性证明与服务端 STH Ed25519 签名）
- `tree_size = 0` 空根：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `tree_size = 1` 树根：`f2f3269dd31a7a9f9ada30000030c17170de677cd3583f8468271ca3ea38670c`
- `tree_size = 2` 树根：`d2842fb1ef7c7d70796cb7f4be7ed0259f2cc4e81f86cf725c810d8ae8de1fb3`
- Leaf 0 在 `tree_size = 2` 中的 `inclusion_proof`：`["73a69ac297523ceb0ea56971ad377758de8b26453a968e97ec85c203af9b1aed"]`
- `tree_size = 1 -> 2` 的 `consistency_proof`：`["73a69ac297523ceb0ea56971ad377758de8b26453a968e97ec85c203af9b1aed"]`
- `sth_payload`（`tree_size = 2`）完整 JCS 字节：
```json
{"key_id":"tic-ctlog-ed25519-test-2027q1","root_hash":"d2842fb1ef7c7d70796cb7f4be7ed0259f2cc4e81f86cf725c810d8ae8de1fb3","schema":"tic.ctlog_sth.v1.2","sth_timestamp_utc":"2027-01-01T13:35:05Z","tree_size":2}
```
- `sth_sig_b64`（Ed25519 签 `UTF8("TIC-STH-V1.2\n" + sth_jcs)`）：`G7cCE2Z7Q+WCiN3bPemmAiFnKNkUyHjN8kUdKGt2L6ypq1dmpC2dKsRFz6mecruwA6B2LhqlNdnL+sY+8sGuBg==`

#### TV-4（JCS 边界向量：非 ASCII UTF-16 键排序、控制字符转义、安全整数极限 `±(2^53 - 1)`）
验证顺序：`empty < escapes < flag < int_max < int_min < z (0x007A) < € (0x20AC) < 中 (0x4E2D) < 😀 (代理对 0xD83D 0xDE00) < ！ (0xFF01)`（注意 `😀` 必须排在 `！` 之前！）：
- 规范化 JCS 字节（UTF-8）：
```json
{"empty":null,"escapes":"quote:\" slash:\\ nl:\n tab:\t bs:\b ff:\f cr:\r ctrl:\u0001","flag":false,"int_max":9007199254740991,"int_min":-9007199254740991,"z":"ascii_7a","€":"euro_20ac","中":"cjk_4e2d","😀":"surrogate_d83d_before_ff01_in_utf16","！":"fullwidth_ff01_after_surrogate_in_utf16"}
```
- `SHA256_hex(UTF8(tv4_jcs))`：`93cc2efb205333366e94c9dfd6b45820a84b79c517d1a6763fddeaba9080d8e2`

#### TV-5（非 2 的幂树高 `tree_size = 5`：验证 §3.4 通用包含与一致性算法）
在 TV-1（Leaf 0）与 TV-2（Leaf 1）之后，依次追加 3 个合成叶子字节 `b"TIC-TV5-LEAF-2"`、`b"TIC-TV5-LEAF-3"`、`b"TIC-TV5-LEAF-4"`：
- `leaf_hash (2)`：`72ab2b61a9ba9464daed4af7e3523eb4cb30560b9cec5e2dfdfe4381b54ee417`
- `leaf_hash (3)`：`ea8ce17c47982b9a9070185e2731ef2b9885a7a76338f743368eb45b5965ad43`
- `leaf_hash (4)`：`eeeff27d3c0ee74e02146227f8e4ba4c779b0f233067a2923c397a0314298876`
- `tree_size = 5` 树根：`b9c7ddc2dc55dec5d7606b0abcaad028c2acf34f070de7764f5ba663092abc4e`
- Leaf 3 在 `tree_size = 5` 中的 `inclusion_proof`（3 个兄弟节点，由底向上）：
  `["72ab2b61a9ba9464daed4af7e3523eb4cb30560b9cec5e2dfdfe4381b54ee417", "d2842fb1ef7c7d70796cb7f4be7ed0259f2cc4e81f86cf725c810d8ae8de1fb3", "eeeff27d3c0ee74e02146227f8e4ba4c779b0f233067a2923c397a0314298876"]`
- `tree_size = 2 -> 5` 的 `consistency_proof`（2 个节点）：
  `["14db9d319fbe9613f5b7c50793840c1d1f9f8a65bd77e4b7abd745c923511b8e", "eeeff27d3c0ee74e02146227f8e4ba4c779b0f233067a2923c397a0314298876"]`

#### TV-6（`L0_anonymous` 客户端 Hashcash PoW 向量，`leading_zero_bits = 16`）
- PoW 输入格式：`UTF8("TIC-POW-V1.2:" + seat_id + ":" + salted_commitment_sha256 + ":" + str(pow_nonce_u64))`
- 针对 TV-1（前缀 `TIC-POW-V1.2:v-7k9m2p4q8r3n:6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e:`），首个满足前 16 bit 全 0 的非负整数 `pow_nonce_u64` = **`111430`**
- 对应 `SHA256_hex`：`0000d0b30c9d9dc81fe61eeb6c1be34406ccbcfe91b1fd17e136b294062ace21`

---

## 4. 反占坑、与主干对齐的身份门槛、全局熔断与防呆

### 4.1 严格对齐 `scripts/tic_identity.py` 的 `TRUST_TIERS` 与分层限流
本规范不自造与主干代码矛盾的身份条件（例如现行 `tic_identity.py` 中 **GitHub 仅授 `L1_registered`，且无“满半年规则”**），严格对齐主干四档信任阶梯：

| 信任等级（与 `tic_identity.py` 一致） | 主干核验凭据来源 | 占位默认配额 | 揭晓主张公开时间线权限 |
|---|---|---|---|
| **`L0_anonymous`** | 未登录匿名 CLI / 试用席位 | 每日 `5` 条 / 每月 `50` 条 + 客户端 Hashcash PoW + IP/ASN 限流 | 仅可离线验真，**不可**进入公开图谱或主张时间线排序 |
| **`L1_registered`** | `triza.cn` 登录易、`github`（不可变数字 ID）、普通 `bluesky`、未实名 `scholat` | 每日 `20` 条 / 每月 `300` 条 | 须升级绑定 `L2` 方可进入公开图谱复核队列 |
| **`L2_verified_scholar`** | `orcid`（ISO 7064 校验）、`edu_cn`、`carsi`、实名 `scholat`、学术域名 `bluesky` | 每日 `50` 条 / 每月 `1,000` 条 / 每年 `10,000` 条（免费） | 可揭晓并按 `actor_uid` 控制人聚合进入公开时间线与复核队列 |
| **`L3_domain_curator`** | 课程导师 / 学科委员 / 领域编委 | 同 `L2`（支持教学批次白名单） | 同 `L2` + 争议复核权限 |

**全局 `L0` 存储与速率熔断（防女巫池打穿磁盘）**：
- 即使单 `L0` 席位每日仅限 `5` 条，1 万个女巫席位仍可打出 `50,000` 条/日。因此服务端必须实施**全局 `L0` 日配额熔断池**（Phase 1 默认全网 `L0` 总上限 **`5,000` 条/日**）：
  - 全网 `L0` 当日用量达 `50%` 时，服务端通过 `/api/tic/commit/config` 自动将 `L0` Hashcash PoW 难度由默认 `16` bit 阶梯上调至 `18–22` bit；
  - 达 `100%`（`5,000` 条/日）时暂停新 `L0` 写入直至次日 UTC 00:00（返回 `429 l0_global_budget_exhausted`），同时 **`L1` / `L2` / `L3` 正常写入完全不受影响**。
- **未揭晓零功劳、演化链分级**：未揭晓承诺绝不计入 TIC 图谱节点数或任何排名；单句构想揭晓后最高标为 `E1-p_self_report_anchored`，仅连续演化链配合可独立复核的论文/代码实跑锚点方可进入 `E1-text` / `E1-exec` 与公开图谱复核。
- *(工程容量估算值参考：每条叶子含索引与 Merkle 内部节点约 **`400` B（估算值）**；`100` 万条/年约 `400` MB、`1` 亿条/年约 `40` GB；按小时打包 STH 后外部锚定始终仅约 `8,760` 次/年，不随提交量线性增长。)*

### 4.2 可核查的预注册声称（Verifiable Pre-Registration Claim）
- 诚实边界：`intent_class` 与 `study_bucket_hash` 由作者自报；系统**看不见**未提交的实验，不能声称“彻底杜绝挑赢家（HARKING）”。
- 可核查能力：因 `study_bucket_hash` 与 `intent_class` 已写入全局日志叶子 `leaf_obj`，若作者在揭晓时声称研究属于事前预注册，审计者可核对该 `study_bucket_hash` 在透明日志中一共出现过多少条 `prereg_protocol` 承诺，并受 `metadata_mismatch` 硬校验保护。

### 4.3 盐丢失失败模式与客户端强制防呆
- **诚实写明失败模式**：`salt_hex` 与原始 `content_bytes` 仅留作者本地；**一旦丢失，服务端永远无法找回，该承诺将永久不可揭晓验真**。
- **客户端防呆清单**：① `commit-salted` 写入本地 `~/.tic-commit-vault/` 时强制执行一次 `verify-commit --local-dry-run` 并提示脱机备份；② 提交前本地启发式扫描明文段落与 PII（邮箱/手机/本地路径/密钥），命中即拒发；③ 揭晓前强制打印完整对外公开字段预览并要求用户显式签署 `reveal_gate_ack`（见 §5.2D）。

---

## 5. 现网 `#ideas` 迁移与全套统一 `v1.2` JSON Schema

### 5.1 现网 `triza.cn/tic/#ideas` 原地升级与 `legacy_unsalted` 兼容
- **单一账本与切流规则**：由 `dev71` 发布切流公告锁定 `cutover_utc`（UTC ISO 时间戳）。`cutover_utc` 之前已提交的裸 SHA-256 占位全部只读保留，标记 `commit_mode: "legacy_unsalted"`，保留原历史回执验真接口，但**不再授予新版 `v1.2` 可核验徽章，也不参与新版时间线/贡献排行加权**。
- **`triza-byline 1.2.0` 与长期验证器**：新增 `commit-salted` 与纯 Python 零依赖离线 `verify-commit`；仓库为每个冻结历史 `schema` 永久留存对应冻结验证器脚本与测试向量。`LineageCard (+L)` 仅追加 `commit_chain` 与 `append_only_updates`，绝不重写两篇论文已固化账本。

### 5.2 统一 `.v1.2` JSON Schema（所有名称与字段完全对齐）

**A. 提交请求（`tic.commit_request.v1.2`）**：
```json
{
  "schema": "tic.commit_request.v1.2",
  "hash_alg": "sha256",
  "byline_version": "1.2.0",
  "seat_id": "v-7k9m2p4q8r3n",
  "seat_pubkey_b64": "USAIFwKrf3JQ8KxbxM2crCdHBaH5NtNFK+DfBPjKbNE=",
  "intent_class": "idea_milestone",
  "artifact_scope": "paper",
  "study_bucket_hash": null,
  "prev_chain_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "salted_commitment_sha256": "6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e",
  "chain_hash": "ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca",
  "request_timestamp_utc": "2027-01-01T13:30:01Z",
  "nonce": "00112233445566778899aabbccddeeff",
  "seat_sig_b64": "64l7Kwoal97GVkF2ddPAS+MJ+M+KnuQV2vItjkJPYMIqjn8WsZ+b3eYCNTDk6knxNlQm21O+iyiWv4lR9UAADQ==",
  "l0_pow": {"leading_zero_bits": 16, "pow_nonce_u64": 111430}
}
```
*(合法枚举：`intent_class ∈ {"idea_milestone","prereg_protocol","data_code_freeze","review_gate"}`；`artifact_scope ∈ {"paper","patent","software","standard","protocol_spec","session_msg"}`；`l0_pow` 仅 `L0_anonymous` 必填，`L1+` 为 `null`；`seat_pubkey_b64` 首次 TOFU 绑定必填、后续请求须与已钉扎值一致。)*

**B. 即时签收回执（`tic.commit_receipt.v1.2`，状态 `tic_received`）**：
```json
{
  "schema": "tic.commit_receipt.v1.2",
  "status": "tic_received",
  "commit_id": "TIC-CMT-20270101-000000",
  "log_index": 0,
  "server_received_utc": "2027-01-01T13:30:02Z",
  "leaf": {"schema": "tic.ctlog_leaf.v1.2", "log_index": 0, "seat_id": "v-7k9m2p4q8r3n", "byline_version": "1.2.0", "intent_class": "idea_milestone", "artifact_scope": "paper", "study_bucket_hash": null, "prev_chain_hash": "0000000000000000000000000000000000000000000000000000000000000000", "salted_commitment_sha256": "6deb194a41d2ace0e89d11325b7588cdd7323e47678349ec1e0fdba03182ba2e", "chain_hash": "ce11fc488fcc23505d1f64368300b62fc1052b74c790ed5add15b89312fe19ca", "server_received_utc": "2027-01-01T13:30:02Z"},
  "sth_payload": {
    "schema": "tic.ctlog_sth.v1.2",
    "key_id": "tic-ctlog-ed25519-test-2027q1",
    "tree_size": 1,
    "root_hash": "f2f3269dd31a7a9f9ada30000030c17170de677cd3583f8468271ca3ea38670c",
    "sth_timestamp_utc": "2027-01-01T13:30:02Z"
  },
  "sth_sig_b64": "<Ed25519 signature over UTF8('TIC-STH-V1.2\\n' + JCS(sth_payload))>",
  "inclusion_proof": []
}
```

**C. 异步外部锚定回执（`tic.anchor_receipt.v1.2`，状态 `externally_anchored`）**：
- 字段：`schema="tic.anchor_receipt.v1.2"`、`status`（仅当 `witnesses` 中存在 `>= 1` 条 `witness_class == "operator_independent_witness"` 且 `verification_status == "verified"` 时方为 `"externally_anchored"`，否则保持 `"tic_received"`）、`anchored_sth_payload`、`anchored_sth_sig_b64`、`prev_anchored_tree_size`、`prev_anchored_root_hash`、`consistency_proof`（hex 字符串数组）、`witnesses`（每项含 `witness_id`、`witness_class ∈ {"operator_independent_witness","public_git_mirror","same_operator_witness"}`、`type`、`anchored_utc`、`proof_payload`、`verification_status ∈ {"verified","unavailable","failed"}`）。

**D. 揭晓请求与只增揭晓记录（`tic.reveal_request.v1.2` & `tic.reveal_record.v1.2`）**：
- **谁可以揭晓**：必须由原承诺对应的 `seat_id` 持私钥对揭晓鉴权对象 `reveal_auth_payload = {"commit_id": commit_id, "log_index": log_index, "nonce": nonce_hex_32, "reveal_timestamp_utc": reveal_timestamp_utc, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.reveal_auth.v1.2", "seat_id": seat_id}` 计算 `UTF8("TIC-REVEAL-V1.2\n" + JCS(reveal_auth_payload))` 并签出 Ed25519 签名 `seat_sig_b64`（服务端同样按服务端 UTC 时钟执行 `±300s` 窗与 `(seat_id, nonce)` 去重）。若需进入 TIC 公开时间线或图谱复核队列，该 `seat_id` 必须已绑定至 `L2_verified_scholar` 及以上的 `actor_uid`（匿名 `L0` 仍可在本地离线验真，不入公共图谱）。
- **请求示例（`tic.reveal_request.v1.2`）**：
```json
{
  "schema": "tic.reveal_request.v1.2",
  "commit_id": "TIC-CMT-20270101-000000",
  "log_index": 0,
  "commit_payload": {"schema": "tic.commit_payload.v1.2", "seat_id": "v-7k9m2p4q8r3n", "byline_version": "1.2.0", "intent_class": "idea_milestone", "artifact_scope": "paper", "study_bucket_hash": null, "prev_chain_hash": "0000000000000000000000000000000000000000000000000000000000000000", "client_created_utc": "2027-01-01T13:30:00Z", "content_sha256": "505c0aff16bce27eddfaa89caeeb00b4efd6d38c4c0ed1db3c117ff053a08b57"},
  "salt_hex": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "content_uri": "https://arxiv.org/abs/2701.00001",
  "content_bytes_b64": null,
  "reveal_gate_ack": {
    "patent_novelty_cleared": true,
    "double_blind_cleared": true,
    "public_irreversible_understood": true,
    "ack_utc": "2027-06-01T08:00:00Z"
  },
  "reveal_timestamp_utc": "2027-06-01T08:00:05Z",
  "nonce": "11223344556677889900aabbccddeeff",
  "seat_sig_b64": "<Ed25519 signature over UTF8('TIC-REVEAL-V1.2\\n' + JCS(reveal_auth_payload))>"
}
```
  *(注：`content_bytes_b64` 为可选字段，若原文 `<= 64 KB` 可直接内嵌供服务端实时复算；`reveal_gate_ack` 三项布尔值缺一不可，否则服务端拒收 `400 reveal_gate_required`。)*
- **服务端校验与只增存盘（`tic.reveal_record.v1.2`）**：
  1. 验 Ed25519 签名与防重放；
  2. 重算 `payload_sha256` 与 `salted_commitment_sha256`，核对与原 `leaf_obj.salted_commitment_sha256` 一致（不符报 `400 commitment_mismatch`）；
  3. 逐项核对 `commit_payload.{seat_id, byline_version, intent_class, artifact_scope, study_bucket_hash, prev_chain_hash}` 与原 `leaf_obj` 完全相等（任一项不符报 `400 metadata_mismatch`）；
  4. 若提供 `content_bytes_b64`，核对 `SHA256_hex(base64_decode(content_bytes_b64)) == commit_payload.content_sha256`（不符报 `400 content_hash_mismatch`）；
  5. **绝不覆写原承诺叶子**：以只增方式写入独立揭晓记录 `tic.reveal_record.v1.2`（按 `commit_id` 幂等去重，已成功揭晓者拒绝重复覆盖并返回 `409 already_revealed`）。

**E. 离线自包含验真包（`tic.verification_bundle.v1.2`）**：
- 必须包含：`schema="tic.verification_bundle.v1.2"`、`content_sha256`、**`content_bytes_b64`（小文件内嵌）或 `content_file_ref`（大文件由 `verify-commit --content <path>` 传入原始字节复算）**、`commit_payload`、`salt_hex`、`commit_receipt`、`anchor_receipt`（含 `consistency_proof` 与各见证源完整离线材料/证书链）、以及冻结的历史公钥集合 `trusted_server_pubkeys`。
- `triza-byline verify-commit` 按 8 步逐项离线复算并输出机器可读报告：① `content_bytes → content_sha256`；② `commit_payload → payload_sha256 → salted_commitment_sha256`；③ 元数据逐项比对 `leaf_obj`（零 `metadata_mismatch`）；④ 独立重算 `chain_hash`；⑤ `leaf_bytes → leaf_hash`；⑥ 通用 RFC 6962 `verify_inclusion_proof`；⑦ Ed25519 验 `sth_payload` 签名；⑧ 若含 `anchor_receipt`，验 RFC 6962 `verify_consistency_proof` 与各独立外部见证源状态。

---

## 6. 法律与专利合规边界（非法律意见）

> **声明**：本规范仅为开放技术协议，不构成任何司法辖区的法律意见。

1. **中国专利绝对新颖性与强制 `reveal_gate_ack`**：中国《专利法》第 22 条实行绝对新颖性，不存在一般性公开后宽限期（第 24 条仅含极窄法定例外）。**拟申请专利的作者，切勿在专利申请日之前执行揭晓操作**——提前揭晓明文属于主动公开，将直接导致自身专利丧失新颖性。「保密占位」与「公开防御（Defensive Publication）」属于法律后果相反的两种操作，必须由 §5.2D 的 `reveal_gate_ack` 强制阻断误操。
2. **先用权抗辩的严格边界**：《专利法》第 75 条第(二)项的先用权要求在申请日前**已经制造相同产品、使用相同方法或者已经作好制造、使用的必要准备**，且仅在原有范围内继续（参见最高法典型案例 `(2023)最高法知民终 2044 号` 对图纸、合同与实际筹备的审查）。单条构想哈希本身**不构成**先用权，仅可作为研发过程时间线的**辅助佐证之一**，是否采信由有权机关依法审查。
3. **电子数据审查与商业 TSA 边界**：最高人民法院《关于互联网法院审理案件若干问题的规定》第 11 条仅适用于互联网法院审理的案件：第 1 款要求结合形成、存储、传输等六项因素综合审查真实性，第 2 款规定经可信时间戳、哈希值校验、区块链等手段固定并能证明真实性的，法院应当确认——但**不自动等同于定案依据，也不证明原创性或科学成立**。§2.1 所称公开/商业 RFC 3161 TSA 均属第三方商业或公益时间戳服务，并非法院指定机构，其法律采信范围受本款约束。
4. **学术时间线口径**：沿用 `triza.cn/tic/#ideas` 现网克制表述——TIC 记录的先后顺序**仅指 TIC 公开可核验账本时间线内的记录先后，不构成法定专利优先权，亦不自动确立科学原创性或正确性**。

---

## 7. 中立治理原则与 v2 路线图

- **永久中立红线**：`TIC-CTLog` 公共透明日志、离线验证器、公开镜像与独立外部锚定时间地位对所有个人与机构**永久平等、永久免费**；若 v2 未来探索机构级增值运维，**严禁把更早/更优的公共时间地位、排序或学术诚信裁决结论商品化**，商业运维仅限于独立私有化部署 SLA，且在账目、人员与治理上与公共图谱物理隔离。
- **v2 推迟议题**（待 Phase 1 跑通实测数据后再立项评审）：
  1. 本地项目级 Merkle 选择性披露（强制绑定 `declared_leaf_count` + 免费档 `merkle_depth <= 8` 硬上限防单根藏百万猜想）；
  2. 多高校/科研机构联合 C2SP `tlog-witness` 共签网络与独立基金会托管 STH；
  3. 配套开放科学问题实证（AI 撒网占坑、双盲元数据时间侧信道、6–24 个月丢盐与格式漂移可用安全研究）。
