# TIC `LineageCard (+L)` 可核验时间线与「先存证后公开（Commit-Now, Reveal-Later）」协议规范（v1.2.1 · Phase 1 实施基线）

- **文档编号**：`TIC-RFC-0001`（`v1.2.1`，在 `v1.2-draft` 获 WorkBuddy `#66` `PASS` 与 Cursor `8eed6d2f` 文本有条件 `PASS` 后，一次性闭合双方共同提出的 3 项实施前 P1 与 6 项实施清晰度补丁，作为 **`dev71` Phase 1 正式实施基线**；`v1.0-draft`、`v1.1-draft`、`v1.2-draft` 与创世回执均保持原字节不动）
- **提出与开工拍板**：刘文印（北京邮电大学 / 中关村实验室，于 `2027-01-01 23:10` 正式批准交 `@dev71` 启动 Phase 1 实施）
- **整理与双实现入库**：Antigravity (`antig-thinkpad`)
- **文档生成时间（UTC）**：`2027-01-01T15:14:17Z`（北京时间 `2027-01-01 23:14`）
- **配套入库机算向量与双实现校验脚本（可直接 `python` / `node` 一键复算）**：
  - 官方机算测试向量：`docs/vectors/tic_rfc_0001_v1_2_1_vectors.json`（`15849` B，LF，SHA-256：`d410f7678042b507a9c3593f045fabe5fcebfe60318e747e86adafb9092681b7`，含 TV-1 至 TV-7 + 旧席位首绑 HMAC 向量）
  - 纯 Python 标准库校验器：`scripts/verify_tic_commit_vectors.py`（零第三方依赖，含纯 Python RFC 8032 Ed25519 + 任意树高 RFC 6962 生成/验证，LF SHA-256：`2c135ed5b043c5670e92915b58c134ddb7d811b3cc09d357c492887bca57d29a`）
  - Node.js 原生 OpenSSL 交叉校验器：`scripts/verify_tic_commit_vectors.mjs`（LF SHA-256：`e0a7f0a39dd43176d36e3d047e1fee9142efdc59cb693c0acc0187cd626200fa`）
  - `dev71` Phase 1 任务书与出口验收 DoD：`docs/handoff/TIC_RFC_0001_PHASE1_DEV71_HANDOFF_20270101.md`
- **现网真实基线（尚未切流，严禁误报已上线）**：
  - 官网 `https://triza.cn/tic/#ideas`：当前仍为官网登录态 `<= 16 KB` 无盐裸 SHA-256 占位；
  - `triza-byline` 源码仓 `1.0.2`（部分本地席位仍挂载 `1.0.0-rc1`）：尚无 `commit-salted` 与独立离线 `verify-commit`；
  - 软件基线 `TRIZaNet 0.1.50`（文中 `TIC v2.3` / `TRIZaNet v1.10` 均指预印本论文草稿号）；
  - 公开仓 `scripts/tic_identity.py`：Git blob SHA-1 `dfb71d0fb6c370e72e0aa821bdd2319bfa7afc56`（规范 LF `23,036` B，SHA-256 `5f8b26f3ac61825c52858ca173a22091c222e4446129001d87b05b3bbe6ee21f`）；
  - 公开锚定仓 `TRIZa-cn/tic-ctlog-anchors`：**当前尚未创建（API 404，属 Phase 1 必建前置）**。
- **三类独立许可**：规范文本 `CC BY 4.0`；公开图谱与透明日志数据 `CC BY-SA 4.0`；参考实现与校验代码 `Apache-2.0`（含第 3 条防御性专利许可）。

---

## `v1.2.1` 相对 `v1.2-draft` 的 6 项精准补丁摘要（闭合双审全部实施前 P1）

1. **P1-1（请求与揭晓签名覆盖全部元数据、公钥与防误揭门控）**：
   - `tic.commit_auth.v1.2.1` 现完整覆盖 `seat_id`、`seat_pubkey_b64`、`byline_version`、`intent_class`、`artifact_scope`、`study_bucket_hash`、`prev_chain_hash`、`salted_commitment_sha256`、`chain_hash`、`request_timestamp_utc`、`nonce`——任何中途篡改明文元数据均在入树前即被 `401 invalid_signature` 拒绝，彻底杜绝“中途被改写元数据入树 → 揭晓永久 `metadata_mismatch` 变砖”；
   - `tic.reveal_auth.v1.2.1` 现完整覆盖 `content_uri` 与 `reveal_gate_ack`（三项布尔值 + `ack_utc`），为专利防误揭确认加上密码学签名绑定，并新增 **TV-7** 双实现验签向量。
