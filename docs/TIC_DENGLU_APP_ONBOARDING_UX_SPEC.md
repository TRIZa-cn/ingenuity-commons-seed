# `https://triza.cn/tic/` 渐进引导下载「登录易 App」与扫码接入 TRIZaNet 流程设计（v1.0）

> **目标**：在不破坏外部志愿者“零注册、零门槛”参与体验的前提下，在 `https://triza.cn/tic/` 志愿任务看板的关键触点自然引导志愿者下载 **登录易 App**、扫码无密码注册/登录 `triza.cn` 账号，并顺滑加入 **TRIZaNet** 协作网络。  
> **上线策略**：前端组件与后端绑定接口现在即按 **特性开关（Feature Flag）** 预埋就绪并完成自测，**待登录易 App 正式发布当天一键开启上线**。

---

## 一、核心 UX 原则（防劝退、高转化）

1. **绝不拦门（Zero-Friction First）**：游客/匿名志愿者的「领题 → 跑包 → 交回」3 步极简流程 100% 保持原样；**禁止**首次打开页面弹窗、禁止强制登录后才允许领题或交件。
2. **顺势转化（Value-First Triggers）**：只在用户产生真实刚需（保住历史功劳、跨设备合并贡献、同时领多题、加入协作网/拿课程证明）的瞬间出现软引导。
3. **Zero-PII 与防冒领红线**：沿用 [TIC_VOLUNTEER_ACCOUNT_BINDING_SPEC.md](./TIC_VOLUNTEER_ACCOUNT_BINDING_SPEC.md) 的密码学认领协议，公开看板默认仍展示公开代号或用户自选昵称，绝不泄露手机号或真名。

---

## 二、页面上的 3 个黄金引导触点

| 触点位置 | 触发时机（用户心理） | 引导文案与动作设计 | 预期转化率 |
| :--- | :--- | :--- | :---: |
| **触点 A：交件成功 / 审核通过回执卡下方（主转化位）** | 志愿者刚交完 `TIC-*.zip`、看到「核验通过 / 已计入贡献流水」，处于成就感最高点，最想把功劳记在自己名下 | 展示柔和边框卡片：**「把本次贡献永久归到你的名下，并加入 TRIZaNet 协作网（推荐）」**<br>列 3 条真好处：① 自动合并多台设备的历史贡献；② 免密一键加入 TRIZaNet 协作网与桌面端工具；③ 解锁最多 3 项并发任务槽位与高校课程/学术贡献证明。<br>按钮：`[扫码下载登录易 App / 绑定 triza.cn]` ｜ 弱化次按钮：`暂不绑定，继续匿名参与` | ★★★ 最高 |
| **触点 B：领题确认条 & 24h 倒计时旁（刚需位）** | 匿名认领后看到「24 小时未交自动回池」且「匿名代号仅限同时领 1 题」 | 仅 1 行轻量提示条：`💡 需要跨设备续领、到期提醒或同时认领 3 项任务？用登录易 App 扫码注册 triza.cn 账号即可解锁 → [去绑定]` | ★★☆ 中高 |
| **触点 C：顶栏右上角 + 贡献流水 `v-xxxxxxxx` 旁（常驻位）** | 老志愿者回头查流水或换电脑归集功劳 | ① 顶栏右侧轻量胶囊：`登录易扫码 / 绑定 triza.cn`；<br>② 流水页每条 `v-xxxxxxxx` 旁小链：`认领此代号`（点开直达绑定弹窗）。 | ★☆☆ 稳定 |

---

## 三、两步极简扫码与入网闭环（弹窗交互）

点击任意触点后打开统一的 **「登录易扫码注册 `triza.cn` 并加入 TRIZaNet」双栏轻量弹窗**（手机端自动改为上下折叠）：

### Step 1：扫码下载 / 扫码注册（双栏一步到位）
- **左栏（首次使用 · 下载登录易 App）**：
  - 展示 **登录易 App 统一自适应下载二维码**（扫码自动识别 iOS / Android）+ 1 句说明：“登录易是无密码安全认证 App，扫码即可安全注册 `triza.cn`，无需记密码、防钓鱼。”
  - 手机端访问时直接提供 `[一键前往下载登录易 App]` 按钮。
- **右栏（已安装 · 扫码注册/登录 `triza.cn`）**：
  - 展示 `triza.cn` 实时登录易扫码会话二维码（自动轮询状态 + 过期刷新）。
  - 底部提供学术中立补充说明：海外/极客贡献者亦可继续匿名或后续绑定 ORCID / GitHub。

