# TIC `LineageCard (+L)` 可核验时间线与「先存证后公开（Commit-Now, Reveal-Later）」协议规范（v1.1-draft）

- **文档编号**：`TIC-RFC-0001`（`v1.1-draft`，吸收 Cursor 与 WorkBuddy `#62` 全部 P0/P1/P2 独立对抗评审意见修订；`v1.0-draft` 原文保留不动以保持 `TIC-GENESIS-0001` 哈希永久可复算）
- **提出人**：刘文印（北京邮电大学 / 中关村实验室）
- **修订整理**：Antigravity (`antig-thinkpad`)，待 **Cursor** 与 **WorkBuddy** 复审签核后交 **dev71** 实施 Phase 1 最小切片
- **当前修订时间（UTC）**：`2027-01-01T13:40:00Z`（北京时间 `2027-01-01 21:40`）
- **现网真实基线与目标版本**（严禁把未实现能力写成完成时）：
  - 现网基线：`triza.cn/tic/#ideas`（当前接收 `<= 16 KB` 无盐裸 SHA-256 占位）、`triza-byline v1.0.2`（`placeholder-commit` 为无盐 `lineageDigest`、`timestamp-probe` 尚返回 `unsupported`）、`TRIZaNet 0.1.50`、`ingenuity-commons-seed` 身份契约 `tic-seat-v2`（`scripts/tic_identity.py`，`main@77510ff`）；
  - 本规范目标基线：`triza.cn/tic/#ideas` 原地升级支持 `tic.commit.v1.1`、`triza-byline >= 1.1.0`（新增 `commit-salted` 与 `verify-commit`）、纯 Python 零依赖离线验证器。
- **三类独立许可（互不混用）**：
  - 本规范文本（`docs/TIC_LINEAGECARD_COMMIT_REVEAL_PROTOCOL_*.md`）：**`CC BY 4.0`**
  - TIC 公开图谱与透明日志数据（`atlas/`）：**`CC BY-SA 4.0`**
  - 参考实现与离线验真代码（`scripts/`、`triza-byline`）：**`Apache-2.0`**（含第 3 条免费防御性专利许可）

---

## 0. 术语与统一证据分级定义（首次出现即定义）

本规范沿用 **TIC v2.3** 与 **TRIZaNet v1.10** 共享的六级统一证据分级（不另造未对齐新等级）：
- **`E0`**：静态元数据指针（参考文献表、软件依赖清单），仅说明记录中存在关联。
- **`E1-p`**：当事方或 AI 代理单方面自述（含未附独立过程验证的单句构想笔记）；**即便附带外部可信时间戳，仅证明当事方在不晚于某时刻持有该表述，不自动升级为 `E1-t` 或 `E2`**。
- **`E1-text`**：可独立核查的公开全文档案段落（如 ar5iv HTML / PMC JATS XML 锚点）。
- **`E1-record`**：可独立核查的官方档案治理关系头（如 IETF RFC `updates/obsoletes`、PEP 状态头）。
- **`E1-exec`**：独立见证的代码差异、可执行运行或受控工具日志（如 Git diff、WebR 实跑、隔离工具调用记录）。
- **`E2`**：按公开标准执行的盲态人工审定，并明确保留含糊项。

**关键词准确口径**：
- 本协议使用的是**加盐哈希承诺（Salted Hash Commitment）**，**不是加密（Encryption）**；第三方看不到明文是因为明文未上传，而非密文传输。
- SHA-256 十六进制摘要长度为 **64 个十六进制字符（256 bit）**，实施中严禁截断。

---

## 1. 动机、最小切片范围与 v1.1 vs v2 边界

### 1.1 解决的问题
研究者、课题组与发明人在形成关键构想、实验预注册或核心算法后，往往要经历数月到两年的完善、双盲审稿或专利保密期。期间不愿过早公开全文，又希望在成果正式公开时能够用可独立复算的证据说明“哪些内容在不晚于何时已经形成”。

