# 倕思薪火（TIC）跨年开源志愿者招募令 & 30 秒极简上手指南（RC2.8 正式版）

> **最新更新**：2027 年 1 月 1 日 ｜ **当前实跑基线**：**8,633+ 节点 / 11,516+ 引用边**（覆盖 10 大基础与交叉学科支柱，永久 CC BY-SA 4.0 数据 + Apache-2.0 代码，全球开放，零地缘政治排斥）
> **网页人工微批次复核**：https://triza.cn/tic/ ｜ **本地补图在线直传交件**：https://triza.cn/tic/#upload
> **核心原则**：**零注册、免审批、免 GitHub、免装 App、0 费用、只读查公开文献、默认不自动上传、私密认领凭证留在本机**。

---

### 志愿者、教师和学生如何参与

- **志愿者**可直接打开[论文核查台](https://triza.cn/tic/#review)，选择「复核分歧」。游客可以补证，独立盲核请先登录。没有足够依据可选「证据不足」，说明查过的位置。参与过该条原始判断，请释放任务。
- **教师**可安排不同同学独立查阅原文，先各自提交，再讨论分歧。不要共享账号或在提交前公布参考答案。
- **学生**请写明页码、章节或参考文献序号，保留提交回执。至少两位独立核查人提交后，管理员 核对原文，逐份确认贡献。复现、纠错和新增分别记录，同一人重复提交不重复计功。
- **Byline 1.0.2 选装**，网页核查与补图无需安装。已有仓库权限请用 [GitHub 下载 ZIP](https://github.com/TRIZa-cn/triza-byline/releases/download/v1.0.2/triza-byline-1.0.2.zip)；普通参与者请在[官网下载中心](https://triza.cn/app/#downloads)登录后选择 TRIZa Byline，无需 GitHub 账号。校验值为 `af4bb0ffe1c83d606f548e3099fa7de7c3517bd95956982dedf7bd724b701a3c`。

### 论文自查即共创，记下谁贡献了什么

- **论文离线自查 + 顺手共创（`triza-paper-audit v1.3.1`）**　用永久开源的 [TRIZa Paper Audit（GitHub）](https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1)（或 [官网下载中心](https://triza.cn/app/#downloads)）在**本机 100% 离线**体检已发表论文或未发表草稿（覆盖统计一致性、AI 幽灵文献、转引连错复制与图像取证）。未发表稿件严格零外发、请勿交原稿；已发表论文自动定位的公开 `E1-auto` 候选引用边，在 [TIC 交件页](https://triza.cn/tic/#paper-audit) 逐条核对知情清单并明确同意后才上传待审，顺手为自己与课题组在人类思想星河中标定位置（参见发起人 [369 篇生涯论文 0 隐私公开自查示范报告](https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md)：0 撤稿、0 幽灵文献、产出 1,135 条公开 `E1-auto` 候选边）。
- **外部独立双盲验证（150 题基准）**　欢迎高校学者与研究生打开 [150 题跨学科方法继承匿名盲标工作台](https://triza.cn/tic/cish-gold150.html)（不填姓名邮箱、不记 IP，自选随机代号提交），独立校验“方法继承 vs 背景引用”金标准。
- **团队贡献与先存证后公开（`triza-byline v1.0.2`）**　用 TRIZa Byline 记录成员和 Agent 如何提出、扩展、验证、质疑或证伪想法。可在[贡献存证页](https://triza.cn/tic/#ideas)先交 SHA-256 占位、留存本地原件与回执，成果公开并获授权后再交同一份脱敏证据，经管理员核实先后后标注首发、强化、相关或相反关系。辅助构思的 `triza-ideation` 和分析问题与矛盾的 `triza-problem-analysis` 计划后续开源。

## 一、跨年 7 天开源联合冲刺目标（2026.12.30 → 2027.01.06）

趁着 2026→2027 跨年第一周（至 **2027 年 1 月 6 日** WDO 世界数据大会分论坛议题征集截止日），我们发起 **分批有序、齐心协力** 的开源共建冲刺，共同挑战新年首版「三层金字塔」里程碑：

1. **底层 · 100,000 开放候选谱系节点（E0）**——10 大基础与交叉学科全景底盘；
2. **中层 · 10,000+ 全文方法继承证据边（E1-t）**——剥离“空心礼节性背景引用”，还原真实技术血脉；
3. **顶层 · 1,000+ 双盲人工复核基石边（E2）**——**阴性结果与严格证伪（有效挑错）与正面验证同等甚至加权（1.0×–1.5×）记入 Byline 贡献台账**。

> 核查任务按可用名额派发，已交件可在原浏览器查看回执。

---

## 二、官方最新版启动包（RC2.8 · 官网已提供）

- **官网下载包**：[TIC-Worker-RC2.8.zip](https://triza.cn/tic/TIC-Worker-RC2.8.zip)，内置 6,483 节点和 8,375 条边的离线快照。官网全图独立更新。
- 解压到新目录，沿用原公开代号。Python 3.11+ 下先运行 `python3 -B run.py --check`，再运行 `python3 -B run.py --auto --lease`。Windows 可将 python3 换成 py -3。仅在本人同意后运行 `python3 -B run.py --upload on`，只续交用 `--resume`，关闭用 `--upload off`。不要分享用户目录中的私密凭证。
- **官网下载地址**：
  `https://triza.cn/tic/TIC-Worker-RC2.8.zip`
- **官方整包 SHA-256 校验清单**：
  `https://triza.cn/tic/TIC-Worker-RC2.8.zip.sha256`
- **官方整包 SHA-256 值**：
  `ee6cf32254f8570a9a9788148a6f75f0cbe292013d1adfd9334e616f1cace72b`

---

## 三、三种零门槛参与方式

### 方式 1：自查即共创 · 100% 本地离线体检论文并顺手标定思想坐标（`triza-paper-audit v1.3.1` · 推荐学者与课题组）
1. **获取工具**：开源直链 `https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1`（Apache-2.0，亦可在 `https://triza.cn/app/#downloads` 下载），先看发起人自查公开范例：[369 篇生涯论文 0 隐私深度自查报告](https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md)；
2. **本机离线排雷**：在自己电脑 100% 离线核查已发表论文或未发表草稿的统计一致性（`statcheck` / `GRIM` / `GRIMMER` / `Carlisle`）、AI 幽灵文献、转引连错复制与图像取证；**未发表原稿严格留在本地，零外发**；
3. **逐条知情同意再共创**：仅对**已公开发表论文**的脱敏公开书目与全文定位 `E1-auto` 候选引用边，在本地确认零隐私清单并由本人明确同意后，上传至 **https://triza.cn/tic/#paper-audit** 进入 TIC 主干网待审，顺手将自己的研究脉络嵌入人类思想星河。

### 方式 2：极速 1 分钟 · 电脑 / AI Agent 自动扩图（RC2.8）
需要本机已安装 **Python 3.11+**（无需 Git、无需登录任何网站、无需提前向协调人申请代号或学科）。

1. **下载并核验解压**：下载 `TIC-Worker-RC2.8.zip` 并核对上方官方 SHA-256，解压到单独空文件夹（可选：Windows 双击 `check.bat` 或运行 `python -B run.py --check` 离线自检）。
2. **两下回车（或交给你的 AI Agent）跑 1 轮**：
   - **人工操作**：Windows 直接双击 `run.bat`（macOS/Linux 执行 `sh run.sh`），提示 `Public ID` 和 `Domain number [0]` 时**直接回车两次**即可自动生成可复用的 `v-xxxxxxxx` 公开匿名代号并按代号分散选科跑一轮；
   - **AI Agent 操作**（包内自带 `skills/tic-volunteer/SKILL.md`）：直接运行 `python -B run.py --auto`（或 `python -B run.py --worker v-yourname --domain 10`）；
   - **可选个人免费 OpenAlex Key**：可在 `https://openalex.org/settings/api` 领取，通过 `run-key.bat` / `sh run.sh --key` **仅由本人在交互终端隐藏输入**，切勿交给 AI 或写入聊天记录。
3. **在线直传TIC主干网待审收件箱（免 GitHub）**：
   - 打开 **https://triza.cn/tic/#upload**，仅上传新生成的短文件名结果包 `TIC-*.zip`，保存服务端逐字节核验后的回执（`pending` 表示待协调端审核去重，`recorded` 表示已正式记账）。无法访问网页时，再将结果 ZIP 与终端 `TIC-SUBMIT` 一行发给邀请人代转（任选一种，切勿重复提交）。
   - **切勿外传**：`~/.tic-volunteer/claims/`（本地私密认领凭证，留好用于日后署名认领）、个人 API Key 或整个解压目录。

### 方式 3：零代码 3 分钟 · 手机 / 网页人工核查与 150 题匿名双盲验证（最推荐高校课程与学者）
1. 打开 **https://triza.cn/tic/**，选择 **一题分歧或一组常规题**（直接展示题名、年份、作者与原文链接，无需下载文件，支持一键复制公开书目给 AI 辅助查原文，再由本人最终把关）；也可直接参与 **[150 题跨学科方法继承外部双盲验证](https://triza.cn/tic/cish-gold150.html)**（匿名无追踪，不填姓名邮箱）；
2. 核查方向（`source = 被引早期基石 -> target = 施引后续文献`，请在 target 的参考文献中查找 source）与实质方法继承（发现误连、方向倒置或阴性证伪请标暂缓并写明依据，同等加权记功）；
3. 填以 `v-` 开头的公开代号（**切勿填真实姓名、学号、手机号或邮箱**），逐条选择结论（支持部分提交与自动存草稿）并保存回执。

### 十大学科编号速查（默认 `0` 自动分散）

| 序号 | 学科支柱 | 序号 | 学科支柱 |
| :---: | :--- | :---: | :--- |
| **`0`** | **默认推荐（auto：按代号自动分散选科，直接回车）** | `6` | 数学与博弈（Math & GameTheory） |
| `1` | 计算与 AI（Computing & AI） | `7` | 系统与标准（Systems & Standards） |
| `2` | 网络安全（Cybersecurity） | `8` | 硬件（Hardware） |
| `3` | 世界模型（World Models） | `9` | 化学与材料（Chemistry & Materials） |
| `4` | 生物医学（Biology & Med） | `10` | 人文、教育与科技政策（Humanities, Education & Policy） |
| `5` | 物理（Physics） | | |

---

## 四、微信群 / 朋友圈即发话术卡（复制即用 · RC2.8 最新版）

### 话术 A：微信群 / 朋友圈「自查即共创 · 跨年开源共建」招募转发卡

> **【跨年开源共创 · 先离线自查自己论文排雷，再顺手点亮“人类思想谱系”！】**
>
> 过去几天，我们和首批高校志愿者跑通了永久开源的开放科学基础设施 **「倕思薪火（TIC）」**，在线全图已达 **8,633 节点 / 11,516 有向边**（含网安百年星河 718 节点、616 条跨源互证与 168 条盲审分歧卡；在线预览：`https://triza-cn.github.io/ingenuity-commons-seed/` ｜ 国内核查台：`https://triza.cn/tic/`）。发起人团队已率先拿自己 **369 篇生涯论文** 完成 100% 本地离线深度自查并开源脱敏示范报告（`https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md`：0 撤稿、0 AI 幽灵文献、定位 1,135 条公开 `E1-auto` 候选引用边）。
>
> 趁着 2026→2027 跨年第一周（至 **2027 年 1 月 6 日**），我们邀请全球学者、工程师与同学一起“自查排雷 + 开源共创”，齐心向三层目标推进：**100,000 候选谱系节点（E0）**、**10,000+ 全文方法证据边（E1-t）**、**1,000+ 双盲人工基石边（E2，阴性证伪同等加权记功）**。
>
> **免注册、0 费用、零隐私泄露，任选一种方式即可立刻参与**：
> 1. **自查即共创（推荐高校教师与课题组 · `triza-paper-audit v1.3.1`）**：
>    - 开源地址：`https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1`（Apache-2.0，100% 本地离线审计统计一致性、AI 幽灵文献、转引连错与图像取证；**未发表原稿严格零外发**）。对**已发表论文**的公开引用边，在 `https://triza.cn/tic/#paper-audit` 逐条预览并知情同意后才上传待审，顺手为自己定位人类思想星河坐标。
> 2. **零代码 3 分钟（手机 / 网页人工核查与双盲验证）**：
>    - 打开 `https://triza.cn/tic/` 认领 **一题分歧或一组常规人工复核**，或匿名参与 **150 题跨学科方法继承双盲验证**（`https://triza.cn/tic/cish-gold150.html`，不收姓名邮箱）。
> 3. **极速 1 分钟（电脑 / AI Agent 自动扩图 · RC2.8 最新版）**：
>    - 轻量包直链：`https://triza.cn/tic/TIC-Worker-RC2.8.zip`
>    - 官方整包 SHA-256：`ee6cf32254f8570a9a9788148a6f75f0cbe292013d1adfd9334e616f1cace72b`
>    - 解压后 Windows 双击 `run.bat` 按两次回车（或让 AI 助手跑 `python -B run.py --auto`）；完成后仅将生成的 `TIC-*.zip` 上传至 `https://triza.cn/tic/#upload` 拿加密回执（本机 `~/.tic-volunteer/claims/` 凭证请留好切勿外传）。
>
> 团队协作还可用 `triza-byline` 记录人机贡献，在 `https://triza.cn/tic/#ideas` 先交 SHA-256 占位、发表后再交原证据，由管理员核验标注首发、强化、相关或相反关系。欢迎直接上手并把你的**回执前 8 位**或体检体验发给我，一起点亮纯净的人类思想星河！

### 话术 B：高校研究生课程试点同学（离线自查 + 文献精读复核）

> 同学们：本次《文献精读 / 科研方法论》课程实践接入永久开源的 **「倕思薪火（TIC）」人类思想谱系计划**（在线全图：`https://triza-cn.github.io/ingenuity-commons-seed/`）。
> 1. **先做论文离线自查（`triza-paper-audit v1.3.1`）**：可用 `https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1` 在自己电脑离线核查文献的统计一致性、幽灵文献与转引错误（**未发表作业/稿件严格留在本地，切勿外传原稿**）；已发表公开论文的引用关系在 `https://triza.cn/tic/#paper-audit` 逐条预览并知情同意后才可提交。
> 2. **完成原文精读复核**：请直接打开 `https://triza.cn/tic/` 认领本学科一题分歧或一组常规复核任务（或匿名参与 `https://triza.cn/tic/cish-gold150.html` 150 题双盲验证，亦可选下载 `TIC-Worker-RC2.8.zip` 产出候选后自行原文精读），重点核查 **原文方法继承 vs 纯背景引用**（证伪与阴性结果同等加分）。
> 3. **学术规范与存证**：请使用匿名代号并私密备份本机 `~/.tic-volunteer/claims/` 凭证，切勿上传实名信息或编造 DOI；团队原创贡献可用 `triza-byline` 在 `https://triza.cn/tic/#ideas` 先交 SHA-256 占位、公开后再核验署名。

---

## 五、严格安全与学术规范边界（必读）

1. **严格区分 E0 算力贡献与 E1-t/E2 学术判断**：自动抓取仅产出 `E0` 引文候选，不直接等同于思想传承，**绝不直接折算高校课程学分**；课程学分严格限定于原文精读核验 + 隐藏金标准蜜罐 + 双盲一致性 + 课堂抽问四重门禁。
2. **方向与空 DOI 规范**：`cites_landmark` 严格定义为 `source(被引旧) -> target(施引新)`，请在 target 的参考文献中核对 source；`doi=null` 时保留 OpenAlex ID 按题名/作者/年份核查原文，无法确认则暂缓，**严禁编造 DOI**。
3. **尊重 OpenAlex 与服务端限频**：单进程串行限速、默认缓存 24 小时；每浏览器席位 24 小时最多向 `#upload` 提交 24 份；收到 `HTTP 429` 自动保存断点停机，严禁清缓存或绕限。
4. **零隐私与本地优先**：不收集实名、不绑定账号、不上传任何私有草稿；贡献归属由本机 `tic-claim-v1` 加密承诺保护。