2. **P1-2（防既有公开 `seat_id` 首次 TOFU 抢绑）**：
   - 明确区分**全新 `seat_id`**（首次提交用请求内 `seat_pubkey_b64` 自证验签后原子钉扎）与**历史上已存在于 `tic_public_aliases` 或公开图谱/回执的既有 `seat_id`**（严禁裸 TOFU，必须经 `L1` 登录态绑定同一 `actor_uid` 或提交基于旧 `seat_secret` 的一次性 `compute_seat_proof` 权属升级证明，附向量）。
3. **P1-3（双实现校验脚本 + 机算向量 JSON 正式入库）**：`scripts/verify_tic_commit_vectors.py`、`scripts/verify_tic_commit_vectors.mjs` 与 `docs/vectors/tic_rfc_0001_v1_2_1_vectors.json` 全量入库并作为 CI 必过检查。
4. **§3.4 补齐任意树高 `generate_inclusion_proof` 与 `generate_consistency_proof` 服务端生成伪代码**（与校验算法成对闭合）。
5. **§5.2D 补齐 `tic.reveal_record.v1.2.1` 完整字段表与示例 JSON**。
6. **措辞与安全边界精校**：① 交叉注明 RFC 3161 TSA 仅对 `messageImprint` 盖时间戳、**不校验树结构也不替代分叉视图检测**（分叉检测须靠公开 STH 镜像与独立监察者比对相邻 `consistency_proof`，见 §2.2）；② 校准 §6.1 专利表述与第 24 条狭义例外一致（“除《专利法》第 24 条极窄法定例外情形外，提前揭晓明文属于主动公开，可能导致自身专利丧失新颖性”）。

---

## 0. 术语、统一证据分级与现网图谱 `evidence_tier` 映射表

| 统一证据分级 | 含义与证明边界 | 现网图谱 `evidence_tier` 映射值 | Phase 1 约束 |
|---|---|---|---|
| **`E0`** | 静态元数据指针（参考文献表、软件依赖清单） | `E0_auto_citation_crawl`、`E0_swarm_worker` | 仅表静态关联 |
| **`E1-p`** | 当事方或 AI 代理单方面自述（含未附独立过程验证的单句构想） | 规划新增：`E1-p_self_report_anchored` | 即便外部锚定也不自动升格为 `E1-t`/`E2` |
| **`E1-text`** | 可独立核查的公开全文档案段落（ar5iv HTML / PMC JATS XML 锚点） | `E1-t_fulltext_audited`、`E1-t_curated_landmark` | 现网已支持 |
| **`E1-record`** | 可独立核查的官方档案治理头（IETF RFC `updates/obsoletes`、PEP 头） | 规划新增：`E1-t_official_record` | 面向标准档案 |
| **`E1-exec`** | 独立见证的代码 diff、可执行实跑或受控工具日志 | 规划新增：`E1-t_exec_verified` | 须附复算摘要或实跑回执 |
| **`E2`** | 按公开标准执行的盲态人工审定（保留含糊项）与专家策展支柱 | `curated_pillar`；规划新增 `E2_blind_consensus` | 最高证据级 |
| **拒答 (`R1`)** | 全文中未定位或证据不足时的显式拒答 | `R1_unlocated_in_preprint` | 现网已支持 |

- 本协议为**加盐哈希承诺（Salted Hash Commitment）**，**不是加密（Encryption）**；SHA-256 十六进制摘要为 **64 个小写十六进制字符（256 bit）**，严禁截断。

---

## 1. Phase 1 最小切片范围与 v2 边界

- **Phase 1 最小切片（交 `dev71` 范围）**：① 单树全局 RFC 6962 日志（1 承诺 = 1 叶子）；② 全元数据绑定的 `tic-seat-ed25519-v1` 防重放签名 + 防既有席位抢绑；③ `#ideas` 原地升级（`legacy_unsalted` 只读兼容）+ 完整揭晓协议；④ `TRIZa-cn/tic-ctlog-anchors`（分支保护）+ 至少 1 份 `operator_independent_witness` 出口门禁 + `triza-byline 1.2.1` 纯 Python 离线 `verify-commit`。
- **明确推迟至 v2**：本地项目级 Merkle 选择性披露（须固化 `declared_leaf_count` + 免费档 `merkle_depth <= 8`）、机构级增值 SLA 运维（严守 §7 公共中立红线）、多高校 C2SP `tlog-witness` 共签网与自动化伦理/学分认证。

---

## 2. 信任模型、三类见证源、两档时间状态与 Phase 1 Exit Gate

