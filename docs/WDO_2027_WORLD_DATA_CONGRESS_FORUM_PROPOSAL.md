# 2027 世界数据大会（北京）专题分论坛议题建议书

> **报送对象**：世界数据组织（World Data Organization, WDO）秘书处及 2027 世界数据大会筹委会（`cooperation@thewdo.org`）  
> **征集截止日期**：**`2027 年 1 月 6 日`**  
> **官方邮件主题格式**：`2027世界数据大会分论坛议题建议＋刘文印/北京邮电大学·中关村实验室`  
> **建议发起单位**：北京邮电大学、中关村实验室、国家重点研发计划（项目号：`2026YFE0234700`）联合攻关团队、「倕思薪火（TRIZᵃ Ingenuity Commons, TIC）」开放科学联合推进组  
> **拟定联系人**：刘文印 教授（`liuwy@zgclab.edu.cn`）  
> **拟对接专委会**：WDO 数据开源专委会、数据与人工智能协同创新方向、医疗健康数据专委会  
> **更新日期**：2027 年 1 月 1 日

---

## 一、拟定分论坛名称（中英文）

- **中文名称**：**面向 AI 科学发现的机器优先高质量知识谱系与开源数据安全流通**  
  *（副标题：从静态引文到可验证过程溯源——「倕思薪火（TIC）」国际开源基础设施与可信算子联邦实践）*
- **English Title**: **Machine-First High-Quality Scientific Lineage and Trusted Open Data Circulation for AI-Driven Discovery**  
  *(Subtitle: From Static Citations to Witnessed Process Provenance — TRIZᵃ Ingenuity Commons (TIC) and Federated Verification Operators)*

---

## 二、议题背景与紧迫性（精准切中 WDO 四大核心议题）

随着“AI for Science（AI 科学家）”与大模型自动科研加速演进，互联网上的 **GEO（生成式引擎优化）垃圾文本与 AI 互喂合成噪声**正以前所未有的速度污染公共知识体系、诱发大模型“模型坍塌（Model Collapse）”。在此背景下，经确定性核验与人类专家把关的科学文献、软件代码与技术标准谱系，正成为抵御数据污染、支撑科研评价与训练下一代基座/世界模型最稀缺的高质量数据要素。我们近期跨两大全球开放科学档案（arXiv 预印本与 PubMed Central 生物医学期刊，`944` 篇全文、`6,781` 条匹配引用边及跨学科双盲样本检验）、十年 CRAN 软件包、`9,886` 份清晰版 IETF RFC 标准、`380` 篇临床综述/指南、`1,000` 条 2026 GitHub 安全通告与 `1,815` 条 CISA KEV 漏洞目录的系统实证，揭示了四个全球性痛点：

1. **高质量数据痛点**：现行静态引文与软件依赖记录会系统性**遮蔽（obscure）**真实技术继承。`70.4%` 的文献引用从未进入方法或实验章节；元数据打分（`E0`）与全文规则打分（`E1-t`）仅在 `21.1%` 的文章中选出同一首要参考文献；在 150 题双盲抽检（90 条共识边）上，`E0` 区分核心方法使用与背景提及仅等同随机（`ROC-AUC = 0.470`），而 `E1-t` 达 `0.876`（生物医学 `0.934`，配对差 `+0.406`，`P = 0.00040`；且 3–5 位独立非作者学者盲标正在线开展）。在软件与安全领域，CRAN 13 个上游全失活存活包中有 4 个静默拷贝源码、3 个发生行为/API 变更（其中 1 个两者兼具）而注册表完全不可见；`1,000` 条 2026 GitHub 安全通告中 **`0/1,000`** 填写结构化函数级字段，`1,815` 条 CISA KEV 目录有 **`80.00%`（1,452/1,815）** 勒索关联标为未知；`70.7%`（41/58）已核实撤稿健康科学论文在撤稿后仍被临床综述或指南引用，且 `94.0%`（142/151）定位段落未给任何撤稿警示。
2. **数据与人工智能协同创新痛点**：沿用自 1665 年的纸质/PDF 散文体例（IMRaD）专为人类阅读设计，既不便于 AI 高效吞吐与精准溯源，也导致人类专家面对海量语境歧义。科学数据亟需从“静态文档”跃迁为**“机器优先存储（Apache Parquet / Iceberg / CSR 压缩图）+ 人类按需渲染”**的可验证基础设施。
3. **数据开源与国际治理需求**：科学知识谱系属于全人类公共品，不能被任何单一商业巨头垄断。需借鉴人类基因组计划（HGP）的开源共创精神与互联网 DNS 分域分级防篡改治理机制，建立中立、开放、可多方复核的国际公共底座。
4. **数据安全流通与个人自查落地难题**：高校、医院与科研机构在核查未发表稿件、临床方法与核心研发谱系时，普遍担忧未公开成果与个人隐私泄露。亟需以**“100% 本地离线体检 + 数据不动程序动（算子到本地执行、仅在明示同意后回传纯公开增量与加密承诺）”**的新范式，打通隐私保护、科研诚信自律与全球开放共享之间的死结。

