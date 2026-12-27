# 2027 世界数据大会（北京）专题分论坛议题建议书

> **报送对象**：世界数据组织（World Data Organization, WDO）秘书处及 2027 世界数据大会筹委会（`cooperation@thewdo.org`）  
> **征集截止日期**：**`2027 年 1 月 6 日`**（请务必于截止日前发邮件提交！）  
> **官方邮件主题格式**：`2027世界数据大会分论坛议题建议＋刘文印/北京邮电大学·中关村实验室`  
> **建议发起单位**：北京邮电大学、中关村实验室、国家重点研发计划（项目号：`2026YFE0234700`）联合攻关团队、「倕思薪火（TRIZᵃ Ingenuity Commons, TIC）」开放科学联合推进组  
> **拟定联系人**：刘文印 教授（`liuwy@zgclab.edu.cn`）  
> **拟对接专委会**：WDO 数据开源专委会、数据与人工智能协同创新方向、医疗健康数据专委会  
> **日期**：2026 年 12 月 26 日

---

## 一、拟定分论坛名称（中英文）

- **中文名称**：**面向 AI 科学发现的机器优先高质量知识谱系与开源数据安全流通**  
  *（副标题：从静态引文到可验证过程溯源——「倕思薪火（TIC）」国际开源基础设施与可信算子联邦实践）*
- **English Title**: **Machine-First High-Quality Scientific Lineage and Trusted Open Data Circulation for AI-Driven Discovery**  
  *(Subtitle: From Static Citations to Witnessed Process Provenance — TRIZᵃ Ingenuity Commons (TIC) and Federated Verification Operators)*

---

## 二、议题背景与紧迫性（精准切中 WDO 四大核心议题）

随着“AI for Science（AI 科学家）”与大模型自动科研加速演进，互联网上的 **GEO（生成式引擎优化）垃圾文本与 AI 互喂合成噪声**正以前所未有的速度污染人类公共知识体系、诱发大模型“模型坍塌（Model Collapse）”。在此背景下，经确定性核验与人类专家严格把关的科学文献、软件代码与技术标准谱系，正成为抵御数据污染、训练下一代基座大模型与世界模型最稀缺的高质量数据要素。然而，我们近期跨两大全球开放科学档案（arXiv 预印本与经严格同行评审的 PubMed Central 生物医学期刊，`944` 篇全文、`6,781` 条正文引用边及跨学科双盲人工金标准检验）与十年软件依赖（CRAN / IETF）的系统实证揭示了一个全球性盲区：

1. **高质量数据痛点**：现行静态引文图与软件包依赖清单中，近 **70%** 的文献引用仅出现在非方法章节；跨学科双盲人工共识实测证明，仅凭外部被引元数据（`E0`）**完全无法区分“门面背景引用”与“核心方法依赖”**，且同行评审未能修正这一结构性偏差；软件目录存活掩盖静默源码拷贝，而生物医学领域极具代表性的 **MC38 肿瘤细胞系谱系漂移案**（Schrörs et al., *Frontiers in Immunology*, 2023）更表明，仅凭静态细胞系名称掩盖了不同来源株仅共享 `35.3%` 非同义突变与 `5.4%` 融合基因的深层断裂。若直接用未经去噪的静态数据喂养 AI，将导致 AI 科研在源头系统性误判技术传承链。
2. **数据与人工智能协同创新痛点**：沿用自 1665 年的纸质/PDF 散文体例（IMRaD）专为人类眼睛设计，既不便于 AI 机器高效吞吐与结构化涌现，也令人类专家面对大量语境歧义。科学数据亟需从“面向人类的死文件”跃迁为**“机器优先存储（Parquet / Apache Iceberg / CSR 压缩图）+ 人类按需个性化渲染”**的活体基础设施。
3. **数据开源与国际治理需求**：科学知识谱系属于全人类公共品，不能被任何单一商业巨头垄断。需要借鉴人类基因组计划（HGP）的开源共创精神与互联网 DNS 分域分级防篡改治理机制，建立中立、开放、可多方核验的国际公共底座。
4. **数据安全流通难题**：高校、医院与科研机构在贡献未发表研究、临床方法与核心研发谱系时，普遍担忧未公开成果与敏感数据泄露。亟需以**“数据不动程序动（算子到本地执行、仅回传脱敏增量与加密承诺）”**的新范式，打通数据隐私保护与全球开放共享之间的死结。

本分论坛高度契合世界数据组织“**弥合数据鸿沟、释放数据价值、繁荣数字经济**”的宗旨，全面覆盖 2027 世界数据大会征集的 **高质量数据、数据与人工智能协同创新、数据开源、数据安全流通** 四大重点方向。