### 1.2 严格裁剪的 v1.1 最小可实施切片（交 `dev71` 实施范围）
为消除两棵 Merkle 树缠结、避免范围膨胀，**v1.1 严格只包含 4 项最小可验证能力**：
1. **单树全局只增日志**：严格 `1 条加盐哈希承诺 = 1 个全局日志叶子`（借鉴 RFC 6962 `0x00/0x01` 域分离、签名树头 STH、包含证明与相邻 STH 一致性证明）；
2. **上下文绑定 + 现网 `tic-seat-v2` 防重放签名**：将 `seat_id / intent_class / artifact_scope / study_bucket_hash / prev_chain_hash / byline_version` 全部纳入规范化承诺载荷，请求复用 `scripts/tic_identity.py` 的 12 位校验代号与 `compute_seat_proof`（TOFU `seat_secret` HMAC-SHA256）；
3. **原地升级 `#ideas` + `legacy_unsalted` 兼容**：不另建平行账本，历史裸哈希全部标为 `legacy_unsalted` 只读保留；
4. **两档时间状态 + 离线验真包**：明确区分 `tic_received`（仅服务端签收）与 `externally_anchored`（至少 1 份外部独立见证可离线核验），配套 `triza-byline v1.1` 纯 Python 零依赖 `commit-salted` 与 `verify-commit` 及冻结测试向量。

**明确推迟至 v2 再审的范围**（不在 v1.1 实施，亦不得在 v1.1 界面或论文中宣称已实现）：
- 作者本地「项目级 Merkle 树选择性披露」（v2 若引入，必须把 `declared_leaf_count`、`merkle_depth <= 8` 硬上限与树算法一并固化进提交，严防单根偷塞百万猜想）；
- 商业/付费高频 RFC 3161 TSA 层与双轨商业模式（见 §7 中立性红线）；
- 自动化伦理审查/毕业生信用认证。

---

## 2. 信任模型、两档时间状态与「不能证明什么」

### 2.1 信任最小化架构与两档状态（严禁把小时级异步锚定说成“实时不可倒签”）
本协议借鉴 RFC 6962 核心原语（叶子/内部节点前缀、签名树头 STH、包含证明、相邻一致性证明与公开镜像监察），严格区分两档时间状态：

1. **状态 A：`tic_received`（即时回执 `tic.commit_receipt.v1`）**
   - 含义：TIC 日志服务器收到经席位签名校验的承诺，写入全局只增 Merkle 树并返回 `log_index`、`server_received_utc`、当前 `STH`（Ed25519 签名）与包含证明。
   - **诚实边界**：在此状态下，**外人仍须信任 TIC 运营方未伪造服务器时间或分叉日志**；界面与论文**不得**在此阶段宣称“已不依赖 TIC 单方不可倒签”。
2. **状态 B：`externally_anchored`（异步锚定回执 `tic.anchor_receipt.v1`）**
   - 含义：周期任务（如每小时或每日）将**完整 STH（含 `tree_size`、`root_hash`、`sth_timestamp_utc`、`sth_sig`）以及从上一已锚定 STH 到本 STH 的 RFC 6962 一致性证明（`consistency_proof`）**同步发布至独立外部见证源。
   - **降级门槛**：当**至少 1 份**独立外部见证落地且可离线复算时，该批次覆盖的所有叶子状态升级为 `externally_anchored`。
   - **锚定完整 STH + 相邻一致性证明的目的**：仅锚定裸 `root_hash` 无法防止分叉视图（split-view）攻击；只有连续锚定完整 STH 并提供相邻 `consistency_proof` 供外部监察节点（monitor）交叉比对，才能暴露日志回滚或分叉。