本分论坛高度契合世界数据组织“**弥合数据鸿沟、释放数据价值、繁荣数字经济**”的宗旨，全面覆盖 2027 世界数据大会征集的 **高质量数据、数据与人工智能协同创新、数据开源、数据安全流通** 四大重点方向。

---

## 三、分论坛核心研讨议题（4 大板块）

1. **板块一｜AI 时代科研高质量数据的去噪与过程溯源标准（`E0` → `E1-t` → `E2`）**
   - 跨出版体制静态引文遮蔽、临床撤稿级联与软件供应链函数级断层的实证警示；
   - 四级证据梯度（`E0` 静态引用、`E1-p` 自述日志、`E1-t` 独立见证、`E2` 双盲人工裁决）与校准弃权（`R1`）标准；
   - **谱系原生出版过渡标准（`IMRaD+L`）**：分型依赖清单、结构化增量卡、可验证证据锚点与只增不改活体修订流。
2. **板块二｜机器优先（Machine-First）全球知识谱系底座与学科第一性原理**
   - 底层列式湖仓（Apache Parquet + Apache Iceberg + CSR 压缩图）与人类按需渲染解耦架构（全图 11×–54× 压缩、2-hop 毫秒级检索）；
   - 10 大领域第一性原理锚定与「碰撞转强化」共识机制（多源一致升级强证、分歧自动生成盲审卡片）；
   - 借鉴互联网 DNS 的**分域分级防篡改安全架构（Lineage-DNS）**与 12 位防输错多学术源身份体系。
3. **板块三｜数据安全流通、离线科研诚信自查与“数据不动程序动”可信验证生态**
   - **“先护自己、再惠同行”的 100% 离线自查范式**：本地核查统计自洽、AI 幻觉文献、连错复制转引与上游撤稿穿透，严守未发表稿与个人隐私绝不出本地；仅在按《个人信息保护法》逐条明示确认后导出纯公开 `E1` 谱系；
   - **“数据不动程序动”联邦验证与无外网盲测沙箱（No-Egress Sandbox）**：联合国家重点研发计划可信数据流通平台与 `triza-byline` 联邦归因协议（摘要上交、源码与原始对话留本地），打通隐私保护与开源协作。
4. **板块四｜全球开放科学数据治理：独立非营利架构、制度防火墙与高校研究生培养转型**
   - 资金与学术严格分权的开放治理模式（永久 `CC BY-SA 4.0` 数据 + `Apache-2.0` 代码 + 全球零排斥），防范商业闭源、单队孤证、不透明自评与 GEO 数据污染；
   - 确立 **「阴性结果与有效挑错/证伪边（`1.0×–1.5×`）加权记功」** 与 **「每题双盲独立交叉验证」** 规则；
   - 面向国内外高校研究生院推广“用真实文献证据核验替代开卷综述”的可验证科研训练课程倡议，并筹备《TIC 年度跨学科 100 大科学猜想榜》。

---

## 四、拟定议程设计（半日专题分论坛，约 3.5 小时）