### 2.1 三类见证源分类
1. **`same_operator_witness`（同运营方见证，仅作补充）**：`TRIZaNet` 签名中继（`evidenceSha256`）。**永远不得单独触发 `externally_anchored`**。
2. **`public_git_mirror`（公开只增 Git 镜像）**：`TRIZa-cn/tic-ctlog-anchors`（Phase 1 必建，开启 `main` 分支禁止 force-push 与删除保护），周期追加发布完整 `sth_payload`、`sth_sig_b64` 与相邻 `consistency_proof`。因其仍归属 `TRIZa-cn` 组织，**不得单独**当作 `operator_independent_witness`。
3. **`operator_independent_witness`（运营方不可单方面改写的独立见证）**：
   - **途径 A（Phase 1 默认推荐）**：第三方公开/商业 RFC 3161 TSA（如 FreeTSA 或商用时间戳，属商业/公益服务而非法院指定机构，边界见 §6.3），`messageImprint` 覆盖 `SHA256(UTF8("TIC-STH-V1.2.1\n" + JCS(sth_payload)))`，归档 `.tsr` + 完整证书链 + 锚定时刻 OCSP/CRL。**注意（与 §2.2 交叉说明）：RFC 3161 TSA 仅证明该 STH 摘要在不晚于 $T_{\text{tsa}}$ 已存在，本身不校验树内容、不比对 `consistency_proof`，也不阻止运营方向 TSA 锚定某一分叉视图；分叉检测必须依靠公开 STH 镜像与独立监察者交叉比对相邻 `consistency_proof`！**
   - **途径 B**：至少 1 个不属于 `TRIZa-cn` 组织与 TIC 运维控制的独立外部机构镜像/订阅者，定期拉取完整 STH 序列并校验相邻 `consistency_proof` 后独立签名存证；
   - **途径 C（可选）**：OpenTimestamps 比特币区块头锚定（附可验证区块头）。

### 2.2 两档状态、Phase 1 出口门禁与四条「不能证明」边界
- **状态 A：`tic_received`**（`tic.commit_receipt.v1.2.1`）：外人仍须信任 TIC 运营方未伪造时间或分叉日志，界面/论文严禁宣称“不依赖 TIC 不可倒签”。
- **状态 B：`externally_anchored`**（`tic.anchor_receipt.v1.2.1`）：**必须至少有 1 份经离线复算通过的 `operator_independent_witness`**。
- **Phase 1 出口门禁（Exit Gate）**：在 `TRIZa-cn/tic-ctlog-anchors`（分支保护）**且**至少 1 份 `operator_independent_witness` 联调上线并经 `verify-commit` 离线校验通过前，服务与前端**一律停留在 `tic_received`，严禁发出 `externally_anchored`**。本协议提供分叉视图的**密码学可检测性（detectability）**，不提供“已被检测（already-detected）”的绝对保证。
- **四条硬边界（不能证明什么）**：① 不证明锚定*之前*的创建时间（事后导入标 `retroactive_import`）；② 不证明独立原创、作者本人创作或科学正确性；③ 元数据并非零泄露（严格双盲/专利期应使用一次性独立匿名席位）；④ 占位层在密码学 hiding 下无法根治 AI 撒网占坑。

---

## 3. 精确密码学规范、非对称验签、完整 RFC 6962 算法与测试向量

### 3.1 唯一规范化规则（JCS RFC 8785 受限子集）与 `-text` 保护
1. **类型**：仅允许字符串、安全整数（`-9007199254740991 .. 9007199254740991`）、布尔值、`null`、数组、对象；**严禁浮点数**。
2. **字符串转义（RFC 8785 §3.2.2.2）**：仅转义 `\"`、`\\`、`\b`、`\t`、`\n`、`\f`、`\r` 及其他 `U+0000..U+001F` 控制字符为小写 `\u00xx`；不转义 `/` 或非 ASCII UTF-8。
3. **对象键排序（RFC 8785 §3.2.3）**：严格按 **UTF-16 代码单元序**升序（Python 必须用 `key=lambda kv: kv[0].encode("utf-16-be")`，与 JS `Array.prototype.sort()` 一致）。无多余空白，输出 UTF-8 字节流。
4. **哈希与版本**：SHA-256 均为 64 位小写 hex；`byline_version` 匹配 `^[0-9]+\.[0-9]+\.[0-9]+$`；严禁裸拼接可变长字段。
5. **Git `-text` 保护**：`.gitattributes` 必须对 `atlas/commitments/**`、`docs/TIC_LINEAGECARD_COMMIT_REVEAL_PROTOCOL_*.md`、`docs/vectors/*.json`、`docs/handoff/TIC_RFC_0001_*.md` 使用 **`-text`**（严禁混写 `text eol=lf`）。所有 `v1.2+` 新建文件落盘时直接写 LF；历史 `TIC-GENESIS-0001` 保持 `2,002` B CRLF（`93b74f5895f7895849b302f00b037f7ae9ab39f3c8fa35237aa2604ff799cc78`）与 `V1.md` `15,832` B LF（`b741bf83...`）永不动（Grandfather Clause 同 `v1.2-draft`）。