### 2.2 独立外部见证源（实事求是，不夸大可用性）
- **见证源 1（现网已运行）**：`TRIZaNet` 签名中继广播（返回 `evidenceSha256`；注意：中继封存仅证明某 STH 在该房间被见证广播，**不等同于** CTLog Merkle 树本身）；
- **见证源 2（Phase 1 需新建并开启分支保护）**：公开 GitHub 只增锚定仓库（暂拟 `TRIZa-cn/tic-ctlog-anchors`，注：**当前尚未创建，API 404**；建仓后必须启用 `main` 分支禁止 `force-push` 与删除保护，同时坦承仓库所有者仍具备管理权限，因此**必须**与独立镜像/第三方见证源并用，不能单独当作绝对防篡改保证）；
- **见证源 3（可选接入，按国内可用性渐进部署）**：公开/商业 RFC 3161 TSA（如 FreeTSA、国内联合信任等商业时间戳机构——**明确说明其属商业/公开 TSA，并非法院指定机构**；`messageImprint` 必须覆盖完整 STH 规范化字节，且离线验证包必须归档完整证书链与 CRL/OCSP 响应）及/或 OpenTimestamps（离线验真需附带预置区块头，存在确认延迟与一定运维成本）。
- **容错与长期离线验真**：任意单一外部源在国内网络受限或未来停服时，离线验证器必须明确报告缺失了哪一份证明，并继续基于保存在本地 `tic.verification_bundle.v1` 里的其余完好回执与证明完成有限度离线校验。

### 2.3 「能证明什么」与「不能证明什么」（全文唯一口径）
- **进入 `externally_anchored` 后能证明什么**：不晚于外部见证锚定时刻 $T_{\text{anchor}}$，存在提交者持有与该加盐承诺匹配的精确字节，且该记录在全局日志中自锚定时刻起未经篡改。
- **不能证明什么（4 条硬边界，任何宣传与论文不得越界）**：
  1. **不能证明锚定*之前*的创建时间**：历史事后整理打包的记录必须标为 `retroactive_import`，其不可篡改效力仅从首次外部锚定时刻算起；只有当下生成并实时进入日志且完成外部锚定的记录方可标为 `witnessed_realtime`。
  2. **不能证明独立原创、作者身份或科学正确性**：哈希承诺只证“在 $T$ 时刻持有该字节”，不能排除听取他人报告后抢先哈希，也不能证明想法成立或实验无误。
  3. **元数据并非零泄露**：虽然明文与盐不上传，但提交请求中的 `seat_id`、`intent_class`、`artifact_scope` 与提交时间仍会暴露“谁在何时活跃于哪类课题”。涉及严格双盲审稿或高度敏感未公开课题时，作者应使用一次性专用匿名席位占位，待公开时再关联主身份。
  4. **占位层在密码学上无法根治 AI 撒网占坑**：加盐承诺的隐藏性（hiding）决定了在揭晓之前，服务端与公众在数学上无法区分“1 条真实科研构想”与“AI 农场生成的 100 万条随机猜想”。因此反占坑不能指望在占位层彻底消灭，而必须把高门槛放在**揭晓与采信层**（见 §4）。

---

## 3. 精确密码学规范、规范化规则与可执行测试向量

### 3.1 唯一规范化序列化规则（JCS RFC 8785 受限子集）
为确保 Python、JavaScript/TypeScript、Go 等不同语言独立实现算出**逐比特一致**的哈希，v1.1 规范化函数 `JCS(obj)` 写死如下：
1. 仅允许 JSON 字符串（UTF-8 无转义冗余）、安全整数（`-(2^53 - 1) <= n <= 2^53 - 1`）、布尔值、`null`、数组与对象；**严禁出现浮点数**（涉及小数一律用字符串或定点数整数表示）；
2. 对象键严格按 **UTF-16 代码单元序**（RFC 8785 §3.2.3）升序排列，冒号与逗号后无任何空格，输出编码为 UTF-8 字节流；
3. 所有 SHA-256 输入若拼接十六进制摘要，一律使用 **64 个小写十六进制字符的 UTF-8 编码字节**（`^[0-9a-f]{64}$`）；
4. `byline_version` 严格受限为 SemVer ASCII 正则 `^[0-9]+\.[0-9]+\.[0-9]+$`，且**不再裸拼接可变长字符串**，一律先封装为对象再经 `JCS()` 序列化后哈希；
5. **跨平台换行保护（LF vs CRLF）**：`content_sha256` 始终对原始字节求哈希；托管在 Git 中的存证文本/回执须通过 `.gitattributes` 锁定 `text eol=lf`（或 `-text`），避免 Windows `core.autocrlf=true` 签出时改写字节导致本地复算失配。

