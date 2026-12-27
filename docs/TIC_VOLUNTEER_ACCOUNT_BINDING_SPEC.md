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
4. **守住学术中立、防锁定与反推隐私底线（三条硬护栏，已吸收 `dev71` RC2.2 安全审查意见）**：
   - **Zero-PII 且禁止公开可穷举账号指纹**：GitHub 公共仓库严禁写入手机号、真名、密码、私钥、登录 Token 或可字典反推的账号哈希；公开仓仅留不透明随机 `binding_id` 与首次提交冻结的 `claim_commitment`，`binding_id ↔ 外部账号` 映射留在认证服务私库内；CLI 自报绑定不予采信，须经服务端一次性挑战核验。
   - **三层渐进通道，平衡「登录易」产品价值与全球志愿者零摩擦**：
     - **L0 零注册起步**：无需装任何 App 或建账号（`TIC-Worker-RC2.2` 默认本地生成 `~/.tic-volunteer/claims/<sha>.json`），0 阻力吸纳全球首波贡献者；
     - **L1 学术/开源轻绑定（GitHub OAuth / ORCID / 高校 `.edu` 邮箱）**：网页 10 秒直登，打消海外学者与极客对装独立 App 的顾虑，守住公共知识公地的中立形象；
     - **L2 登录易 App 无密码扫码绑定 `triza.cn`（高阶安全通行证，而非入场拦路虎）**：将「登录易」精准定位于强防钓鱼/强防替考/高价值结算刚需场景——① 一键签发防伪《高校研究生课程 TIC 电子学分证明》；② 免密登录 TRIZaNet 多 Agent 席位与桌面端全套插件；③ MartXData 开放算子收益结算、高价值 Parquet 子图积分兑换与企业赞助奖学金发放；④ STSC / 领域维护者 3-of-5 多签密钥保护。由真实高阶刚需拉动装机，转化与留存远高于“门口硬拦”。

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