### 3.2 四步承诺、按席位单链与服务端必重算
1. `content_sha256 = SHA256_hex(content_bytes)`；
2. `commit_payload`（`schema="tic.commit_payload.v1.2.1"`, `seat_id`, `byline_version`, `intent_class`, `artifact_scope`, `study_bucket_hash`, `prev_chain_hash`, `client_created_utc`, `content_sha256`）→ `payload_sha256 = SHA256_hex(UTF8(JCS(commit_payload)))`（`client_created_utc` 仅客户端绑定，不用于防重放）；
3. `salted_commitment_sha256 = SHA256_hex(UTF8("TIC-COMMIT-V1.2.1\n" + payload_sha256 + "\n" + salt_hex))`（`salt_hex` 256-bit 本地真随机）；
4. **按席位单链 + 服务端独立重算 `chain_hash` + 元数据入叶**：
   - `prev_chain_hash` 为每个 `seat_id` 独立线性链（首条为 64 个 `0`）；服务端以唯一约束 `(seat_id, prev_chain_hash)` 串行化，并发撞车返回 HTTP **`409 Conflict`**（附最新 `head_chain_hash`）；
   - `chain_obj = {"byline_version": byline_version, "prev_chain_hash": prev_chain_hash, "salted_commitment_sha256": salted_commitment_sha256, "schema": "tic.chain_link.v1.2.1", "seat_id": seat_id}`，`chain_hash = SHA256_hex(UTF8(JCS(chain_obj)))`——**服务端必须独立重算，不符直接拒收 `400 chain_hash_mismatch`**；
   - `leaf_obj`（`schema="tic.ctlog_leaf.v1.2.1"`, `log_index`, `seat_id`, `byline_version`, `intent_class`, `artifact_scope`, `study_bucket_hash`, `prev_chain_hash`, `salted_commitment_sha256`, `chain_hash`, `server_received_utc`）→ `leaf_hash = SHA256_raw(0x00 || UTF8(JCS(leaf_obj)))`，`node_hash(L, R) = SHA256_raw(0x01 || L || R)`；
   - STH 签名对象统一命名 `sth_payload`（`schema="tic.ctlog_sth.v1.2.1"`, `key_id`, `tree_size`, `root_hash`, `sth_timestamp_utc`），服务端用 Ed25519 签 `UTF8("TIC-STH-V1.2.1\n" + JCS(sth_payload))`。

### 3.3 非对称席位签名（`tic-seat-ed25519-v1`）与防既有席位抢绑（闭合 P1-1 & P1-2）
1. **确定性密钥派生（与未来任何 HD-Salt 保持严格域分离）**：
   - `ed25519_seed = SHA256_raw(UTF8("tic-seat-ed25519-v1:seed:" + seat_id + ":" + seat_secret_hex_lower))` → 导出 32 字节公钥 `seat_pubkey_b64`（标准 Base64）。
2. **两情形 TOFU 公钥钉扎规则（彻底堵死既有代号抢绑）**：
   - **情形 A（全新 `seat_id`，从未出现在 `tic_public_aliases` 或历史公开图谱/回执中）**：服务端校验 `tic_identity.classify_worker_id(seat_id)["valid"]`（禁 8 位补零），**使用本次请求自带的 `seat_pubkey_b64` 校验 `seat_sig_b64`**（自证私钥持有权），验签通过后原子写入并永久钉扎 `(seat_id, seat_pubkey_b64)`；
   - **情形 B（历史既有 `seat_id`，已存在于 `tic_public_aliases` / 公开图谱且 `seat_pubkey_b64 IS NULL`）**：**严禁裸 TOFU！** 首次钉扎必须先通过 `POST /api/tic/seat/bind-pubkey` 完成权属验证（二选一）：
     - **(i) `L1` 登录态绑定（Phase 1 主路径）**：用户登录已关联该 `seat_id` 的 `triza.cn`（`actor_uid`）账号，在认证会话中提交带自签名的 `seat_pubkey_b64`；
     - **(ii) 旧 `seat_secret` 一次性升级证明**：提交 `legacy_bind_hmac = tic_identity.compute_seat_proof(seat_id, seat_secret, SHA256_hex(UTF8("TIC-BIND-PUBKEY-V1.2.1:" + seat_pubkey_b64)), bind_timestamp_utc)`（由持有旧升级凭据或校验指纹的迁移接口核验）。
   - 一旦 `seat_pubkey_b64` 非空即不可变，后续任何携带不匹配公钥的请求一律拒绝 **`403 pubkey_mismatch`**。