---

## 三、分论坛核心研讨议题（4 大板块）

1. **板块一｜AI 时代科研高质量数据的去噪与过程溯源标准（`E0` → `E1-t`）**
   - 跨出版体制“空心引用”与软件依赖静默失效的实证警示；
   - 从静态元数据迈向可验证过程溯源（`E1-t`）与跨学科双盲金标准评测方法；
   - **机器原生科学出版过渡标准（`IMRaD+L`）**：分型依赖与增量卡、可验证证据锚点、只增不改活体修订流，以及面向未来的“节点即发表（Node-as-Publication）”演进路径。
2. **板块二｜机器优先（Machine-First）全球知识谱系底座与学科第一性原理**
   - 底层列式湖仓（Apache Parquet + Apache Iceberg ACID 时间旅行 + CSR 压缩图）与人类按需个性化渲染的解耦架构（实现 50× 压缩与毫秒级全图检索）；
   - 各学科“第一性原理（LOD-00 公理层）”锚定与 AI 自主推理、跨学科思想涌现；
   - 借鉴互联网 DNS 的**分域分级防篡改安全架构（Lineage-DNS）**：单根多签（STSC 独立学术多数票）+ 透明度日志见证。
3. **板块三｜数据安全流通与“数据不动程序动”开放 AI 验证生态（`TIC × MartXData`）**
   - 隐私零泄露联邦众包：`Commit-Now, Reveal-Later`（先加密承诺占位、公开后再按时限展开补齐）保护未公开科研的首发时间戳与隐私边界；
   - 联合国家重点研发计划数据要素平台（`martxdata.com`），建设**无外网盲测沙箱（No-Egress Sandbox）开放 AI 复核算子评测榜**，用开源竞争替代封闭对抗，实现精准计费与 Byline 贡献分账。
4. **板块四｜全球开放科学数据治理：独立非营利架构、四大陷阱防火墙与高校青年生力军**
   - 资金与学术严格分权的开放科学治理模式（永久 `CC BY-SA 4.0` 数据 + `Apache-2.0` 代码 + **全球零地缘政治排斥**），直面并破解 AI 科研时代**四大结构性陷阱**（商业闭源与地缘排斥、单队孤证与“只报喜不报忧”发表偏倚、不透明自评自封泡沫、以及 GEO 静态数据污染）；
   - 确立 **「阴性结果与证伪边（`falsification / negative_result`）与正面验证同权甚至加权（`1.0×–1.5×`）」** 的 Byline 计量规则、**「每题双盲两队独立交叉验证」** 机制，以及仿照 **TRIZ 发明等级 × 朗道天才尺（Landau Genius Scale L1–L5）** 的务实问题/贡献/人才分级刻度；
   - 面向全球高校研究生院发起“把可验证知识谱系审计嵌入研究生科研训练课程”的国际教学倡议，并筹备定期公开发布 **《TIC 年度跨学科 100 大科学猜想与博士开题悬赏榜》**。

---

## 四、拟定议程设计（半日专题分论坛，约 3.5 小时）

| 时段 | 环节 | 拟定内容与亮点 |
| :--- | :--- | :--- |
| `09:00–09:15` | **开幕致辞** | WDO 领导 / 国家数据局相关司局代表 / 主办高校实验室领导致辞 |
| `09:15–10:05` | **主旨报告（2 场）** | ① 国际视角：面向 AI 科学家的开放高质量科学数据治理与可信流通；<br>② 实证与架构：打破静态引文错觉——从 `E1-t` 过程溯源到机器优先全球思想谱系（TIC） |
| `10:05–10:35` | **重磅发布与倡议启动** | ① 开源发布 **TIC v2.0 跨学科机器优先基准包（Parquet/Iceberg）** 与全学科第一性原理图谱；<br>② 发布 **`IMRaD+L` 国际试点规范（v1.0）**、**《TIC 年度跨学科 100 大科学猜想与博士开题悬赏榜（首期筹备机制）》**及 **全球高校研究生院科研训练联合倡议** |
| `10:35–10:50` | **茶歇与现场互动演示** | 现场实机演示：`martxdata.com` 无外网盲测 AI 复核算子打榜平台 + WebR 开源软件行为可复算审计 |
| `10:50–11:50` | **高端国际圆桌对话** | **主题**：*AI 时代，谁来定义并守护人类科学知识的“可信底座”？*<br>**拟邀嘉宾**：国际主流科学出版商/预印本平台代表、WDO 医疗与开源专委会专家、国内外顶尖高校科研诚信与 AI 领军学者、大模型与隐私计算产业代表 |
| `11:50–12:20` | **开放征集与合作签约** | 宣布 WDO 2027 开源验证算子挑战赛启动、首批学科权威子区与高校试点合作备忘录签署 |