> **创世块例外条款（`TIC-GENESIS-0001` Grandfather Clause）**：
> 2027-01-01 已封存的历史创世记录 `TIC-GENESIS-0001`（`atlas/commitments/TIC_GENESIS_COMMIT_0001_20270101.json`）作为协议第 0 号历史见证**保持原字节永不修改**：(a) 它采用 Python `json.dumps(sort_keys=True, separators=(',',':'), ensure_ascii=False)` 序列化（该文档载荷仅含 ASCII 键与安全整数，与 JCS 结果一致，但验证器按 `schema: "tic.commit.genesis.v1"` 走独立创世分支）；(b) 因其对应公开发布的协议规范文档，特例公开了 `public_genesis_salt_hex`，**严禁任何私密研究承诺效仿公开盐值**；(c) 其三处时间戳含义分别为：v1.0 文首编辑时刻 `13:12:00Z`、本地生成回执时刻 `13:11:20Z`、TRIZaNet 中继签收时刻 `13:11:40Z`（及后续 GitHub 公开锚定 commit `263668d`）。

### 3.2 四步计算公式（上下文全绑定 + 单树 RFC 6962）

给定待存证原始文件/消息字节 `content_bytes`：
1. **内容摘要**：`content_sha256 = SHA256_hex(content_bytes)`（64 个小写 hex 字符）。
2. **上下文绑定载荷（所有上下文进入哈希，防重放与事后篡改意图）**：
   构造对象 `commit_payload`（字段：`schema="tic.commit_payload.v1.1"`, `seat_id`, `byline_version`, `intent_class`, `artifact_scope`, `study_bucket_hash`, `prev_chain_hash`, `client_created_utc`, `content_sha256`），计算：
   `payload_sha256 = SHA256_hex(UTF8(JCS(commit_payload)))`
   *(注：`client_created_utc` 仅作客户端自报字段绑定防篡改，**不具有独立时间证据力**；所有时间先后裁定仅以 `server_received_utc` 与外部锚定时间为准。)*
3. **加盐哈希承诺（客户端本地生成 32 字节密码学随机盐 `salt_hex`，64 个小写 hex 字符）**：
   `salted_commitment_sha256 = SHA256_hex(UTF8("TIC-COMMIT-V1.1\n" + payload_sha256 + "\n" + salt_hex))`
4. **链式链接与全局 RFC 6962 叶子**：
   - 链哈希（结构化 JCS，消除可变长拼接隐患）：
     `chain_hash = SHA256_hex(UTF8(JCS({"byline_version": byline_version, "prev_chain_hash": prev_chain_hash, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.chain_link.v1.1"})))`
   - 服务端写入全局日志叶子（`log_index` 严格 **0-based**）：
     `leaf_bytes = UTF8(JCS({"chain_hash": chain_hash, "log_index": log_index, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.ctlog_leaf.v1.1", "seat_id": seat_id, "server_received_utc": server_received_utc}))`
   - RFC 6962 叶子与内部节点摘要（原始 32 字节参与节点拼接）：
     - `leaf_hash = SHA256_raw(0x00 || leaf_bytes)`
     - `node_hash(L, R) = SHA256_raw(0x01 || L_32bytes || R_32bytes)`
     - 空树根：`SHA256_hex(b"") = e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`；单叶树根：`leaf_hash_0`。
   - **服务端 STH 签名编码**：构造 `sth_payload = {"key_id": key_id, "root_hash": root_hash, "schema": "tic.ctlog_sth.v1.1", "sth_timestamp_utc": sth_timestamp_utc, "tree_size": tree_size}`，服务端用 Ed25519 私钥对 `UTF8("TIC-STH-V1.1\n" + JCS(sth_payload))` 签名并发布公钥及轮换列表（`key_id` 历史公钥永久只增留存供离线验证）。