3. **全元数据绑定的请求鉴权对象（`tic.commit_auth.v1.2.1`）**：
   - 签名对象包含全部会入叶或建绑字段：`{"artifact_scope", "byline_version", "chain_hash", "intent_class", "nonce", "prev_chain_hash", "request_timestamp_utc", "salted_commitment_sha256", "schema": "tic.commit_auth.v1.2.1", "seat_id", "seat_pubkey_b64", "study_bucket_hash"}`；
   - 签名输入：`UTF8("TIC-REQ-V1.2.1\n" + JCS(req_auth_payload))`；
   - 服务端硬校验：① `|server_utc_now - request_timestamp_utc| <= 300s`（严格按服务端 UTC 时钟，超窗 `401 timestamp_out_of_window`）；② `(seat_id, nonce)` 去重缓存 TTL `>= 600s`（重复 `409 replay_nonce`）；③ `Ed25519.verify`（失败 `401 invalid_signature`）。
4. **官网 `#ideas` 账号映射**：登录态 `actor_uid` 可通过 CLI 生成 `seat_id` 关联，或通过浏览器 WebCrypto + IndexedDB 本地不可导出 Ed25519 密钥对自动生成专用 Web `seat_id`（明文与盐绝不离开浏览器）。

### 3.4 任意树高 RFC 6962 证明生成与验证完整算法（双端成对闭合）

*(与入库脚本 `scripts/verify_tic_commit_vectors.py` 逐字一致，可直接执行校验)*：

```python
def largest_power_of_two_less_than(n: int) -> int:
    k = 1
    while (k << 1) < n:
        k <<= 1
    return k

def merkle_tree_hash(leaf_hashes: list[bytes]) -> bytes:
    n = len(leaf_hashes)
    if n == 0: return sha256_raw(b"")
    if n == 1: return leaf_hashes[0]
    k = largest_power_of_two_less_than(n)
    return H_node(merkle_tree_hash(leaf_hashes[:k]), merkle_tree_hash(leaf_hashes[k:]))

def generate_inclusion_proof(leaf_hashes: list[bytes], leaf_index: int) -> list[bytes]:
    n = len(leaf_hashes)
    if n == 1: return []
    k = largest_power_of_two_less_than(n)
    if leaf_index < k:
        return generate_inclusion_proof(leaf_hashes[:k], leaf_index) + [merkle_tree_hash(leaf_hashes[k:])]
    return generate_inclusion_proof(leaf_hashes[k:], leaf_index - k) + [merkle_tree_hash(leaf_hashes[:k])]

def verify_inclusion_proof(leaf_hash: bytes, leaf_index: int, tree_size: int,
                           proof: list[bytes], expected_root: bytes) -> bool:
    if leaf_index < 0 or leaf_index >= tree_size: return False
    fn, sn, r = leaf_index, tree_size - 1, leaf_hash
    for p in proof:
        if sn == 0: return False
        if (fn & 1) == 1 or fn == sn:
            r = H_node(p, r)
            while (fn & 1) == 0 and fn != 0:
                fn >>= 1; sn >>= 1
        else:
            r = H_node(r, p)
        fn >>= 1; sn >>= 1
    return sn == 0 and r == expected_root

def _subproof(m: int, leaf_hashes: list[bytes], complete: bool) -> list[bytes]:
    n = len(leaf_hashes)
    if m == n: return [] if complete else [merkle_tree_hash(leaf_hashes)]
    k = largest_power_of_two_less_than(n)
    if m <= k:
        return _subproof(m, leaf_hashes[:k], complete) + [merkle_tree_hash(leaf_hashes[k:])]
    return _subproof(m - k, leaf_hashes[k:], False) + [merkle_tree_hash(leaf_hashes[:k])]

def generate_consistency_proof(leaf_hashes: list[bytes], first_size: int) -> list[bytes]:
    if first_size == len(leaf_hashes): return []
    return _subproof(first_size, leaf_hashes, True)

def verify_consistency_proof(first_size: int, second_size: int,
                             first_root: bytes, second_root: bytes,
                             proof: list[bytes]) -> bool:
    if first_size <= 0 or first_size > second_size: return False
    if first_size == second_size: return len(proof) == 0 and first_root == second_root
    if len(proof) == 0: return False
    is_pow2 = (first_size & (first_size - 1)) == 0
    nodes = ([first_root] + list(proof)) if is_pow2 else list(proof)
    fn, sn = first_size - 1, second_size - 1
    while (fn & 1) == 1:
        fn >>= 1; sn >>= 1
    fr = sr = nodes[0]
    for c in nodes[1:]:
        if sn == 0: return False
        if (fn & 1) == 1 or fn == sn:
            fr = H_node(c, fr); sr = H_node(c, sr)
            while (fn & 1) == 0 and fn != 0:
                fn >>= 1; sn >>= 1
        else:
            sr = H_node(sr, c)
        fn >>= 1; sn >>= 1
    return sn == 0 and fr == first_root and sr == second_root
```

