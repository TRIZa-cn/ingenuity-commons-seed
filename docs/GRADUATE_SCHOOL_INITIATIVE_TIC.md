# 关于在研究生课程与科研训练中引入「倕思薪火（TIC）」人类思想谱系复核任务的倡议书

> **致各高等院校研究生院、各学科院系及《文献精读》《科研方法论》《学术规范与科研诚信》课程负责人：**

---

## 一、背景与痛点：为什么今天的研究生科研训练亟需升级？

在生成式 AI 深度普及的当下，研究生传统文献阅读训练与科研考核正面临前所未有的三重挑战：
1. **“浅阅读”与“AI 代写读书报告”泛滥**：传统的“读 10 篇论文交一篇综述报告”大作业已极易被大模型几秒钟生成，导师难以判断学生是否真正读懂了论文的方法继承链、实验边界与真实创新增量；
2. **学术文献的“空心引用”迷雾**：我们的跨出版体制实证研究（涵盖 arXiv 596 篇与 PubMed Central 348 篇，共 **944 篇全文、6,781 条匹配引用边**）表明，**70.4%** 的参考文献仅出现在非方法章节；仅靠静态引用列表识别核心方法来源的准确率近乎随机（`E0` ROC-AUC `0.470`，而结合正文定位与语境特征的 `E1-t` 可升至 `0.876`，PMC 子集达 `0.934`，`P = 0.00040`）。学生若只靠被引次数挑文献，极易被“门面背景引用”误导；
3. **科研训练产出“用完即弃”**：每年数百万研究生完成的海量文献精读作业，考完即躺在硬盘里归档，既没有沉淀为人类共享的知识公共品，也没能为学生留下经得起外部核验的真实学术能力证明。

---

## 二、核心倡议：将「倕思薪火（TIC）」疑难思想谱系复核嵌入研究生培养体系

**「倕思薪火」人类思想谱系计划（TRIZᵃ Ingenuity Commons，简称 TIC，开源公共底座 `https://triza-cn.github.io/ingenuity-commons-seed/`）** 致力于在 GEO 垃圾数据泛滥的时代，依托 **AI 高效核验 + 人类严格审核**，构筑**坚守纯净人类思想谱系与科学真理的基石、圣土与宝库**，打造**后 AI 时代人机共创科学真理的实验台**，并为训练下一代基座大模型与世界模型沉淀最高纯度、可验证的理想数据源（数据永久 `CC BY-SA 4.0`，代码永久 `Apache-2.0`）。

截至 2027 年 1 月 1 日，TIC 公共全图已动态汇聚 **8,633 个节点与 11,516 条有向边**（含网络安全百年星河 718 节点、616 条跨源互证与 168 条盲审分歧卡）。在 TIC 的多引擎验证流水线中，大部分常规引用由确定性解析器与异构 AI Agent 自动定位；**最核心的高价值、跨学科或 AI 存在分歧的疑难知识边**，恰恰需要具备专业学科背景的研究生与学者进行深度精读与精准裁决。

同时，我们推出 **「自查即共创」** 的师生双赢路径：课题组与研究生可先用永久开源的本地离线审计器 **`triza-paper-audit v1.3.1`**（`https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1`）为自己及团队已发表论文或投稿前草稿做 100% 离线学术质量排雷（覆盖统计一致性、AI 幽灵文献、转引连错与图像取证；**未发表原稿零外发**），再在逐条知情同意的前提下，将**已发表论文**的公开脱敏 `E1-auto` 方法引用边一键共创至 TIC 主干网（参见发起人率先公开的 [369 篇生涯论文 0 隐私自查示范报告](https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md)：0 撤稿、0 幽灵文献、定位 1,135 条公开 `E1-auto` 候选边）。

为此，我们郑重向全国及全球各高校研究生院倡议，探索将 **TIC 本学科疑难思想谱系边复核与 E1-t 溯源审计** 正式纳入研究生培养环节：