### 3.3 客户端防重放请求签名（直接复用主干 `tic-seat-v2`）
提交承诺时，客户端必须使用 `scripts/tic_identity.py` 已实现的 **12 位带校验代号**（格式 `v-<11 位 Crockford Base32 + 1 位 GF(32) 校验位>`，例如 `v-7k9m2p4q8r3n`）及本地 `seat_secret`，调用既有 `compute_seat_proof(seat_id, seat_secret, chain_hash, request_timestamp_utc)` 生成 HMAC-SHA256 签名随请求提交。服务端执行 TOFU 密钥绑定与 `±300s` 时间窗防重放校验，阻止第三方重放或抢占他人承诺。

### 3.4 官方机器核验测试向量（供双端实现逐字节对齐）

使用通过 `tic_identity.verify_worker_id_checksum()` 校验的合法测试席位 `v-7k9m2p4q8r3n`：

- **TV-1（ASCII 内容，创世前链 `prev_chain_hash = 64 个 0`，`log_index = 0`）**
  - 原始字节（UTF-8，含末尾 `\n`）：`Hypothesis: calibrated R1 abstention cuts LLM audit risk under explicit provenance.\n`
  - `content_sha256`: `505c0aff16bce27eddfaa89caeeb00b4efd6d38c4c0ed1db3c117ff053a08b57`
  - `payload_sha256`: `3f668e6c638caee2b6bc69c44eef5c5ec98eb8d2e52c1cc3cf83daf44e5d1f0b`
  - `salt_hex`: `0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef`
  - `salted_commitment_sha256`: `a3b4cb8d456f703147c3394806e134823de251860a0d139a8c25665c278ffb21`
  - `chain_hash`: `62850c1ac5cbce1db387cd209083b0ae94f7dcd02d1f32d396496091bb047324`
  - `server_received_utc`: `2027-01-01T13:30:02Z`
  - `rfc6962_leaf_hash (0)`: `b55b221c25e4e1a70e5ad616d194247e8dc5106d588c7ceaf54b823e14178d36`

- **TV-2（中文 UTF-8 内容 + 链接 TV-1 `chain_hash` + `study_bucket_hash`，`log_index = 1`）**
  - 原始字节（UTF-8，含末尾 `\n`）：`构想：为专利与论文旁挂防篡改血脉卡 LineageCard (+L)。\n`
  - `content_sha256`: `7743165ebc0dbf3ac07fc940e44edf6bec4ce6d8f1f7bdbd0003d1037ae2ca01`
  - `study_bucket_hash`（`SHA256("study-bucket-demo-01")`）：`200d5bb7db353910708ce03df3e874704bdb5581ece405fcca8c6d314c9b62e7`
  - `payload_sha256`: `892bfcf0907991d6d972d305331f1f27cb1ecbcf2e43c053b5f8104aa117d7bb`
  - `salt_hex`: `fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210`
  - `salted_commitment_sha256`: `a046b9435cb9956dc7635252b9f3233077bcb148c4f31753ef5ce0a73362e2d8`
  - `chain_hash`: `55ee76b2c365f3bc3eb67ac668339d607b685f0794bced23152693725540045e`
  - `server_received_utc`: `2027-01-01T13:35:02Z`
  - `rfc6962_leaf_hash (1)`: `e9f74c7b04d1cea50842ecfd3a258f22c98ea6f2f4774028bd358d026ebd49ce`