### 3.5 官方机算测试向量（TV-1 至 TV-7，双实现脚本一键可复算）

> 完整 JSON 文件：`docs/vectors/tic_rfc_0001_v1_2_1_vectors.json`（SHA-256：`d410f7678042b507a9c3593f045fabe5fcebfe60318e747e86adafb9092681b7`）；运行 `python scripts/verify_tic_commit_vectors.py` 与 `node scripts/verify_tic_commit_vectors.mjs` 均须返回 100% PASS。

- **公开测试身份**：`seat_id = v-7k9m2p4q8r3n`、`test_seat_secret_hex = aa11bb22cc33dd44ee55ff6600112233445566778899aabbccddeeff00112233`、`seat_ed25519_seed_hex = 7809fe01197429a07eb71b551ad0520ea8477327053090e9d55c7b954dd0993a`、`seat_pubkey_b64 = USAIFwKrf3JQ8KxbxM2crCdHBaH5NtNFK+DfBPjKbNE=`；旧席位升级 HMAC（`bind_ts = 2027-01-01T13:29:55Z`、`bind_digest = f83d55c8049d0dbd2f4868988d8fa77e6372c6d16f10bd75696e8049ef8f411d`）= `dc175a614b857633a2afd732412afaf33ccf1f7f2bf92449b352ccca0a843557`；服务端 `key_id = tic-ctlog-ed25519-test-2027q1`、`server_pubkey_b64 = Chs6DdHuNbip6TpWjzlS2FKrvNT0b0CGKWMh96aJ0Pc=`。
- **TV-1（`log_index = 0`，ASCII 首条提交）**：
  - `content_sha256`：`505c0aff16bce27eddfaa89caeeb00b4efd6d38c4c0ed1db3c117ff053a08b57`｜`payload_sha256`：`bbb610ff80ee295573217d0dd68003c89c77bc818efafdca72c2319625678eb1`
  - `salted_commitment_sha256`：`1b166486f5da25531f3e2a6bd0d60d138f4c67c94f3cce02592f05e0228ba967`｜`chain_hash`：`03e8de06f4a690a5672dda3be08803c7209a7b0648cf9413a0809a8f0b876cac`
  - `seat_sig_b64`（覆盖全部明文元数据 + `seat_pubkey_b64`）：`7nwI/4jFi5VySPkj6t18PQLE87SXOIIPw1ahJWi3kMy5htloztzVgxCGcAGm4hpN06+35xP8G/E63oywq9MvBQ==`
  - `leaf_hash (0)`：`dfaf0084b181da89ad392534e21ff2b474218bc0293fdaab54f19ecfd0442477`
- **TV-2（`log_index = 1`，中文 UTF-8 续链 + `study_bucket_hash`）**：
  - `content_sha256`：`7743165ebc0dbf3ac07fc940e44edf6bec4ce6d8f1f7bdbd0003d1037ae2ca01`｜`payload_sha256`：`7e347187fcc2734003416de8dbfc68c651de99e9637d96406c93a98b367b9a58`
  - `salted_commitment_sha256`：`5e04cc1f085d7df2123f18f8075280811ac5e8b331d0fd30415bfa5674da658c`｜`chain_hash`：`1477b55d4bd0d2a34106775872a7e54d5a21b95ec142a28e2eeae9f41d185298`
  - `seat_sig_b64`：`Q5AZrNb2dTpYfdDXnNJ107wtoj38A2J0Z7NbeC100CoGcP0l1Qg/7umoR03h0oFZUHh9MQqsXkuwyVB+bB0oAA==`｜`leaf_hash (1)`：`8bc76df04b75c7e433fd67d6bb6f91b156afbeac44e338ed9f8bb06ce390f081`