### 1. 灵活嵌入三大教学场景
- **场景 A｜课程设计大作业**：纳入《文献精读》《专业前沿研讨》《科研方法论》《科技写作与学术规范》等必修/选修课，要求学生围绕自身研究方向完成指定数量（如 30–50 条）的 TIC 双盲疑难边精读复核，并提交最小原文证据锚点（`E1-t` 支持句段、公式编号或实验表号）；
- **场景 B｜课程考核 / 机试替代**：用可机审、不可代刷的 **TIC 盲测复核实战** 替代传统开卷综述作业，直接考察学生识别“纯背景引用 vs 核心方法依赖 vs 隐蔽实验边界”的真本事；
- **场景 C｜高分免修与学分置换（推荐试点）**：研究生在入学后若在 TIC 平台累计达成约定门槛的高质量复核贡献分且抽检准确率达标，可凭官方加密验真电子证书申请折算对应课程平时/期末成绩，或按校院规定**直接置换《文献精读/学术规范》选修学分乃至申请免修**。

---

## 三、如何彻底防止“速刷、瞎猜与 AI 代写”？（内置科研级质控保障）

针对高校最关心的作业作弊与主观评卷难题，TIC 复核工作台借鉴 *Science* 2008 年 **reCAPTCHA** 双任务机制，原生内置四道防作弊质控闸门，**零人工改卷负担，且比传统论文作业更难作弊**：
1. **随机隐藏金标准蜜罐**：每 5–10 条任务中随机混入 1 条已封存的学科专家双盲金标准题（学生无法分辨哪题是考题），胡乱速刷或敷衍调用廉价 AI 立刻触发蜜罐扣分；
2. **强制原文最小证据锚点（`E1-t`）**：禁止只选“是/否”，必须精确绑定原文出处句段、公式/定理编号或方法章节锚点；
3. **跨学生/跨校双盲独立共识**：同一条疑难边由 2–7 名互不可见的同领域复核者独立完成，系统自动计算一致性（Cohen's $\kappa$ / Gwet's AC1），杜绝“抄袭同学作业”；
4. **双向平等计分**：证实原结论、合理标注证据不足（`AMBIGUOUS`）与发现真实错误同等给分，培养学生严谨克制的科学怀疑精神，而非恶意挑刺。

---

## 四、高校、导师与研究生的三赢收益

| 参与方 | 立刻获得的实质收益 |
| :--- | :--- |
| **研究生本人** | ① 实战练就精准穿透论文方法骨架与防造假核查的真本领；<br>② 获得**电子版《TIC 学术贡献与复核质量证明书》**（附不可篡改 `SHA-256` 验真码与 Byline 公开账本链接），可用于课程计分/免修学分、奖学金评定；<br>③ 每一条高质量复核永久沉淀进个人 **Byline + ORCID 不可篡改学术信用履历**，在读博申请、教职求职与高科技研发招聘中成为极具含金量的第三方硬核能力背书；<br>④ 累计积分还可免费兑换 TIC 平台的高价值专项数据集与论文发表前预审体检额度。 |
| **高校与导师** | ① **零边际经费成本**引入一套防 AI 代写、全自动量化评分的文献精读考核系统；<br>② 避免学生作业“用完即弃”，本院系师生的教学投入直接转化为本学科的公共思想谱系资产并永久署名；<br>③ 为研究生院打造具有国际引领性的“AI 时代科研诚信与创新素养教育”示范样板。 |
| **人类科学共同体** | 汇聚全球最具活力的专业研究生生力军，低成本、高质量攻克 AI 尚无法独立决断的 5%–10% 疑难知识谱系节点，加速构建开放共享的人类思想全图。 |

---

## 五、电子版《TIC 学术贡献与复核质量证明书》标准字段规范（供高校教务对接）

每份电子证书（PDF + 可机验 JSON 签章）均包含：
- **持证人信息**：姓名、学号/机构（可选脱敏）、ORCID；
- **核验周期与学科域**：如 `2026 秋季学期 · 生物医学工程 / 网络空间安全`；
- **量化实绩指标**：独立完成有效复核边数、原文证据锚点完整率、隐藏金标准蜜罐准确率（如 `≥ 85%`）、跨复核者盲标一致性 $\kappa$、Byline 净贡献积分 $S$；
- **防伪与教务核验**：`SHA-256` 证书指纹 + 公开只增不改账本验真 URI（教务处/任课教师扫码或命令行 1 秒验真，杜绝伪造）。

---

## 六、试点对接方式

欢迎首批有合作意向的高校研究生院、教务处与任课教师免费接入试点（我们免费提供开箱即用的离线/在线双盲标注工作台、按课程定制的本学科题包及自动评分报表）：
- **项目开源主页与交互全图**：`https://triza-cn.github.io/ingenuity-commons-seed/`
- **协议承诺**：公共思想谱系数据永久 `CC BY-SA 4.0` 开源，核心工具永久 `Apache-2.0` 开源，绝不向高校教学试点收取软件授权费。
- **发起联络**：倕思薪火（TRIZᵃ Ingenuity Commons）开放科学联合推进组（`liuwy@zgclab.edu.cn`）

