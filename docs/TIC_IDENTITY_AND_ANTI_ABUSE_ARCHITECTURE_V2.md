# TRIZa Ingenuity Commons (TIC) — 学术社交身份、12 位防扫号代号与抗女巫预留架构（v2.0）

> **状态**：核心校验模块与客户端生成已落地（`scripts/tic_identity.py`、`scripts/tic_claim_identity.py`、`tools/tic-volunteer/run.py`、`scripts/tic_conflict_resolver.py`）；服务端（`triza.cn/tic/`）按本规范预留三层表结构与中间件，1 万人以内继续保持**免登录零门槛体验**，未来扩容至 **1 亿用户无需重构数据库或迁移历史账本**。

---

## 1. 为何必须立刻从 8 位十六进制升级为 12 位校验代号（绝不补 `0000`、绝不前 8 位匹配）

截至 2027-01-01，主图谱与台账累计仅分配 **8 个 `v-*` 代号**（其中 7 个为老 8 位十六进制 `v-1c26c444 / 3984f114 / 477d68c9 / 50c56c8d / 58ef3f30 / 802ad9f2 / 8e2a9ca9`，1 个为 `v-triz-lineage`），此刻升级几乎零历史包袱。

| 代号方案 | 编码空间 | 50% 首撞阈值（生日悖论） | 10 万人撞车率 | 1 亿人预期撞号 | 1 亿人扫号命中率 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 旧版 `v-<8 hex>`（32-bit） | $4.29 \times 10^9$ | **77,163 人** | 68.78% | **115.5 万次** | 2.33%（平均 43 次猜中 1 人） |
| **新版 `v-<11 Base32 + 1 GF(32)校验>`（55-bit，精确 12 位）** | **$3.60 \times 10^{16}$** | **2.23 亿人** | **0.000014%** | 服务端零撞号 | **$2.78 \times 10^{-9}$（3.6 亿次中 1）** |
| 内部主键 `UUIDv7`（122-bit 随机 + 48-bit 毫秒时间戳） | $5.32 \times 10^{36}$ | $2.71 \times 10^{18}$ 人 | 0% | 0 | 不可枚举 |

### 两条绝对安全铁律
1. **严禁把老 8 位补 `0000` 充当 12 位**：补零不增加任何熵，反而暴露老先锋账号便于定向扫号。
2. **严禁按“前 8 位前缀”模糊匹配老 ID**：前缀截断会导致新 12 位 ID 意外劫持或碰撞老先锋席位。正确做法是**全字符精确匹配（Exact Match Only）**：
   - 老 7 位先锋的 `v-[0-9a-f]{8}` 作为 `legacy_v8` 永久豁免保留（本地 `~/.tic-volunteer/profile.json` 无感续用）；
   - 从即日起所有新生成代号均为 `v-<11 位 Crockford Base32 + 1 位 GF(32) 校验位>`（精确 12 位，剔除易混字符 `i/l/o/u`，100% 捕获单字符抄错与相邻字符互换错）。

---

## 2. 三层解耦身份模型（`0 → 1 亿` 零重构）

```
[第 1 层：不可变内部主键]   actor_uid (RFC 9562 UUIDv7, 128-bit)
                                │
         ┌──────────────────────┼──────────────────────┐
         ▼                      ▼                      ▼
[第 2 层：公开代号与名片]  [第 3 层：多源身份绑定]   [防冒名席位密钥]
- v-<12位 Base32+校验>     - 登录易 triza.cn (L1)    - tic-seat-v2
- legacy_v8 (精确兼容)     - ORCID Mod 11-2 (L2)    - 256-bit 本地 seat_secret
- 可改 @handle (防抢注)    - GitHub 数字ID+SSH (L1)  - TOFU seat_fingerprint
- 实名 / 昵称 / 单位展示   - Bluesky did:plc (L1/L2) - 每批 HMAC-SHA256 防冒名
                           - 学者网 SCHOLAT (L2)
                           - CARSI / .edu.cn (L2)
```

### 预留的 6 大主流学术与社交身份协议（`scripts/tic_identity.py` 已内置校验器）
1. **ORCID**：强制校验 16 位格式与 **ISO 7064 Mod 11-2 校验位**（支持末位 `X`），OAuth 核验后直授 `L2_verified_scholar`。
2. **GitHub**：强制绑定**不可变数字 `github_user_id`**（避免改 `@username` 断链）+ 可变 `@handle` + 可选 SSH Key 指纹 / Passkey 签名证明。
3. **Bluesky / ATProto**：强制绑定**不可变 `did:plc:<24 base32>` 或 `did:web:<domain>`** + 域名自证句柄（若绑定 `.edu.cn` / `.edu` 等高校域名可升级 `L2_verified_scholar`）。
4. **学者网（SCHOLAT）**：绑定学者网个人主页标识（如 `scholat.com/ytang`），预留 `real_name_verified`（实名学者认证）与 `course_certified`（课程认证）字段，支持 `SCHOLAT OAuth` 互认与 Byline/E2 徽章回写。
5. **CARSI / 教育网 `.edu.cn`**：支持中国高校统一身份认证（SAML2 `eduPersonTargetedID`）与学术邮箱 DKIM/Magic Link 核验；**公开仓库严格零 PII（原始邮箱仅本地/服务端加盐哈希，公开账本仅留机构域名如 `bupt.edu.cn` / `scnu.edu.cn`）**。
6. **登录易（`triza.cn`）**：支持微信/飞书一键扫码、Passkey/WebAuthn、邮箱无密链接；登录后允许自由设置**实名或昵称**，并凭本地 `~/.tic-volunteer/claim_receipts.json` 的 256-bit `local_secret` 零摩擦认领全部早期匿名贡献。