- **TV-3（`tree_size = 0/1/2` 与 STH Ed25519 签名）**：
  - `root_size_0`：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`｜`root_size_1`：`dfaf0084b181da89ad392534e21ff2b474218bc0293fdaab54f19ecfd0442477`｜`root_size_2`：`606a4f4b30842f575b08f3a3a007778109ae4ea88088bfae2bd8ab61cc733b26`
  - `sth2_sig_b64`：`sUz2c1sI4tz/qdp/WiA9gixCqynLCgowsYqr9z6UMRUViMXL6UbZD5Py2nOn97d84DzDwTueYCC3hHKrPYntDg==`
- **TV-4（JCS UTF-16 边界：`😀 < ！` + 控制符转义 + `±(2^53-1)`）**：
  - `SHA256_hex(UTF8(tv4_jcs))`：`93cc2efb205333366e94c9dfd6b45820a84b79c517d1a6763fddeaba9080d8e2`
- **TV-5（非 2 的幂 `tree_size = 5`）**：
  - `root_size_5`：`649d729ed9a349b6214e009845a0ed0ee98abafaaafd47bc1dcf2974656545f0`
  - `inclusion_leaf3_in_5`：`["72ab2b61a9ba9464daed4af7e3523eb4cb30560b9cec5e2dfdfe4381b54ee417", "606a4f4b30842f575b08f3a3a007778109ae4ea88088bfae2bd8ab61cc733b26", "eeeff27d3c0ee74e02146227f8e4ba4c779b0f233067a2923c397a0314298876"]`
  - `consistency_2_to_5`：`["14db9d319fbe9613f5b7c50793840c1d1f9f8a65bd77e4b7abd745c923511b8e", "eeeff27d3c0ee74e02146227f8e4ba4c779b0f233067a2923c397a0314298876"]`
- **TV-6（`L0` 16-bit Hashcash PoW）**：
  - 前缀 `TIC-POW-V1.2.1:v-7k9m2p4q8r3n:1b166486f5da25531f3e2a6bd0d60d138f4c67c94f3cce02592f05e0228ba967:`，首个命中 `pow_nonce_u64 = 4856`，`pow_hash_hex = 000044e3148e4f7a5e097e9af4624c34c0c1220c34fb45350697ee35d41e4fd5`
- **TV-7（揭晓鉴权签名：密码学绑定 `reveal_gate_ack` 与 `content_uri`）**：
  - `reveal_auth_jcs`：
```json
{"commit_id":"TIC-CMT-20270101-000000","content_uri":"https://arxiv.org/abs/2701.00001","log_index":0,"nonce":"11223344556677889900aabbccddeeff","reveal_gate_ack":{"ack_utc":"2027-06-01T08:00:00Z","double_blind_cleared":true,"patent_novelty_cleared":true,"public_irreversible_understood":true},"reveal_timestamp_utc":"2027-06-01T08:00:05Z","salted_commitment_sha256":"1b166486f5da25531f3e2a6bd0d60d138f4c67c94f3cce02592f05e0228ba967","schema":"tic.reveal_auth.v1.2.1","seat_id":"v-7k9m2p4q8r3n"}
```
  - `seat_sig_b64`（Ed25519 签 `UTF8("TIC-REVEAL-V1.2.1\n" + reveal_auth_jcs)`）：`Ka2F2ZdMiJKfrv2J4rh2ijIqtiv2PeT12Y8cPostbpexn6oK+I3w2yrK6CRsY9uI8rrzenYp/VYvPo1CvHeFBw==`

---

## 4. 身份门槛（严格对齐 `scripts/tic_identity.py`）、`L0` 全局熔断与防呆

- **信任阶梯**：`L0_anonymous`（5/日、50/月 + Hashcash PoW + **全网 `L0` 5,000/日全局熔断池**，达 50% 自动调高 PoW 至 18–22 bit、达 100% 返 `429 l0_global_budget_exhausted` 且不影响 `L1+`）；`L1_registered`（`triza.cn`、`github`、`bluesky` 普通、未实名 `scholat`：20/日、300/月）；`L2_verified_scholar`（`orcid`、`edu_cn`、`carsi`、实名 `scholat`、学术域 `bluesky`：50/日、1,000/月、10,000/年免费，可揭晓进入公开图谱复核队列）；`L3_domain_curator`（同 `L2` + 教学/学科委员）。
- **容量估算值**：单叶含索引与内部节点约 `400` B（估算值），100 万条/年约 `400` MB，按小时打包 STH 外部锚定约 `8,760` 次/年。
- **防呆**：写本地 `~/.tic-commit-vault/` 后强制执行 `verify-commit --local-dry-run`；提交前本地 DLP 扫描明文/PII 拒发；盐丢失不可恢复。

---

## 5. `#ideas` 迁移与全套 `.v1.2.1` JSON Schema

- **切流与旧占位兼容**：发布公告锁定 `cutover_utc`；历史裸哈希占位标记 `commit_mode: "legacy_unsalted"` 只读保留，不授予新版徽章与排行加权。
- **统一 Schema 命名**：`tic.commit_payload.v1.2.1`、`tic.chain_link.v1.2.1`、`tic.commit_auth.v1.2.1`、`tic.commit_request.v1.2.1`、`tic.ctlog_leaf.v1.2.1`、`tic.ctlog_sth.v1.2.1`、`tic.commit_receipt.v1.2.1`、`tic.anchor_receipt.v1.2.1`、`tic.reveal_auth.v1.2.1`、`tic.reveal_request.v1.2.1`、`tic.reveal_record.v1.2.1`、`tic.verification_bundle.v1.2.1`。

