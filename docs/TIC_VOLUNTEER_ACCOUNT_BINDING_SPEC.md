# TIC 外部志愿者渐进身份与 `triza.cn` 账号绑定规范（v1.1）

> **设计原则**：零门槛匿名冷启动（无需 TRIZaNet 节点名） + 可选渐进账号绑定（支持 `triza.cn` / ORCID / GitHub 平等绑定） + 公开仓零隐私泄露（Zero-PII）

---

## 一、战略与治理评估：允许“无节点名起步，渐进绑定 `triza.cn` 账号”合理吗？

**结论：高度合理、且是大规模开源协作（Wikipedia + GitHub + ORCID）验证过的最高效治理范式。**

### 四大核心收益
1. **跨设备、跨轮次自动归集贡献**：同一位研究者在 ThinkPad、macOS、独立实验机（如 `v-triz-lineage`）或多台高校实验室电脑提交的零散批次，绑定同一个 `triza.cn` 账号后即可一键合并累计贡献与 WikiTrust 声誉等级。
2. **低阻力防女巫攻击（Sybil Defense）与权限分级**：
   - **L0 零门槛游客 / 公开代号**：无需注册即可下载 `TIC-Worker` 跑完首轮提交 E0 候选边，降低 90% 心理门槛；
   - **L1 已绑定账号（`triza.cn` / ORCID / GitHub）**：开放参与 `E1-t` 全文双盲核验、蜜罐质检（≥85% / κ≥0.65）与积分累积；
   - **L2 高校认证 / 核心节点（绑定 `triza.cn` + 高校邮箱或 TRIZaNet 签名节点）**：可自动导出可验签《研究生课程 TIC 贡献证明书》、参与跨学科缝合终审与 MartXData 算子分成结算。
3. **不丢历史功劳（事后可追溯认领）**：通过本地离线生成的单向盐承诺 `claim_commitment = SHA-256(local_secret || batch_sha256)`，志愿者可以先干活、几周后再注册绑定 `triza.cn` 账号，凭本地原盐密码学证明所有历史批次均归本人所有。
4. **守住学术中立与防锁定底线（两条硬护栏）**：
   - **Zero-PII（公开仓零私密）**：GitHub 公共仓库 `atlas/identity_bindings.jsonl` 严禁写入手机号、真名、密码、私钥或登录 Token，只存 `public_handle`、`provider`（`triza.cn` / `orcid` / `github`）、`account_ref_hash`（带域分隔符的单向哈希或公开匿名展示 ID）与 `claim_commitment`。
   - **平等开放生态**：`triza.cn` 是官方一站式集成账号（享积分、课程证明与 MartXData 结算），同时永久平等兼容 **ORCID** 与 **GitHub ID**，确保 TIC 公共知识公地永不被单一商业账号锁定。

---

## 二、密码学认领与绑定协议（3 步零摩擦流程）

### Step 1：离线产出批次时自动生成本地认领承诺（零注册）
志愿者在任意设备运行 `TIC-Worker`（或 `scripts/tic_claim_identity.py commit`）：
1. 本地自动生成 16 字节随机盐 `local_secret`（仅保存在本地 `~/.tic-volunteer/claim_receipts.json`，权限 `0600`，**永不上传**）；
2. 计算单向承诺：
   `claim_commitment = SHA-256("tic-claim-v1:" + local_secret + ":" + batch_sha256)`
3. 仅将 `claim_commitment` 写入公开提交的 `.manifest.json`，随 JSONL 批次一同回传。

### Step 2：可选渐进绑定 `triza.cn` 账号（或 ORCID / GitHub）
当志愿者决定升级为 L1/L2 或认领多机历史批次时：
- **在线模式（推荐，对接 `triza.cn`）**：登录 `triza.cn` → 打开「TIC 贡献认领」页面（待 `dev71` 开放 `POST /api/tic/claim-bind`）→ 输入公开代号 + 本地 `local_secret` + `batch_sha256`（服务端在内存验证 `SHA-256` 命中后即丢弃原盐，仅颁发只增不改绑定回执写入 `atlas/identity_bindings.jsonl`）；
- **离线自证模式（CLI）**：运行 `python3 scripts/tic_claim_identity.py bind --handle v-triz-lineage --provider triza.cn --account-ref "triza_pub:xxxx" --batch-sha256 <sha> --secret <local_secret>` 生成可验证的只增不改绑定记录。

### Step 3：四账分离的只增不改贡献台账
- `atlas/identity_bindings.jsonl`（公开、只增不改）：记录 `public_handle` ↔ `account_ref_hash` ↔ `verified_commitments[]`；
- `atlas/contributor_ledger.jsonl`（公开、只增不改）：按 `public_handle` 分列 `submitted / candidate_dedup / seam_connected / e1t_adopted / audit_corrections` 四本账；绑定账号后汇总视图自动聚合该账号名下所有 `public_handle` 的贡献总账。