---

## 3. 早期冷启动即生效的四大防攻击护栏

| 威胁类型 | 攻击方式 | 防御机制（已落地 + 服务端契约） |
| :--- | :--- | :--- |
| **1. 冒名投毒** | 攻击者从 GitHub 抄下公开 `v-*` 代号，伪造垃圾批次污染他人信誉 | `tic-seat-v2`：`profile.json`（`0600`）生成 256-bit `seat_secret`；首次交件 TLS TOFU 钉死 `seat_fingerprint`，后续每批须附 `X-TIC-Seat-Proof`（HMAC-SHA256 + 时间戳防重放），仅知 `v-*` 立即拒收 `403`。 |
| **2. 扫号枚举** | 探测接口批量猜测有效 ID 抓取用户画像 | 55-bit 空间（1 亿人下 3.6 亿次才中 1）+ 校验位前置过滤 + 服务端严禁递增 ID + 查询接口统一模糊返回与恒定耗时 + 按 IP/ASN 令牌桶限流。 |
| **3. 抢注占坑** | 批量抢注名校/名师/官方句柄 | `validate_custom_handle()` 内置保留词库（屏蔽 `v-/u-/tic-/did-` 前缀与 `admin/triza/bupt/tsinghua/scnu/scholat/orcid` 等机构与官方词）；机构认证须经实名核验。 |
| **4. 女巫刷互证 / 刷 E2** | 批量注册马甲 `v-*` 互相“碰撞转强化”或劫持盲审投票 | ① 信任分层：`L0` 匿名只能交待核 `E0` 且限配额，绝不可自动晋升 `E1/E2` 或参与高权重 `E2` 裁决（`E2` 裁决需 `L2` 实名学者或蜜罐金标准达标）；② `tic_conflict_resolver.py` 接入 `actor_uid_map`，同一 `actor_uid` 名下多个别名互撞强制归为 `self_repeat`（0 互证）；③ 同 IP/ASN/行为指纹簇自动降权。 |

---

## 4. 服务端（`@dev71`）三层预留表结构参考（PostgreSQL / SQLite 通用）

```sql
-- 1. 不可变主体表（所有贡献/互证/冲突外键绑定 actor_uid）
CREATE TABLE tic_actors (
    actor_uid       CHAR(36) PRIMARY KEY,              -- RFC 9562 UUIDv7
    trust_tier      VARCHAR(32) NOT NULL DEFAULT 'L0_anonymous',
    display_name    VARCHAR(80),                       -- 实名或昵称（登录易可随时编辑）
    display_mode    VARCHAR(16) NOT NULL DEFAULT 'pseudonym', -- pseudonym | nickname | real_name
    institution     VARCHAR(120),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. 公开代号/句柄表（1:N，精确匹配，禁止前缀匹配）
CREATE TABLE tic_public_aliases (
    alias           VARCHAR(48) PRIMARY KEY,           -- v-<12位> | legacy v-<8hex> | @handle
    actor_uid       CHAR(36) NOT NULL REFERENCES tic_actors(actor_uid),
    alias_kind      VARCHAR(24) NOT NULL,              -- v2_base32_12 | legacy_v8 | custom_handle
    seat_fp_sha256  CHAR(64),                          -- TOFU 钉死的 tic-seat-v2 指纹
    is_primary      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. 多源学术与登录凭证绑定表（1:N，支持 6 大平台零重构接入）
CREATE TABLE tic_auth_bindings (
    binding_id      CHAR(36) PRIMARY KEY,              -- UUIDv7
    actor_uid       CHAR(36) NOT NULL REFERENCES tic_actors(actor_uid),
    provider        VARCHAR(24) NOT NULL,              -- triza.cn | orcid | github | bluesky | scholat | carsi | edu_cn
    provider_uid    VARCHAR(160) NOT NULL,             -- 不可变外键（ORCID / GitHub数字ID / did:plc / scholat slug / CARSI ePTID哈希）
    display_handle  VARCHAR(160),                      -- 可变展示句柄（如 @handle / scholat.com/ytang）
    inst_domain     VARCHAR(120),                      -- 已核验高校域名（如 scnu.edu.cn / bupt.edu.cn）
    proof_kind      VARCHAR(32) NOT NULL,              -- oauth | passkey | ssh_sig | did_doc | carsi_saml2_idp | dkim_magic_link
    verified_at     TIMESTAMPTZ,
    UNIQUE (provider, provider_uid)
);
```

---

## 5. 分阶段演进节奏
- **阶段 1（`< 1 万人`，当前）**：免登录零门槛保热情；新客户端即刻启用 12 位校验代号 + 本地 `UUIDv7` + `seat_secret`；服务端按上述三表存库并开启防枚举限流与 TOFU 防冒名。
- **阶段 2（`1 万 – 100 万人`）**：上线「登录易」扫码/Passkey 与一键认领合并历史 `claim_receipts`；开放添加实名/昵称与 ORCID / GitHub / Bluesky / 学者网 SCHOLAT 绑定；`E2` 高权重仲裁要求 `L2` 实名学者或蜜罐达标。
- **阶段 3（`100 万 – 1 亿人`）**：全面接入 CARSI / 高校统一认证与服务端发号（零撞号）；启用图谱级反女巫聚类风控与机构/课程编委共治（`L3`）。