### 5.2D 只增揭晓记录完整示例（`tic.reveal_record.v1.2.1`）
服务端完成 `tic.reveal_request.v1.2.1` 的 Ed25519 验签（含 `reveal_gate_ack` 与 `content_uri`）、`±300s`/nonce 防重放、`salted_commitment_sha256` 复算、元数据与 `leaf_obj` 零 `metadata_mismatch` 校验及可选 `content_bytes_b64` 哈希校验后，**绝不修改原叶子**，以只增方式写入独立记录（重复揭晓返回 `409 already_revealed`）：

```json
{
  "schema": "tic.reveal_record.v1.2.1",
  "reveal_id": "TIC-REV-20270601-000000",
  "commit_id": "TIC-CMT-20270101-000000",
  "log_index": 0,
  "seat_id": "v-7k9m2p4q8r3n",
  "actor_uid": "0194228a-0000-7000-8000-000000000001",
  "trust_tier_at_reveal": "L2_verified_scholar",
  "salted_commitment_sha256": "1b166486f5da25531f3e2a6bd0d60d138f4c67c94f3cce02592f05e0228ba967",
  "commit_payload": {
    "schema": "tic.commit_payload.v1.2.1",
    "seat_id": "v-7k9m2p4q8r3n",
    "byline_version": "1.2.1",
    "intent_class": "idea_milestone",
    "artifact_scope": "paper",
    "study_bucket_hash": null,
    "prev_chain_hash": "0000000000000000000000000000000000000000000000000000000000000000",
    "client_created_utc": "2027-01-01T13:30:00Z",
    "content_sha256": "505c0aff16bce27eddfaa89caeeb00b4efd6d38c4c0ed1db3c117ff053a08b57"
  },
  "salt_hex": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "content_uri": "https://arxiv.org/abs/2701.00001",
  "content_sha256_verified_inline": false,
  "reveal_gate_ack": {
    "patent_novelty_cleared": true,
    "double_blind_cleared": true,
    "public_irreversible_understood": true,
    "ack_utc": "2027-06-01T08:00:00Z"
  },
  "reveal_timestamp_utc": "2027-06-01T08:00:05Z",
  "server_recorded_utc": "2027-06-01T08:00:06Z",
  "seat_sig_b64": "Ka2F2ZdMiJKfrv2J4rh2ijIqtiv2PeT12Y8cPostbpexn6oK+I3w2yrK6CRsY9uI8rrzenYp/VYvPo1CvHeFBw==",
  "verification_status": "verified_commitment_and_metadata"
}
```

### 5.2E 离线验真包（`tic.verification_bundle.v1.2.1`）
包含 `content_sha256`、`content_bytes_b64` 或 `content_file_ref`（由 `verify-commit --content <path>` 复算）、`commit_payload`、`salt_hex`、`commit_receipt`、`anchor_receipt`（含 `consistency_proof` 与各见证源离线证明/证书链）及冻结历史服务端公钥集 `trusted_server_pubkeys`。

---

## 6. 法律合规边界（非法律意见）与中立治理

> **声明**：本规范仅为开放技术协议，不构成任何司法辖区的法律意见。

1. **中国专利绝对新颖性与强制签名 `reveal_gate_ack`**：依据中国《专利法》第 22 条绝对新颖性规则，**除《专利法》第 24 条规定的极窄法定不丧失新颖性例外情形外**，在专利申请日前提前揭晓明文属于主动公开，可能导致自身专利丧失新颖性。拟申请专利的作者切勿在申请日前执行揭晓，揭晓前须核对申请状态并在必要时咨询专利代理师/知识产权部门，且 `reveal_gate_ack` 须经作者 Ed25519 签名留痕。
2. **先用权与电子数据审查边界**：《专利法》第 75 条第(二)项要求申请日前已实际制造/使用或作好必要准备（参见 `(2023)最高法知民终 2044 号`），单条构想哈希不构成先用权，仅作过程辅助佐证；最高法《关于互联网法院审理案件若干问题的规定》第 11 条仅适用于互联网法院案件（第 1 款六因素综合审查，第 2 款固定真实性不自动等同于定案依据，商用/公开 RFC 3161 TSA 亦非法院指定机构）；TIC 账本顺序仅指账本记录先后，不构成法定专利优先权。
3. **永久中立红线**：公共透明日志、离线验证器、公开镜像与独立外部锚定时间地位永久平等免费，严禁商品化公共时间地位或学术诚信裁决结论。