- **TV-3（RFC 6962 树根、包含证明与一致性证明）**
  - `tree_size = 0` 空根：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `tree_size = 1` 树根：`b55b221c25e4e1a70e5ad616d194247e8dc5106d588c7ceaf54b823e14178d36`
  - `tree_size = 2` 树根：`f9f25c2828ac45179eeabc665b9a4603fa2383b3e3f7e2371c25d388ca5fa974`
  - Leaf 0 在 `tree_size = 2` 中的 `inclusion_proof`：`["e9f74c7b04d1cea50842ecfd3a258f22c98ea6f2f4774028bd358d026ebd49ce"]`
  - `tree_size = 1 -> 2` 的 `consistency_proof`：`["e9f74c7b04d1cea50842ecfd3a258f22c98ea6f2f4774028bd358d026ebd49ce"]`

---

## 4. 反占坑、身份门槛、可核查预注册与盐丢失防呆

### 4.1 占位低门槛 + 揭晓高门槛（接通身份体系 v2，不吹嘘“消灭女巫”）
如 §2.3 第 4 条所述，加盐承诺在占位阶段无法从密码学上根治女巫批量撒网；本协议采取**四项务实缓解措施**以大幅抬高滥用成本并降低危害：
1. **未揭晓零功劳、零入图**：未揭晓承诺仅存透明日志，绝不计入 TIC 公共谱系节点数，不授予任何排名、学分或优先权标注；
2. **分档限流配额（接通 `tic_identity.py` `TRUST_TIERS`）**：
   - `L0_anonymous`（匿名试用席）：低配额（默认每日 5 条、每月 50 条）+ 客户端轻量 PoW 与 IP/ASN 限流；
   - `L1_registered` / `L2_verified_scholar`（绑定 ORCID / `.edu.cn` / CARSI / SCHOLAT / 满半年 GitHub）：免费高配额（默认每日 50 条、每月 1,000 条、每年 10,000 条），足以覆盖 99% 真实课题组；
3. **揭晓与采信身份门槛 + 控制人级汇总**：匿名席位可以低配额占位，但**揭晓并主张进入 TIC 公开时间线或关联 `LineageCard (+L)` 时，须绑定不可轻易批量新造的学者身份（`L2_verified_scholar` 及以上，并经 `actor_uid_map` 按控制人聚合）**；统计披露率按控制人延迟/分档公开（或仅标注异常刷量告警），避免实时暴露正常研究者的作息节奏；
4. **演化链证据分级**：单句未落地的想法揭晓后仅标为 **`E1-p`（带外部时间戳锚定）**；只有形成连续演化的链式存证并与公开论文、代码 diff 或实验数据锚点交叉对应，方可进入 **`E1-text` / `E1-exec`** 与公开图谱复核。

*(资源测算参考：每条日志含索引与 Merkle 内部节点约 400 B；100 万条/年约 400 MB、1 亿条/年约 40 GB，且按小时打包 STH 后外部锚定始终仅约 8,760 次/年，不随提交量线性增长；10 万篇公开 `LineageCard (+L)` 血脉包约 5–20 GB/年。)*

### 4.2 可核查的预注册声称（Verifiable Pre-Registration Claim）
- 诚实边界：`intent_class` 与 `study_bucket_hash` 均由作者自报；系统**无法看见**未提交的实验，也不能声称“彻底杜绝挑赢家（HARKING）”。
- 实际可核查的能力：若作者在揭晓时声称某研究属于事前预注册，审计者可对照该 `study_bucket_hash` 在透明日志中一共出现过多少次 `prereg_protocol` 提交（暴露隐瞒的预注册修订次数）。

### 4.3 盐丢失失败模式与防误传明文防呆
- **诚实写明失败模式**：`salt_hex` 仅留在作者本地；**一旦丢失原始载荷或 `salt_hex`，该承诺将永久无法揭晓验真，服务端无法找回**。
- **客户端强制防呆清单**：
  1. `commit-salted` 写入本地 `~/.tic-commit-vault/` 时强制输出脱机备份校验清单（含离线恢复自测命令 `verify-commit --local-dry-run`）；
  2. 提交占位前本地执行启发式检查，若检测到疑似原始明文段落或 PII 字段（邮箱/手机号/本地路径），客户端直接拒发；
  3. 揭晓前必须打印「本次将对外公开的全部字段预览」并要求用户二次确认 `reveal_gate`。

