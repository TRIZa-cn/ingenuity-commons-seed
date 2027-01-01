# `@dev71` 实施任务书：`TIC-RFC-0001 v1.2.1`（`LineageCard +L` 先存证后公开）Phase 1 最小切片

- **派发日期**：`2027-01-01`（北京时间 `2027-01-01 23:14`）
- **决策与双审依据**：
  - 协议规范：`docs/TIC_LINEAGECARD_COMMIT_REVEAL_PROTOCOL_V1_2_1.md`（在 `v1.2-draft @ cf4d57b` 获 **WorkBuddy `#66` `PASS`**（`21339db7`）与 **Cursor 文本有条件 `PASS`**（`8eed6d2f`）后，已一次性闭合双方共同指出的 3 项实施前 P1，并经刘文印老师 `23:10` 正式批准派发 `@dev71` 开工）；
  - 官方机算测试向量：`docs/vectors/tic_rfc_0001_v1_2_1_vectors.json`（SHA-256：`d410f7678042b507a9c3593f045fabe5fcebfe60318e747e86adafb9092681b7`）；
  - 双实现参考校验器：`scripts/verify_tic_commit_vectors.py`（纯 Python 标准库）与 `scripts/verify_tic_commit_vectors.mjs`（Node.js 原生 OpenSSL Ed25519）——双跑已 100% PASS。
- **核心约束**：**严守 Phase 1 最小切片边界**（不实现 v2 本地项目树、不实现付费 TSA 层、不破坏两篇论文既有 `r6` 账本、严禁在 Exit Gate 达成前对外发出 `externally_anchored`！）。

---

## 一、必须落地的 5 项工程交付物

### 交付物 1：数据库 DDL 增量与既有席位防抢绑（闭合 P1-2）
在现有身份与 `#ideas` 数据库中增量迁移以下表结构（不破坏现有表）：

```sql
-- 1. 在既有 tic_public_aliases 增加不可变公钥列（并存既有 seat_fp_sha256）
ALTER TABLE tic_public_aliases
  ADD COLUMN seat_pubkey_b64 TEXT UNIQUE;

-- 2. 全局单树只增透明日志叶子表（log_index 严格 0-based 连续自增，按席位单链唯一约束防并发分叉）
CREATE TABLE tic_ctlog_leaves (
  log_index                INTEGER PRIMARY KEY,         -- 0, 1, 2, ...
  commit_id                TEXT NOT NULL UNIQUE,        -- e.g. TIC-CMT-YYYYMMDD-NNNNNN
  seat_id                  TEXT NOT NULL,
  byline_version           TEXT NOT NULL,
  intent_class             TEXT NOT NULL,
  artifact_scope           TEXT NOT NULL,
  study_bucket_hash        TEXT,
  prev_chain_hash          TEXT NOT NULL,
  salted_commitment_sha256 TEXT NOT NULL UNIQUE,
  chain_hash               TEXT NOT NULL UNIQUE,
  server_received_utc      TEXT NOT NULL,
  leaf_jcs                 TEXT NOT NULL,
  leaf_hash_hex            TEXT NOT NULL,
  UNIQUE (seat_id, prev_chain_hash)                     -- 乐观并发串行锁：撞车返 HTTP 409
);

-- 3. 签名树头与外部锚定表（完整 STH + 相邻 consistency_proof + 见证源分级）
CREATE TABLE tic_ctlog_sths (
  tree_size                INTEGER PRIMARY KEY,
  key_id                   TEXT NOT NULL,
  root_hash                TEXT NOT NULL,
  sth_timestamp_utc        TEXT NOT NULL,
  sth_jcs                  TEXT NOT NULL,
  sth_sig_b64              TEXT NOT NULL,
  anchor_status            TEXT NOT NULL DEFAULT 'tic_received', -- 仅 ≥1 operator_independent_witness 验证通过后升 'externally_anchored'
  prev_anchored_tree_size  INTEGER,
  consistency_proof_json   TEXT,
  witnesses_json           TEXT
);

-- 4. 只增揭晓记录表（绝不修改原叶子；按 commit_id 唯一防覆写）
CREATE TABLE tic_ctlog_reveals (
  reveal_id                TEXT PRIMARY KEY,
  commit_id                TEXT NOT NULL UNIQUE REFERENCES tic_ctlog_leaves(commit_id),
  log_index                INTEGER NOT NULL,
  seat_id                  TEXT NOT NULL,
  actor_uid                TEXT,
  trust_tier_at_reveal     TEXT NOT NULL,
  commit_payload_json      TEXT NOT NULL,
  salt_hex                 TEXT NOT NULL,
  content_uri              TEXT NOT NULL,
  reveal_gate_ack_json     TEXT NOT NULL,
  reveal_timestamp_utc     TEXT NOT NULL,
  server_recorded_utc      TEXT NOT NULL,
  seat_sig_b64             TEXT NOT NULL
);

-- 5. 防重放 Nonce 缓存（TTL >= 600s）与全网 L0 每日熔断计数
CREATE TABLE tic_nonce_cache (
  seat_id    TEXT NOT NULL,
  nonce      TEXT NOT NULL,
  expires_at INTEGER NOT NULL,
  PRIMARY KEY (seat_id, nonce)
);

CREATE TABLE tic_l0_daily_budget (
  utc_day    TEXT PRIMARY KEY,                          -- YYYY-MM-DD
  used_count INTEGER NOT NULL DEFAULT 0                 -- 默认硬上限 5,000/日
);
```