| 时段 | 环节 | 拟定内容与亮点 |
| :--- | :--- | :--- |
| `09:00–09:15` | **开幕致辞** | WDO 领导 / 相关主管部门代表 / 主办高校与实验室领导致辞 |
| `09:15–10:05` | **主旨报告（2 场）** | ① 国际视角：面向 AI 科学发现的开放高质量科学数据治理与安全流通；<br>② 实证与架构：打破静态引文遮蔽——从 `E1-t` 过程溯源到机器优先全球思想谱系（TIC） |
| `10:05–10:35` | **重磅发布与倡议启动** | ① 开源发布 **TIC 跨学科机器优先基准包（Parquet/CSR）** 与网络空间安全/AI/科学史演进星河；<br>② 发布 **`IMRaD+L` 试点规范（v1.0）**、离线论文体检工具链及 **高校研究生可验证科研训练联合倡议** |
| `10:35–10:50` | **茶歇与现场实机演示** | 现场实机演示：100% 离线论文诚信自查（`triza-paper-audit`）+ 联邦归因（`triza-byline`）+ 一屏一题 `E2M` 双盲核查与 WebR 行为复算 |
| `10:50–11:50` | **高端国际圆桌对话** | **主题**：*AI 时代，谁来定义并守护人类科学知识的“可信底座”？*<br>**拟邀嘉宾**：国际科学出版商/预印本平台代表、WDO 数据开源与医疗专委会专家、国内外高校研究生院与科研诚信领军学者、隐私计算与数据安全专家 |
| `11:50–12:20` | **开放征集与合作签约** | 宣布 WDO 2027 开源验证算子与双盲基准共建计划、首批高校课程试点与学科子区合作意向签署 |

---

## 五、我们的筹备基础与可交付公共成果（截至 2027 年 1 月 1 日，全部已有开源运行原型）

发起团队已完成全部先导实证、开源图谱与双工具链落地（公开托管于 `https://github.com/TRIZa-cn/ingenuity-commons-seed` 与 `https://github.com/TRIZa-cn/triza-paper-audit`，配套架构图见 `docs/fig_wdo2027_tic_architecture.png`）：

- **硬核跨生态实证闭环与姊妹预印本定稿**：完成 arXiv（596 篇）与 PubMed Central（348 篇）共 `944` 篇全文（`6,781` 条引用边）审计、150 题双盲样本分析（`E0` `ROC-AUC = 0.470` vs `E1-t` `0.876` / 生物医学 `0.934`，配对差 `+0.406`，`P = 0.00040`）、十年引文暴涨预测（含 **302 篇严格论文不相交未见集** `ROC-AUC 0.761 → 0.905`，`P ≤ 0.0001`）、十年 CRAN 可执行 WebR 验证、清晰版 **`9,886` 份 IETF RFC** 审计、380 篇临床撤稿级联及 1,000 条 GHSA / 1,815 条 CISA KEV 供应链审计；两篇姊妹预印本（TIC v2.2 与 TRIZaNet v1.9.10）已完成 arXiv V1 终版定稿，**150 边外部“知人不知卷”匿名盲标工作台（`https://triza.cn/tic/cish-gold150.html`）**与全套复现脚本（`commit 70e2684`）已公开上线。
- **「倕思薪火（TIC）」公开主干图谱与共识平台**：公开主干图谱已实入库 **`8,633` 个节点 / `11,516` 条有向边**（`commit ab6cf90`，覆盖 10 大领域，其中 **网络空间安全百年星河达 `718` 节点**；Parquet/CSR 压缩 `11×–54×`、2-hop 检索 `23–38 ms`）；上线三套交互星河、一屏一题在线盲审核查台（`https://triza.cn/tic/#review`）、防撞志愿包 `RC2.8` 及「碰撞转强化」引擎（累计 **`616` 条跨源互证与 `168` 条盲审分歧卡**）。
- **双开源插件与负责人 369 篇历史论文 0 隐私自查公开示范**：已正式发布 **`triza-byline v1.0.2`**（本地哈希链人机过程溯源）与 **`triza-paper-audit v1.3.0`**（100% 本地离线论文诚信体检，覆盖统计自洽、图像取证、AI 幻觉假文献、连错复制转引与上游撤稿穿透）。项目负责人刘文印教授于 2027 年元旦率先用 `triza-paper-audit v1.3.0` 对本人近三十年 **`369` 篇**历史论文（73 篇全文 PDF + 296 篇公开元数据）完成全量离线自查并公开 0 隐私示范报告（`https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md`，`commit f9af888`）：实测 **`0` 篇本人撤稿、`0` 处上游撤稿穿透（覆盖 `3,843` 篇已解析引文）、`0` 处 AI 幻觉假文献、`0` 处统计结论硬矛盾**，并离线抽取出 **`1,135` 条带原文段落的 `E1-auto` 引文证据候选边**（173 条核心方法候选 + 962 条背景候选，打包为 42 个零隐私公开导出包），同时在人工复核中坦诚披露并剔除了外部数据库 OCR 噪声，为高校师生与期刊同行提供了可直接复用的开放自律样本。
- **国家项目与多校联合保障**：依托国家重点研发计划（`2026YFE0234700`）、北京邮电大学、中关村实验室及正在推进的十余所高校课程试点联盟，具备承接分论坛学术策划、国际嘉宾联络、现场离线与沙箱演示及开源规范起草的完整执行力。