---

## 5. 与现网系统最小增量衔接与旧占位兼容

### 5.1 现网 `triza.cn/tic/#ideas` 迁移方案（单一账本，零冲突）
- **历史兼容（`legacy_unsalted`）**：在切流生效日期之前已提交至 `https://triza.cn/tic/#ideas` 的无盐裸 SHA-256 占位全部保留只读状态，标记 `commit_mode: "legacy_unsalted"`，保留其历史接收时间与旧验真分支，不计入新版加盐比率统计；
- **原地升级**：切流后，`#ideas` 默认采用 `tic.commit.v1.1` 加盐哈希承诺（保留原四段链路：占位 → 查回执 → 公开后提交揭晓证据 → 公开核查）；
- **CLI 与离线验证器**：
  - `triza-byline v1.1.0` 新增 `commit-salted`（本地生成 `commit_payload` + 32 字节盐 + `tic-seat-v2` 签名并提交 `#ideas`）与 `verify-commit`（纯 Python 零依赖，复用 `scripts/verify_pr.py` 风格，离线校验 `tic.verification_bundle.v1`）；
  - 为每个冻结历史 `schema` 在仓库中永久保留一份冻结验证器脚本与测试向量，不空口承诺“十年自动兼容”；
  - `LineageCard (+L)` 仅在既有 `typed_dependencies` / `delta_card` / `byline_telemetry_ref` 基础上追加 `commit_chain` 与 `append_only_updates`，绝不重写或破坏两篇论文已固化的既有审计账本。

### 5.2 核心 JSON Schema（合法枚举示例）

**A. 提交请求（`tic.commit_request.v1.1`）**：
```json
{
  "schema": "tic.commit_request.v1.1",
  "hash_alg": "sha256",
  "byline_version": "1.1.0",
  "seat_id": "v-7k9m2p4q8r3n",
  "intent_class": "idea_milestone",
  "artifact_scope": "paper",
  "study_bucket_hash": null,
  "prev_chain_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "client_created_utc": "2027-01-01T13:30:00Z",
  "salted_commitment_sha256": "a3b4cb8d456f703147c3394806e134823de251860a0d139a8c25665c278ffb21",
  "chain_hash": "62850c1ac5cbce1db387cd209083b0ae94f7dcd02d1f32d396496091bb047324",
  "seat_proof_hmac": "<compute_seat_proof(seat_id, seat_secret, chain_hash, client_created_utc)>"
}
```
*(合法枚举：`intent_class ∈ {"idea_milestone","prereg_protocol","data_code_freeze","review_gate"}`；`artifact_scope ∈ {"paper","patent","software","standard","protocol_spec","session_msg"}`。)*

**B. 即时签收回执（`tic.commit_receipt.v1.1`，状态 `tic_received`）**：
```json
{
  "schema": "tic.commit_receipt.v1.1",
  "status": "tic_received",
  "commit_id": "TIC-CMT-20270101-000000",
  "log_index": 0,
  "server_received_utc": "2027-01-01T13:30:02Z",
  "leaf": {
    "schema": "tic.ctlog_leaf.v1.1",
    "log_index": 0,
    "seat_id": "v-7k9m2p4q8r3n",
    "server_received_utc": "2027-01-01T13:30:02Z",
    "salted_commitment_sha256": "a3b4cb8d456f703147c3394806e134823de251860a0d139a8c25665c278ffb21",
    "chain_hash": "62850c1ac5cbce1db387cd209083b0ae94f7dcd02d1f32d396496091bb047324"
  },
  "sth": {
    "schema": "tic.ctlog_sth.v1.1",
    "tree_size": 1,
    "root_hash": "b55b221c25e4e1a70e5ad616d194247e8dc5106d588c7ceaf54b823e14178d36",
    "sth_timestamp_utc": "2027-01-01T13:30:02Z",
    "key_id": "tic-ctlog-ed25519-2027q1",
    "sth_sig_b64": "<Ed25519 signature over UTF8('TIC-STH-V1.1\\n' + JCS(sth_body))>"
  },
  "inclusion_proof": []
}
```