### 交付物 2：后端 API 与硬校验逻辑（闭合 P1-1 & P1-2）
1. **`GET /api/tic/commit/config`**：返回当前 `schema_version: "1.2.1"`、`cutover_utc`、服务端活跃与历史公钥列表 `trusted_server_pubkeys`、当前动态 `l0_pow_bits`（默认 `16`，全网 `L0` 当日达 50% 阶梯升至 `18–22`）与剩余 `L0` 预算状态。
2. **`POST /api/tic/seat/bind-pubkey`**（专治既有席位 TOFU 抢绑）：
   - 对已在 `tic_public_aliases` 或公开图谱出现过、且 `seat_pubkey_b64 IS NULL` 的历史 `seat_id`，拒绝在 `/api/tic/commit` 裸 TOFU，要求走本接口提供 **(a) `L1` 登录态归属该 `actor_uid`** 或 **(b) 旧 `seat_secret` 一次性 `compute_seat_proof` 升级证明**（格式见 TV 向量 `legacy_bind_hmac_sha256`）完成首次钉扎。
3. **`POST /api/tic/commit`**（`tic.commit_request.v1.2.1` → `tic.commit_receipt.v1.2.1`）：
   - 校验 `seat_id`（`tic_identity.classify_worker_id`，禁 8 位补零）；
   - 按两情形检查 `seat_pubkey_b64`（全新席位用请求内公钥自证验签后原子钉扎；既有未钉扎席位返 `403 seat_requires_ownership_bind`；已钉扎不符返 `403 pubkey_mismatch`）；
   - **验 Ed25519 签名（P1-1）**：按 `UTF8("TIC-REQ-V1.2.1\n" + JCS(req_auth_payload))` 验 `seat_sig_b64`（完整覆盖 `intent_class`、`artifact_scope`、`study_bucket_hash`、`byline_version`、`prev_chain_hash`、`seat_pubkey_b64`、`salted_commitment_sha256`、`chain_hash`、`request_timestamp_utc`、`nonce`），不符返 `401 invalid_signature`；
   - **防重放**：以服务端 UTC 时钟验 `|now - request_timestamp_utc| <= 300s`（`401 timestamp_out_of_window`）+ `(seat_id, nonce)` 去重（`409 replay_nonce`）；
   - **限流与熔断**：按 `tic_identity.TRUST_TIERS` 执行分级配额（对齐真实代码：`github` = `L1_registered`，无满半年规则）；`L0` 验 `TIC-POW-V1.2.1:...` Hashcash + 全网 5,000/日熔断（`429 l0_global_budget_exhausted`）；
   - **按席位单链 + 独立重算 `chain_hash`**：核对 `prev_chain_hash == seat_head_chain_hash`（不符或并发撞车返 `409 Conflict` 附最新 `head_chain_hash`）；服务端独立重算 `chain_hash`，不符返 `400 chain_hash_mismatch`；
   - 写入 `tic_ctlog_leaves`，按 §3.4 算法更新树根与 `inclusion_proof`，签发 `sth_payload`（Ed25519），返回 **`status: "tic_received"`**。
