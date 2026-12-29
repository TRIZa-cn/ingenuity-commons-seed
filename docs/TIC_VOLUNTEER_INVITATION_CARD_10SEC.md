# 倕思薪火（TIC）外部志愿者 30 秒零门槛上手指南 & 邀请人 10 秒转发话术卡

网页人工核查可直接访问 https://triza.cn/tic/ 。本地补图完成后，可在 https://triza.cn/tic/#upload 选择结果 ZIP 并保存回执。保留本机私密凭证。三种渠道任选一种，避免重复提交。
> **适用对象**：高校师生、科研人员、工程师、跨学科爱好者，以及希望用自己本机 AI Agent（Claude / Codex / Cursor / Antigravity 等）协助补图的外部志愿者。  
> **核心原则**：**零注册、免审批、免装 Git、免装 App、只读查公开文献、绝不自动上传、私密认领凭证留在本机**。

---

## 一、官方最新版启动包（固化在 `main` 主干）

- **当前正式版**：`TIC-Worker-RC2.6.zip`（内置 10 大学科 R360 快照，3,790 节点、4,867 边，33 项自动测试通过）
- **主干下载地址**：  
  `https://raw.githubusercontent.com/TRIZa-cn/ingenuity-commons-seed/main/docs/downloads/TIC-Worker-RC2.6.zip`
- **官方整包 SHA-256 校验清单**：  
  `https://raw.githubusercontent.com/TRIZa-cn/ingenuity-commons-seed/main/docs/downloads/TIC-Worker-RC2.6.zip.sha256`
- **官方整包 SHA-256 值**：  
  `de0d29217e6a1d41e118a76d18d47c67f02a5d3bb9365a804a167188a061bff1`

---

## 二、外部志愿者 3 步零摩擦上手（30 秒开跑）

需要本机已安装 **Python 3.11+**（无需 Git、无需登录任何网站、无需提前向协调人申请代号或学科）。

### 第 1 步：下载并解压到独立目录
- 下载 `TIC-Worker-RC2.6.zip`（可对照上方官方 SHA-256 核验），解压到任意空文件夹。
- （可选）Windows 双击 `check.bat` 或终端执行 `python -B run.py --check` 进行离线完整性自检。

### 第 2 步：两下回车（或一条命令）跑一轮公开书目检索
- **人类直接操作**：
  - Windows 双击 `run.bat`（macOS / Linux 执行 `sh run.sh`）；
  - 提示 `Public ID` 时**直接回车** → 自动生成并持久化可复用的 `v-<8位随机码>` 公开代号（保存在 `~/.tic-volunteer/profile.json`）；
  - 提示 `Domain number [0]` 时**直接回车** → 自动选择当前全图缺口最大的学科（`0 = auto`，覆盖 10 大支柱），也可按需输入 `1–10` 指定学科。
- **交给你的本机 AI Agent 操作**（包内自带 `skills/tic-volunteer/SKILL.md` 技能说明）：
  - 直接在解压目录运行 `python -B run.py --auto`（或 `python -B run.py --worker v-yourname --domain 10`）。
- **可选私有 OpenAlex Key（提升个人配额）**：
  - 可在 `https://openalex.org/settings/api` 领取个人免费 Key；Windows 双击 `run-key.bat`（macOS/Linux 执行 `sh run.sh --key`），**务必仅由本人在终端隐藏输入，绝不要让 AI Agent 代填或写入聊天记录**。

### 第 3 步：回传结果包（无自动上传，人工可控）
- 本轮结束后，目录会生成一个 `TIC-<代号>_<时间戳>.zip`（仅含公开书目 JSONL 与清单，**不含任何密钥或隐私**），终端打印一行 `TIC-SUBMIT <代号> <SHA-256>`。
- 请将**该结果 ZIP** 与 **`TIC-SUBMIT` 这一行**发回邀请人（或已有仓库权限者仅提 PR 到 `worker/<代号>` 分支）即可。
- **切勿发送**：`~/.tic-volunteer/claims/`（这是你以后证明贡献归属的本地私密认领凭证，请自行私密备份）、个人 API Key 或整个解压目录。