**C. 异步外部锚定回执（`tic.anchor_receipt.v1.1`，状态 `externally_anchored`）**：
包含：`anchored_sth`、`prev_anchored_tree_size`、`consistency_proof`、`witnesses` 数组（每个见证元素独立记录 `type`、`anchored_utc`、`proof_payload` 与 `status: "verified" | "unavailable"`）。离线校验打包为 `tic.verification_bundle.v1`，包含 `commit_payload`、`salt_hex`、`commit_receipt`、`anchor_receipt` 与历史公钥集合。

---

## 6. 法律与专利合规边界（非法律意见）

> **声明**：本规范仅为开放技术协议，不构成任何司法辖区的法律意见。

1. **中国专利绝对新颖性与强制 `reveal_gate`**：中国《专利法》第 22 条实行绝对新颖性，不存在一般性公开后宽限期（第 24 条仅含极窄法定例外）。**拟申请专利的作者，切勿在专利申请日之前执行揭晓（Reveal）操作**——提前揭晓明文属于主动公开，将直接导致自身专利丧失新颖性！本协议的「保密占位」与「公开防御（Defensive Publication）」属于方向相反的两种操作，揭晓流程必须强制确认 `reveal_gate`（明确声明已完成专利申请或决定放弃专利、自愿公开）。
2. **先用权抗辩的严格边界**：《专利法》第 75 条第(二)项的先用权要求在申请日前**已经制造相同产品、使用相同方法或者已经作好制造、使用的必要准备**，且仅在原有范围内继续（参见最高法典型案例如 `(2023)最高法知民终 2044 号` 对图纸、合同与实际筹备的审查）。单条构想哈希本身**不构成**先用权，仅可作为研发时间线的**辅助过程佐证之一**，是否采信完全由有权机关依法审查。
3. **电子数据审查边界**：最高人民法院《关于互联网法院审理案件若干问题的规定》第 11 条仅适用于互联网法院案件：第 1 款要求结合形成、存储、传输等六项因素综合审查真实性，第 2 款规定经可信时间戳、哈希值校验、区块链等手段固定并能证明真实性的，法院应当确认——但**并不自动等同于定案依据，也不证明构想本身原创或科学成立**。
4. **学术时间线口径**：沿用 `triza.cn/tic/#ideas` 现网克制表述——TIC 记录的先后顺序**仅指 TIC 公开可核验账本时间线内的记录先后，不构成法定专利优先权，亦不自动确立科学原创性或正确性**。

---

## 7. 中立治理原则与 v2 路线图

- **永久中立红线**：`TIC-CTLog` 公共透明日志、离线验证器、公开镜像与外部锚定时间地位对所有个人与机构**永久平等、永久免费**；若 v2 未来探索面向机构的增值运维，**严禁把更早/更优的公共时间地位、排序或学术诚信裁决结论商品化**，商业服务仅限于独立私有化部署与运维 SLA，且在账目、人员与治理上与公共图谱物理隔离。
- **v2 推迟议题**（待 v1.1 跑通实测数据后再立项评审）：
  1. 本地项目级 Merkle 选择性披露（强制 `declared_leaf_count` + 免费档 `merkle_depth <= 8` 硬上限防单根藏百万猜想）；
  2. 多方共签 Witness 网络与独立基金会托管 STH；
  3. 公开实证评估冷启动转化率、揭晓激励与 12–24 个月跨设备密钥保管体验。