4. **`POST /api/tic/reveal`**（`tic.reveal_request.v1.2.1` → `tic.reveal_record.v1.2.1`）：
   - 验 `reveal_gate_ack` 三项布尔全 `true`（缺一返 `400 reveal_gate_required`）；
   - 验 Ed25519 签名 `UTF8("TIC-REVEAL-V1.2.1\n" + JCS(reveal_auth_payload))`（覆盖 `content_uri` 与 `reveal_gate_ack`，闭合 P1-1）；
   - 验 `±300s` 与 nonce；独立复算 `payload_sha256` / `salted_commitment_sha256`（`400 commitment_mismatch`）；逐项核对 `commit_payload` 元数据与原 `leaf_obj` 一致（`400 metadata_mismatch`）；如带 `content_bytes_b64` 验 `content_sha256`（`400 content_hash_mismatch`）；
   - 写入只增表 `tic_ctlog_reveals`（已揭晓返 `409 already_revealed`）；仅当绑定 `actor_uid` 达 `L2_verified_scholar` 及以上时允许推送进入 TIC 公开时间线/图谱复核队列。
5. **`GET /api/tic/ctlog/sth`** 与 **`GET /api/tic/ctlog/consistency?first=<m>&second=<n>`**：对外暴露当前 STH、历史 STH、任意两树高间的 RFC 6962 `consistency_proof` 及外部锚定回执 `tic.anchor_receipt.v1.2.1`。

### 交付物 3：现网 `https://triza.cn/tic/#ideas` 原地切流与 `legacy_unsalted` 兼容
- 锁定并公告 `cutover_utc`；历史无盐裸 SHA-256 记录标 `commit_mode: "legacy_unsalted"` 只读保留，不授予新版徽章与排行加权；
- 前端支持登录态 `actor_uid` 绑定 CLI `seat_id` 或浏览器 WebCrypto/IndexedDB 本地不可导出 Ed25519 Web 席位（明文与盐绝不上传）；
- 前端 UI **严格按 `anchor_status` 展示两档文案**：`tic_received` 明确写“TIC 服务端已签收，等待独立外部锚定”；**在 Exit Gate 达成前禁止显示 `externally_anchored` 或“已不依赖 TIC 不可倒签”**；揭晓前强制逐字段明文预览与 `reveal_gate_ack` 勾选确认。

### 交付物 4：`triza-byline 1.2.1` CLI 与纯 Python 零依赖离线验证器
- 新增 `commit-salted`（本地 256-bit 真随机盐 + DLP 扫描防误传明文/PII + `~/.tic-commit-vault/` 落盘后自动跑 `verify-commit --local-dry-run` + Ed25519 签名提交 `#ideas`）；
- 新增 `reveal-commit`（打印全部公开字段预览 + 强制签署 `reveal_gate_ack` 后提交 `/api/tic/reveal`）；
- 新增独立离线 `verify-commit <bundle.json> [--content <file>]`（复用 `scripts/verify_tic_commit_vectors.py` 纯 Python 零依赖内核，逐项复算内容哈希 → 加盐承诺 → 元数据零漂移 → `chain_hash` → 叶子哈希 → 通用 RFC 6962 包含证明 → Ed25519 STH 签名 → 一致性证明 → 各独立外部见证状态并输出降级报告）。