---

### Executive Summary (English — For International Graduate Schools)

**Call to Graduate Schools: Embedding Verified Lineage Auditing (`TRIZᵃ Ingenuity Commons`) into Graduate Research Training**

Generative AI has rendered traditional literature-summary term papers trivial to automate while leaving graduate students struggling to separate rhetorical citations from genuine methodological dependencies. We invite graduate schools and course directors in *Research Methodology*, *Literature Seminar*, and *Scientific Integrity* to integrate **TRIZᵃ Ingenuity Commons (TIC)** blind lineage-verification tasks (30–50 AI-uncertain citations per student within their own discipline) into course assignments, exams, or optional credit-bearing/waiver tracks. Built on reCAPTCHA-style hidden gold-standard honeypots, mandatory textual witness anchors (`E1-t`), and independent multi-rater consensus, TIC prevents automated gaming while turning student reading labor into permanent, open (`CC BY-SA 4.0`) scientific infrastructure. Every qualifying student receives a cryptographically verifiable **Electronic TIC Contribution & Quality Certificate** (anchored to their permanent Byline + ORCID scholarly credit ledger) usable for course grading, credit exemption, doctoral applications, and research recruiting.

### 志愿者、教师和学生如何参与

选装 [TIC-Worker-RC2.8.zip](https://triza.cn/tic/TIC-Worker-RC2.8.zip)，SHA-256：`ee6cf32254f8570a9a9788148a6f75f0cbe292013d1adfd9334e616f1cace72b`

- **志愿者**可直接打开[论文核查台](https://triza.cn/tic/#review)，选择「复核分歧」。游客可以补证，独立盲核请先登录。没有足够依据可选「证据不足」，说明查过的位置。参与过该条原始判断，请释放任务。
- **教师**可安排不同同学独立查阅原文，先各自提交，再讨论分歧。不要共享账号或在提交前公布参考答案。
- **学生**请写明页码、章节或参考文献序号，保留提交回执。至少两位独立核查人提交后，管理员 核对原文，逐份确认贡献。复现、纠错和新增分别记录，同一人重复提交不重复计功。
- **Byline 1.0.2 选装**，网页核查与补图无需安装。已有仓库权限请用 [GitHub 下载 ZIP](https://github.com/TRIZa-cn/triza-byline/releases/download/v1.0.2/triza-byline-1.0.2.zip)；普通参与者请在[官网下载中心](https://triza.cn/app/#downloads)登录后选择 TRIZa Byline，无需 GitHub 账号。校验值为 `af4bb0ffe1c83d606f548e3099fa7de7c3517bd95956982dedf7bd724b701a3c`。

### 论文自查即共创，记下谁贡献了什么

- **论文离线自查 + 顺手共创（`triza-paper-audit v1.3.1`）**　用开源的 [TRIZa Paper Audit（GitHub）](https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.3.1)（或 [官网下载中心](https://triza.cn/app/#downloads)）在**本机 100% 离线**审计已发表论文或投稿前草稿（含统计一致性、AI 幽灵文献与转引连错核查）。未发表稿件严守零外发、勿交原稿；已发表论文的公开 `E1-auto` 候选引用关系可在 [TIC 交件页](https://triza.cn/tic/#paper-audit) 逐条核对清单并知情同意后上传待审（示范案例：[369 篇生涯论文 0 隐私公开自查报告](https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md)）。
- **外部独立双盲验证**　教师与研究生可直接打开 [150 题跨学科方法继承匿名盲标工作台](https://triza.cn/tic/cish-gold150.html)（零隐私匿名提交，不记 IP）参与公开基准建设。
- **团队贡献与先存证后公开（`triza-byline v1.0.2`）**　用 TRIZa Byline 记录成员和 Agent 如何提出、扩展、验证、质疑或证伪想法。可在[贡献存证页](https://triza.cn/tic/#ideas)先交 SHA-256 占位并保留本地原件与回执，成果公开并获授权后再交同一份脱敏证据，经管理员核实先后后标注首发、强化、相关或相反关系。辅助构思的 `triza-ideation` 和分析问题与矛盾的 `triza-problem-analysis` 计划后续开源。