### 十大学科编号速查（默认 `0` 自动均衡）

| 序号 | 学科支柱 | 序号 | 学科支柱 |
| :---: | :--- | :---: | :--- |
| **`0`** | **默认推荐（auto：自动补缺口最大学科，直接回车）** | `6` | 数学与博弈（Math & GameTheory） |
| `1` | 计算与 AI（Computing & AI） | `7` | 系统与标准（Systems & Standards） |
| `2` | 网络安全（Cybersecurity） | `8` | 硬件（Hardware） |
| `3` | 世界模型（World Models） | `9` | 化学与材料（Chemistry & Materials） |
| `4` | 生物医学（Biology & Med） | `10` | 人文、教育与科技政策（Humanities, Education & Policy） |
| `5` | 物理（Physics） | | |

---

## 三、邀请人 10 秒转发话术卡（直接复制发送，杜绝起跑卡顿）

### 话术 A：发给团队外朋友 / 外部 AI Agent 用户（微信 / 邮件直接粘贴）

> 诚邀一起参与永久开源的 **「倕思薪火（TIC）」人类思想谱系计划**（交互星河全图：`https://triza-cn.github.io/ingenuity-commons-seed/river.html`）！
>
> 最新 **RC2.6** 启动包已支持**免注册、免审批、两下回车（或交给你的 AI Agent 一键跑）**：
> - 下载地址：`https://raw.githubusercontent.com/TRIZa-cn/ingenuity-commons-seed/main/docs/downloads/TIC-Worker-RC2.6.zip`
> - 官方校验：`https://raw.githubusercontent.com/TRIZa-cn/ingenuity-commons-seed/main/docs/downloads/TIC-Worker-RC2.6.zip.sha256`
> - 整包 SHA-256：`de0d29217e6a1d41e118a76d18d47c67f02a5d3bb9365a804a167188a061bff1`
>
> **30 秒上手**：解压后双击 `run.bat`（macOS/Linux 跑 `sh run.sh`）**直接按两次回车**，或直接把包交给你的 AI 跑 `python -B run.py --auto`（**无需找协调人申请代号或学科**，会自动生成可复用的 `v-` 公开代号并按最薄弱学科跑一轮；只读查 OpenAlex 公开书目，绝不自动上传）。跑完把生成的 `TIC-*.zip` 和终端里的 `TIC-SUBMIT` 一行发回我就行，私密认领凭证会自动留在你本机 `~/.tic-volunteer/claims/` 供后续署名记功！

### 话术 B：发给高校研究生课程试点同学（课堂作业 / 文献精读）

> 同学们：本次《文献精读 / 科研方法论》课程实践接入永久开源的 **「倕思薪火（TIC）」人类思想谱系计划**。请下载官方 `TIC-Worker-RC2.6.zip`（主干链接与 SHA-256 见上），解压后运行 `python -B run.py --worker v-<你的公开自选代号> --domain <对应学科编号>` 产出本轮公开书目候选，并按课程要求附对你所选 3–5 篇文献的**原文方法依赖 vs 纯背景引用人工复核说明**（含证伪/阴性结果同等加分）。请务必**私密备份**本机 `~/.tic-volunteer/claims/` 认领凭证，切勿上传或转发给他人；只提交生成的 `TIC-*.zip`、`TIC-SUBMIT` 行与人工精读核验记录。

---

## 四、严格安全与学术规范边界（必读）

1. **引文候选 ≠ 思想继承**：自动抓取仅产出 `E0` 引文候选，不直接等同于思想传承或最终贡献份额；入主图须经独立复核（`E1-t` 原文证据核验、剔除误归类与书评、跨学科边人工确认）。
2. **尊重 OpenAlex 配额**：单进程串行限速、默认缓存 24 小时；收到 `HTTP 429` 会自动保存断点并停机（严禁清缓存、换网或多人共用密钥绕限），额度恢复后原目录重跑即可断点续采。
3. **零隐私与本地优先**：不收集实名、不绑定账号、不上传任何私有草稿；后续如需跨设备归集贡献、开具高校电子学分证明或接入高阶评审，可再按需通过本机 `claims` 凭证自愿认领。