---

## 六、可直接发送至 `cooperation@thewdo.org` 的正式投稿邮件模板（中英双语）

**收件人**：`cooperation@thewdo.org`  
**主题**：`2027世界数据大会分论坛议题建议＋刘文印/北京邮电大学·中关村实验室`

> 尊敬的世界数据组织（WDO）秘书处、2027 世界数据大会筹委会各位领导与专家：
>
> 您好！欣闻世界数据组织（WDO）将于 2027 年 7 月在北京隆重举办世界数据大会，并面向全球征集分论坛议题建议。
>
> 依托国家重点研发计划（项目号：`2026YFE0234700`）、北京邮电大学与中关村实验室联合研究团队，我们围绕大会重点关注的 **“高质量数据、数据与人工智能协同创新、数据开源、数据安全流通”** 四大核心议题，正式提交专题分论坛建议——**《面向 AI 科学发现的机器优先高质量知识谱系与开源数据安全流通》**（详情见附件建议书）。
>
> 本议题立足我们跨出版体制、软件生态、技术标准与临床安全链的最新实证研究（涵盖 arXiv/PMC 944 篇全文、十年 CRAN WebR、9,886 份 IETF RFC 与 1,000 条安全通告），以及已开源落地的 **「倕思薪火（TIC）」** 开放知识谱系主干（实入库 8,633 节点 / 11,516 边，含 718 节点网安百年星河）与 **100% 离线科研诚信自查及过程溯源双插件（`triza-paper-audit v1.3.0` / `triza-byline v1.0.2`）**——项目负责人已率先完成本人 369 篇历史论文的全量离线自查并开源 0 隐私示范报告，验证了“数据留本地、证据可核验、隐私零泄露”的可行路径。拟在大会期间系统研讨高质量科学数据去噪标准（`IMRaD+L`）、机器优先湖仓与防篡改治理（Lineage-DNS）、以及无外网沙箱“数据不动程序动”可信验证生态。
>
> 诚盼能与贵组织数据开源专委会、人工智能与医疗健康相关专委会深入对接，并愿全力承担该分论坛的学术策划、国际嘉宾联络、技术演示与会务协同工作。期待您的宝贵指导与回复！
>
> 此致  
> 敬礼！
>
> **刘文印** 教授  
> 北京邮电大学 / 中关村实验室 / 国家重点研发计划（`2026YFE0234700`）项目负责人  
> 邮箱：`liuwy@zgclab.edu.cn`  
> 开源项目主页：`https://triza-cn.github.io/ingenuity-commons-seed/`  
> 369 篇公开自查样本：`https://github.com/TRIZa-cn/triza-paper-audit/blob/main/examples/LiuWY_Paper_Quality_Deep_Audit_Public.md`
>
> ---
>
> **English Summary (For International Committee Review)**  
> Dear World Data Organization (WDO) Secretariat and 2027 World Data Congress Organizing Committee,  
> We respectfully submit a thematic sub-forum proposal titled **"Machine-First High-Quality Scientific Lineage and Trusted Open Data Circulation for AI-Driven Discovery"** aligned with the Congress pillars of *High-Quality Data*, *Data–AI Co-Innovation*, *Open-Source Data*, and *Trusted Data Circulation*. Backed by National Key R&D Program of China Grant `2026YFE0234700`, cross-ecosystem empirical audits (944 full-text arXiv/PMC papers, 6,781 links, 10-year CRAN WebR, 9,886 IETF RFCs, 302 strictly unseen citation-breakout hold-out papers, 380 clinical syntheses, and 1,000 GitHub security advisories), the live **TRIZᵃ Ingenuity Commons (TIC)** open seed atlas (8,633 nodes / 11,516 directed edges including a 718-node century cybersecurity timeline; `CC BY-SA 4.0` / `Apache-2.0`), and our 100%-offline integrity and provenance tools (`triza-paper-audit v1.3.0`, demonstrated in a zero-PII public self-audit of 369 career papers extracting 1,135 full-text `E1-auto` candidate edges, alongside `triza-byline v1.0.2`), our team (Beijing University of Posts and Telecommunications & Zhongguancun Laboratory) is ready to co-organize this international forum, live local-first verification demo, and open data standards discussion in Beijing in July 2027.  
> Contact: Prof. Wenyin Liu (`liuwy@zgclab.edu.cn`).