### Step 2：自动认领历史代号 + 一键接入 TRIZaNet（扫码成功后自动切换）
扫码登录 `triza.cn` 成功后，弹窗自动进入完成态：
1. **历史贡献无痛认领**：
   - 自动读取浏览器本地记录的 `worker_id`（如 `v-1c26c444`），引导用户上传或粘贴本地 `~/.tic-volunteer/claim_receipts.json` 中对应批次的 `local_secret`（或使用原领题会话凭证）；
   - 调用 `POST /api/tic/claim-bind` 完成一次性挑战核验（服务端在内存比对 `SHA-256("tic-claim-v1:" + local_secret + ":" + batch_sha256) == claim_commitment` 后即刻丢弃原盐，仅在只增不改账本记录不透明 `binding_id`）。
2. **顺滑进入 TRIZaNet 协作网**：
   - 展示清晰动作卡：**「已开通 `triza.cn` 账号，立即加入 TRIZaNet 协作网」**
   - 提供两个直接入口：
     - `[下载 TRIZa 桌面端 / 插件（https://triza.cn/app/#downloads）]`（登录易扫码一键入网，支持多 Agent 协同、Byline 记功与高阶任务）；
     - `[返回任务看板（已解锁 3 个并发任务槽位）]`。

---

## 四、给 `dev71` 的预埋与特性开关规格（等待登录易发布同步上线）

为避免等登录易 App 正式上架时临时赶工，建议现在即按如下配置预埋完毕并完成全流程自测：

```json
{
  "denglu_onboarding": {
    "mode": "hidden",
    "app_name": "登录易 App",
    "download_url": "https://triza.cn/app/#denglu",
    "download_qr_image": "/tic/assets/denglu_download_qr.png",
    "trizanet_downloads_url": "https://triza.cn/app/#downloads",
    "max_concurrent_leases_anonymous": 1,
    "max_concurrent_leases_bound": 3
  }
}
```

- **`mode = "hidden"`（当前默认值）**：页面完全不渲染登录易引导入口，不影响现网极简体验；可通过内部 URL 参数 `?preview_denglu=1` 供团队提前走查验收。
- **`mode = "preview"`（可选预热态）**：显示“登录易 App 即将发布，敬请期待”柔和预告。
- **`mode = "live"`（登录易 App 发布当天一键切换）**：填入正式应用商店/下载页 URL 与二维码图片，改 1 行配置即刻全量上线，零代码改动！

---

## 五、最小验收清单（发版前自检）

1. `mode = "hidden"` 时，`https://triza.cn/tic/` 页面与现网行为 100% 一致，游客仍可零注册完成领题、交件、查流水；
2. `?preview_denglu=1` 桌面端（1440px）与手机端（393px）下，触点 A/B/C 与双栏弹窗布局无遮挡、无横向滚动条；
3. 伪造 `local_secret` 或他人 `worker_id` 调用 `POST /api/tic/claim-bind` 必被 `403` 拒绝；服务端日志与公开 `identity_bindings.jsonl` 严禁落盘原盐、手机号或真实姓名。

---

## 6. Online-Form Alignment & Campus-NAT Hardening (2026-12-28 QA Addendum)

Per end-to-end anonymous-volunteer QA by `anqi-codex`, the following P0/P1 alignments are locked for `https://triza.cn/tic/`:

1. **Campus-NAT Isolation (P0)**: Concurrency limit (1 active claim for anonymous / 3 for bound `triza.cn` accounts) and `POST /tic/mine` ownership MUST be keyed by a browser-generated anonymous `volunteer_session_token` (stored in `localStorage` / `HttpOnly` cookie), **never** by client IP alone—preventing university classrooms sharing one NAT egress IP from triggering cross-user `409` collisions or state leakage.
2. **Form & Source Hardening (P0)**:
   - Escape `-` in HTML5 `pattern="[a-z0-9][a-z0-9_\-]{2,47}"` for Chrome `/v` regex mode compatibility;
   - Mirror all task source files (e.g., `REV-02`, `REV-03`) on same-origin `triza.cn` with non-empty `seed_ids`/`edge_ids`, and enforce `target="_blank" rel="noopener"` on every external link to prevent unsaved form loss;
   - Show inline `409` feedback next to the clicked card button and provide an explicit **Release Claim (释放/放弃认领)** action.
3. **Trigger A/B/C & Dual-Mode Claim Binding (P1)**:
   - In the current asynchronous web-form review flow, **Trigger A** mounts directly beneath the post-submission **"Submitted · SHA-256 Receipt Card"**, highlighting real user value (review-approval notification, permanent receipt backup against cache clearing, 3 concurrent slots, and university course certificates);
   - `POST /api/tic/claim-bind` supports **both** (a) RC2.5+ offline package `v-xxxxxxxx` + `claim_commitment` preimage verification, and (b) web-form `alias` + `receipt_sha256` + `volunteer_session_token` verification.