---

## 五、我们的筹备基础与可交付公共成果（非空谈，全部已有运行原型）

截至 2026 年 12 月，发起团队已完成全部先导实证与开源原型沉淀（均已公开托管于 `https://github.com/TRIZa-cn/ingenuity-commons-seed` 与 `https://triza-cn.github.io/ingenuity-commons-seed/`，配套架构图见 `docs/fig_wdo2027_tic_architecture.png`）：
- **硬核实证基础**：跨 arXiv 与 PubMed Central `944` 篇全文（`6,781` 条边）审计数据集、**完整 `150` 题跨学科双盲人工金标准**（证明静态 `E0` `ROC-AUC = 0.470` 如同随机猜测，全文 `E1-t` 达 `0.876` / 生物医学 `0.934`，配对 $\Delta\text{AUC} = +0.406$，$P = 0.00040$）、十年 CRAN 可执行 WebR 验证与 IETF 协议审计（配套论文与全量数据脚本全部开源可复算）；
- **开源工程原型**：**近两千个核心里程碑节点、逾两千五百条有向边**（持续动态扩展中，覆盖理工、生物医学与人文教育科技政策共 **10 大领域**）开放交互谱系全图、10 大领域第一性原理公理注册表、实测压缩率逾 `50×`（2-hop 遍历 `~20 ms`）的机器优先 Parquet/CSR 湖仓导出原型，以及离线科研诚信与过程溯源工具（`triza-byline v1.0.2`、`triza-paper-audit v1.0.1`）；
- **国家科研与平台依托**：依托国家重点研发计划（`2026YFE0234700`）及 `martxdata.com` 数据要素流通平台，具备承接国际分论坛组织、技术演示、开源标准起草与跨国协作落地的完整团队保障。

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
> 本议题立足我们最新的跨出版体制实证研究（涵盖 arXiv、PubMed Central、CRAN 软件生态与 IETF 国际标准）及已开源落地的 **「倕思薪火（TRIZᵃ Ingenuity Commons, TIC）」** 机器优先知识谱系基础设施原型（`https://triza-cn.github.io/ingenuity-commons-seed/`），并深度结合 **`martxdata.com`**“数据不动程序动”可信流通平台，拟在大会期间系统研讨 AI 科学高质量数据集去噪标准（`IMRaD+L`）、列式湖仓与分布式防篡改治理（Lineage-DNS）、以及无外网沙箱开放 AI 验证算子生态，并面向全球高校与科研机构发布开源基准包与联合倡议。
>
> 诚盼能与贵组织数据开源专委会、人工智能与医疗健康相关专委会深入对接，并愿全力承担该分论坛的学术策划、国际嘉宾联络、技术现场演示与会务协同工作。期待您的宝贵指导与回复！
>
> 此致  
> 敬礼！
>
> **刘文印** 教授  
> 北京邮电大学 / 中关村实验室 / 国家重点研发计划（`2026YFE0234700`）项目负责人  
> 邮箱：`liuwy@zgclab.edu.cn`  
> 开源项目主页：`https://triza-cn.github.io/ingenuity-commons-seed/`
>
> ---
>
> **English Summary (For International Committee Review)**  
> Dear World Data Organization (WDO) Secretariat and 2027 World Data Congress Organizing Committee,  
> We respectfully submit a thematic sub-forum proposal titled **"Machine-First High-Quality Scientific Lineage and Trusted Open Data Circulation for AI-Driven Discovery"** aligned with the Congress pillars of *High-Quality Data*, *Data–AI Co-Innovation*, *Open-Source Data*, and *Trusted Data Circulation*. Backed by National Key R&D Program of China Grant `2026YFE0234700`, cross-ecosystem empirical audits (arXiv, PubMed Central, CRAN WebR, IETF), the open-source **TRIZᵃ Ingenuity Commons (TIC)** machine-first Parquet/CSR/Iceberg prototype (`CC BY-SA 4.0` / `Apache-2.0`), and the **MartXData** ("data stays, code moves") federated verification platform, our team (Beijing University of Posts and Telecommunications & Zhongguancun Laboratory) is ready to co-organize this international forum, live sandbox demo, and open data standards launch in Beijing in July 2027.  
> Contact: Prof. Wenyin Liu (`liuwy@zgclab.edu.cn`).