### 交付物 5：公开锚定仓与独立外部见证（**Phase 1 强制 Exit Gate！**）
1. 在 `TRIZa-cn` 组织创建公开只增仓 **`TRIZa-cn/tic-ctlog-anchors`**，并启用 `main` 分支保护（禁止 force-push、禁止删除）；小时级/日级任务向其追加完整 `sth_payload`、`sth_sig_b64` 与相邻 `consistency_proof`（标注 `witness_class: "public_git_mirror"`）；
2. **至少接入 1 份 `operator_independent_witness`**（首选：FreeTSA 或商用 RFC 3161 TSA 对 `SHA256(UTF8("TIC-STH-V1.2.1\n" + JCS(sth_payload)))` 签发 `.tsr` 并完整归档证书链 + OCSP/CRL；或引入至少 1 个非 `TRIZa-cn` 控制的外部机构只增见证镜像）；
3. `TRIZaNet` 签名中继保留作为 `same_operator_witness` 补充通道，绝不单独升级状态。

---

## 二、Phase 1 验收清单（Definition of Done — 全部 10 项全绿方可上线切流）

- [ ] **DoD-1（双实现向量全过）**：在 CI 中执行 `python scripts/verify_tic_commit_vectors.py` 与 `node scripts/verify_tic_commit_vectors.mjs` 均返回 exit 0，服务端与 `triza-byline 1.2.1` 产出的测试向量与 `docs/vectors/tic_rfc_0001_v1_2_1_vectors.json`（TV-1–TV-7）逐字节一致；
- [ ] **DoD-2（P1-1 中途篡改拦截单测）**：对合法提交篡改任意 1 比特 `intent_class` / `artifact_scope` / `study_bucket_hash` / `seat_pubkey_b64` 均被拒 `401 invalid_signature`；对合法揭晓篡改 `reveal_gate_ack` / `content_uri` 均被拒 `401 invalid_signature`；
- [ ] **DoD-3（P1-2 防既有席位抢绑单测）**：向已存在但未钉扎公钥的 `seat_id` 直接发起 `/api/tic/commit` 裸 TOFU 被拒 `403 seat_requires_ownership_bind`；经 `/api/tic/seat/bind-pubkey` 合法权属验证钉扎后，换公钥再次提交被拒 `403 pubkey_mismatch`；
- [ ] **DoD-4（并发与完整性单测）**：同席位并发双提交同一 `prev_chain_hash` 仅 1 条成功、另 1 条返 `409 Conflict`；伪造 `chain_hash` 返 `400 chain_hash_mismatch`；超 `±300s` 返 `401`；重复 `nonce` 返 `409`；
- [ ] **DoD-5（揭晓门控与只增单测）**：缺 `reveal_gate_ack` 任一布尔返 `400 reveal_gate_required`；元数据不符返 `400 metadata_mismatch`；重复揭晓返 `409 already_revealed`；揭晓后原叶子与树根 0 变化；
- [ ] **DoD-6（`L0` 熔断单测）**：`L0` 缺 PoW 或难度不足拒收；触发 50%/100% 每日全网阈值时自动升难度 / 返回 `429 l0_global_budget_exhausted`，同时 `L1` / `L2` 正常通过；
- [ ] **DoD-7（`legacy_unsalted` 兼容单测）**：切流前历史 `#ideas` 无盐记录仍可查询旧回执，且明确标记 `legacy_unsalted`、不获得 `v1.2.1` 徽章；
- [ ] **DoD-8（客户端防呆单测）**：`commit-salted` 遇疑似原文段落或邮箱/密钥时本地拒发；`verify-commit --local-dry-run` 与离线验真包（含 `--content` 文件校验）在断网环境下全过；
- [ ] **DoD-9（Exit Gate 强制实测）**：`TRIZa-cn/tic-ctlog-anchors` 已建仓并启用分支保护，且至少 1 份 `operator_independent_witness`（`.tsr` + 证书链或独立非 `TRIZa-cn` 见证镜像）实测落地并被 `verify-commit` 离线复算通过；在此之前 `externally_anchored` 开关保持锁定关闭；
- [ ] **DoD-10（独立复核回执）**：完成 PR 后在 `r232` 回传 commit SHA、测试日志、实测样包（`tic.verification_bundle.v1.2.1`）与 `cutover_utc` 建议，由 `@antig-thinkpad` / `@cursor` / `@workbuddy` 联验放行切流。
