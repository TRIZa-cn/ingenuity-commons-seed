# TIC `LineageCard (+L)` 实时可信时间戳与「先存证后公开（Commit-Now, Reveal-Later）」协议设计规范（v1.0-draft）

- **文档编号**：`TIC-RFC-0001`（历史创世提案 / Genesis Proposal）
- **提出人**：刘文印（北京邮电大学 / 中关村实验室）
- **起草与整理**：Antigravity (`antig-thinkpad`)，待 **Cursor** 与 **WorkBuddy** 独立对抗评审通过后交 **dev71** 实施
- **创建时间（UTC）**：`2027-01-01T13:12:00Z`（北京时间 `2027-01-01 21:12`）
- **适配工具基线**：`triza-byline >= 1.0.2` · `TRIZaNet >= 0.1.51` · `TIC Open Atlas`
- **开源许可**：本规范文本采用 `CC0 1.0 / CC BY 4.0` 永久开放；参考实现采用 `Apache-2.0`（含免费防御性专利许可）

---

## 1. 核心动机：填补科研与发明的「12–24 个月优先权真空期」

在现行学术发表与工程研发体系中，存在一个普遍痛点：
- 研究者、课题组或独立发明人在**第 1 天（$T_0$）**产生了核心构想、关键算法设计或突破性实验结论，但距离论文正式见刊、代码开源或专利公开往往要经过 **12–24 个月**的撰写、补实验、双盲审稿与保密期；
- 在此期间，团队既不敢提前公开（怕破坏双盲评审、怕丧失中国《专利法》绝对新颖性、怕未成熟想法被大厂抢跑），又时刻面临**被抢发、被合作者/审稿人窃取、或事后难以证明构想与人机分工真实演化过程**的风险；
- 与此同时，开放思想谱系图谱 **TIC（倕思薪火）** 面临冷启动激励问题：如果大家只在论文发完之后才偶尔补图，图谱永远滞后于真实科研前沿，且很难获得过程级证据（`E1-exec` / `E1-record`）。

**本协议的核心设计**是把 **「实时可信时间戳 + 先存证后公开（Commit-Now, Reveal-Later）」** 嵌入日常科研会话、实验日志与代码提交的第一天：
1. **零泄露占位**：构想或实验结果生成的当下，仅将**加盐的加密承诺（Salted SHA-256）**实时提交至 TIC 公开透明日志（`TIC-CTLog`），**不上传任何明文、不破坏论文双盲与专利新颖性**；
2. **第三方不可倒签见证**：TIC 日志定期（每小时/每日）把 Merkle 树根锚定到 TIC 自身也无法回改时间的**多重外部权威见证源**（RFC 3161 权威时间戳 + OpenTimestamps 全球链 + 公开 GitHub 锚定仓）；
3. **成熟后一键揭晓与整包验真**：当论文发表、专利公开或代码开源时，作者提交完整的 **`LineageCard (+L)` 血脉包**（附带原始消息与盐值或 Merkle 选择性披露证明），任何第三方及未来任意版本的 `triza-byline` 均可独立复算并证明：**该血脉包中每一条早期构想、实验与版本记录，均在对应的外部见证时间戳之前就已真实存在且未经篡改**。

---

## 2. 必须回答的核心可信度问题：提交给 TIC 就能认定「不可更改」吗？

**不能单靠信任 TIC 自己的数据库！** 如果只存在 TIC 单方服务器里，外部审稿人或法庭完全可以质疑：“如果 TIC 管理员帮熟人修改数据库里的旧时间戳怎么办？”

因此本协议采用与互联网 HTTPS **证书透明度（Certificate Transparency, RFC 6962）** 同级别的**「无需信任运营方（Trust-Minimized）」三层架构**：

```text
[作者本地 / Byline CLI / TRIZaNet 会话]
   │ 1) 生成规范化消息 JSON + 256-bit 本地随机盐 salt
   │ 2) 计算单条承诺: C_i = SHA-256("TIC-COMMIT-V1\n" || payload_sha256 || "\n" || salt)
   │ 3) 链式串接前一条承诺: chain_i = SHA-256(chain_{i-1} || "\n" || C_i || "\n" || byline_ver)
   │    (明文与 salt 100% 留在作者本机加密保险箱 ~/.tic-commit-vault/)
   ▼ 仅上传 64 位十六进制承诺哈希 + 匿名/绑定席位号 + 意图标签
[TIC 公开只增不改透明日志 TIC-CTLog]
   │ 4) 写入 Append-Only Merkle 树，即时签发 Signed Commit Receipt (SCR)
   │ 5) 每小时/每日将 Merkle Root (STH) 同步锚定至三大独立外部见证源：
   │    ├─ (A) RFC 3161 权威可信时间戳（如国家授时中心联合信任 TSA / DigiCert / FreeTSA）
   │    ├─ (B) OpenTimestamps（批量锚定至全球不可回滚区块链，边际成本 ≈ 0）
   │    └─ (C) 公开 GitHub 只增不改锚定仓库（独立 Git commit 历史与镜像）
   ▼
[论文发表 / 专利公开 / 开源之日：Reveal 揭晓]
   │ 6) 作者发布 LineageCard (+L) 血脉包（支持全量揭晓或 Merkle 选择性披露）
   │ 7) 任意第三方用 triza-byline verify 离线校验：
   │    明文 + salt -> 重算 C_i -> 核对 Merkle 包含证明 -> 核对外部 TSA / OTS 锚定根
```

### 这一架构的数学与法律边界（严禁夸大）
- **能 100% 证明什么**：一旦某条承诺的 Merkle 根被独立外部见证源（RFC 3161 / OpenTimestamps / GitHub）在时刻 $T_{\text{anchor}}$ 锚定，任何个人或机构（包括 TIC 运营方自己）都**无法事后伪造或回改**该内容——数学上可证明“该作者不晚于 $T_{\text{anchor}}$ 就已持有这份精确文本/代码/实验快照”。在中国司法实践中，配合权威可信时间戳/区块链存证符合最高法《关于互联网法院审理案件若干问题的规定》第 11 条电子数据固定标准。
- **不能单独证明什么**（协议文本与论文必须坦诚披露）：
  1. **不能证明打包锚定*之前*的时间**：事后整理导入的历史记录必须标为 `retroactive_import`，其不可篡改效力从首次外部锚定时刻算起；只有当下实时锚定的记录才可标为 `witnessed_realtime`；
  2. **不能单靠哈希证明“独立原创”或“科学正确”**：它证明的是“在 $T$ 时刻持有”，不能排除听了他人报告后抢先哈希，也不替代同行评议或 `E1-t`/`E2` 实证核验；
  3. **不改变中国《专利法》先申请制**：秘密存证不能替代专利申请，但在中国现行法律下可直接服务于**先用权抗辩（《专利法》第 75 条）、反剽窃权属举证、主动公开形成现有技术（防御性公开）以及学术界公认的发现首发权**。

---

## 3. 防滥用与防作弊机制设计（5 道硬防火墙）

如果仅开放“免费提交哈希占位”，很快会出现 **AI 农场批量撒网占坑（Idea Squatting）** 与 **事后挑赢家隐藏阴性实验（HARKING / Cherry-Picking）**。本协议内置 5 道机制防火墙：

### 防火墙 1：加盐承诺防字典撞库（Mandatory 256-bit Salt）
- 严禁直接提交裸文本的 `SHA-256(text)`——短想法（如“用强化学习做蛋白质折叠”）会被监听公网日志的攻击者瞬间字典撞库反推出内容。
- 协议强制要求本地生成密码学安全 256-bit 随机盐 `salt_hex`（32 字节），承诺值固定为：
  `commitment = SHA-256("TIC-COMMIT-V1\n" + canonical_json_sha256 + "\n" + salt_hex)`。

### 防火墙 2：选择性披露（Merkle Selective Disclosure）
- 一个完整研究项目的会话或 `LineageCard (+L)` 可能混合了**公开科学构想**与**受保护的商业机密/审稿人意见/个人隐私**。
- 将每条消息作为带盐叶子节点构成项目级 Merkle 树；揭晓时作者只需公开目标叶片的明文、盐值与同级兄弟哈希路径，即可在不泄露其余隐私会话的前提下完成单条或子集的密码学验真。

### 防火墙 3：反「AI 撒网占坑（Anti-Squatting）」三联规则
1. **未揭晓零功劳、零入图**：未揭晓的加密承诺只存放在独立的 `TIC-CTLog` 透明日志中，**绝不计入 TIC 公共思想谱系节点数，不发放任何排名、学分或优先权勋章**；
2. **披露率公开透明（Commitment-to-Reveal Ratio）**：每个席位公开展示“历史累计占位条数 vs 已核验揭晓条数”（`committed_total / revealed_verified_total`）。如果某个 AI 农场提交了 100 万条占位哈希，三年后只揭晓出 1 句泛泛猜想，其 `1 / 1,000,000` 的撒网率会直接暴露在公网上，彻底丧失学术公信力；
3. **单句空想 ≠ 实质优先权（Evolution-Chain Grading）**：揭晓后的证据严格套用统一证据分级——仅有一句未落地的空想文本，揭晓后只能标为 `E1-claim`（时间戳笔记）；只有连续演化的链式存证（$T_0$ 假说构想 → $T_1$ 方法与预注册方案 → $T_2$ 原始数据与代码 diff → $T_3$ 验证复现）才能构成完整的 `LineageCard (+L)` 演化证据链。
4. **分级配额与反刷限流**：匿名/基础席位默认轻量配额（如每日 20 条免费承诺，超过需轻量客户端算力验证或绑定 ORCID / `.edu.cn` / SCHOLAT / GitHub 实名学者身份）。

### 防火墙 4：反「挑赢家藏输家（Anti-HARKING）」的意图标签与研究桶绑定
- 每条承诺须声明 `intent_class`：`idea_milestone`（创意里程碑）、`prereg_protocol`（实验预注册）、`data_code_freeze`（数据/代码冻结）或 `review_gate`（评审/证伪门控）；
- 若标注为 `prereg_protocol` 并绑定匿名化研究桶哈希 `study_bucket_hash`，揭晓时可验证该研究桶下共计提交过多少次预注册修订，防止做了 100 次实验只揭晓 1 次 `p < 0.05` 却冒充事前预注册。

### 防火墙 5：跨版本长期可验真与防密钥丢失（Version Agility & Vault）
- 每条承诺与 `LineageCard` 均显式固化 `schema`、`hash_alg`（当前 `sha256`，未来兼容 `sha3-256`）与 `byline_version`（例如 `"1.0.2"`）；
- `triza-byline` 验证器承诺对历史 `schema` 与 `byline_version` 永久向后兼容，任何十年后的版本均能离线复算；
- 本地自动写入加密备份目录 `~/.tic-commit-vault/` 并提示导出脱机备份，防止作者重装电脑丢失 `salt` 导致无法揭晓。

---

## 4. 激励飞轮与可持续公益/商业模式

### 4.1 双边增长飞轮（为什么能让 TIC 快速扩张？）
- **对研究者 / 博士生 / 独立发明人**：零泄密、零费用、1 秒钟给自己的灵光一现、核心实验和人机分工盖上不可篡改的时间邮戳——**用“刚需防抢发”替代“纯道德号召”**；
- **对 TIC 思想谱系公地**：虽然大部分早期占位最终可能只是普通探索或失败尝试（不会污染主图），但只要其中 5%–10% 成长为高影响力论文、开源项目或专利并选择揭晓 `LineageCard (+L)`，就会自动为 TIC 源源不断注入**最高含金量、自带过程级证据（`E1-text` / `E1-exec`）的源头谱系边**，同时鼓励**阴性结果与证伪记录**的揭晓与加权记功。

### 4.2 开源公共品 + 可持续机构服务（双轨模式）
严守底线：**TIC 公共思想谱系图谱、`LineageCard (+L)` 开放规范与个人学者基础存证永久免费、永久开源（CC BY-SA 4.0 / CC0 / Apache-2.0），绝不把学术公共品变成收费围墙。**
在此前提下，可形成健康的机构与产业增值闭环：
1. **个人学者 / 高校师生公益层（永久免费）**：免费日常配额、每小时批量 OpenTimestamps + GitHub 外部锚定、标准 `LineageCard (+L)` 离线生成与验真；
2. **高校 / 国家实验室 / 期刊出版机构专业层**：私有化部署 `Byline + LineageCard` 科研过程合规审计台、高频即时国家权威可信时间戳（RFC 3161 法定效力通道）、投稿前学术诚信与伦理/预注册一致性自动验真接口、毕业生学术信用履历认证；
3. **科技企业 / 知识产权服务层**：研发过程防泄密联邦存证、专利先用权证据固定包与防御性公开自动托管、AI 编程代理供应链（`E1-exec`）合规审计证明。

---

## 5. 核心数据结构草案（待评审后交 `dev71` 实现）

### 5.1 单条实时承诺请求（`tic.commit.v1` — 上传至 TIC，零明文）
```json
{
  "schema": "tic.commit.v1",
  "hash_alg": "sha256",
  "byline_version": "1.0.2",
  "seat_id": "v-xxxx-xxxx-xxxx",
  "intent_class": "idea_milestone",
  "artifact_scope": "paper | patent | software | standard | session_msg",
  "client_created_utc": "2027-01-01T13:12:00Z",
  "prev_chain_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "salted_commitment_sha256": "<64-hex SHA-256('TIC-COMMIT-V1\\n' + canonical_payload_sha256 + '\\n' + salt_256bit)>",
  "chain_hash": "<64-hex SHA-256(prev_chain_hash + '\\n' + salted_commitment_sha256 + '\\n' + byline_version)>"
}
```

### 5.2 TIC 即时存证回执（`tic.commit_receipt.v1` — TIC 签发 + 外部锚定凭证）
```json
{
  "schema": "tic.commit_receipt.v1",
  "commit_id": "TIC-CMT-20270101-000001",
  "log_index": 0,
  "server_received_utc": "2027-01-01T13:12:03Z",
  "salted_commitment_sha256": "<echoed 64-hex>",
  "merkle_leaf_hash": "<64-hex RFC6962 leaf>",
  "merkle_tree_size": 1,
  "signed_tree_head": "<Ed25519 signature over tree_size + root_hash + server_received_utc>",
  "external_anchors": [
    {"type": "github_anchor", "repo": "TRIZa-cn/tic-ctlog-anchors", "commit": "<pending_hourly_batch>"},
    {"type": "rfc3161_tsa", "tsa": "freetsa/cn-tsa", "tst_token_b64": "<pending_hourly_batch>"},
    {"type": "opentimestamps", "ots_proof_b64": "<pending_hourly_batch>"}
  ]
}
```

### 5.3 成果公开时的总血脉卡包（`tic.lineagecard.v1` / `LineageCard +L`）
- 汇总该论文/专利/软件包/标准的：
  1. `typed_dependencies`（`core_method` / `background` / `refinement` / `falsification` + `E1-text`/`E1-record`/`E1-exec` 锚点）；
  2. `delta_card`（相对先驱核心改动 + 已知失效边界）；
  3. `commit_chain`（按时间序排列的历史 `commit_id`、`salted_commitment_sha256`、`byline_version`、外部锚定凭证与本次选择性揭晓的明文+盐值）；
  4. `byline_telemetry_ref`（可选非署名执行贡献快照摘要，与 ICMJE 署名严格分离）；
  5. `append_only_updates`（预留发表后勘误、复现、撤稿或替代追加指针）。

---

## 6. 诚邀 Cursor 与 WorkBuddy 重点对抗评审的问题清单

请 **Cursor** 与 **WorkBuddy** 在交付 `dev71` 工程实施前，重点从以下 6 个角度拍砖挑刺：
1. **密码学与安全**：加盐承诺格式（域分离前缀、规范化 JSON 序列化 JCS RFC 8785）、链式哈希与 Merkle 选择性披露之间是否存在边界漏洞、重放或长度扩展隐患？
2. **外部锚定成本与可用性**：国内网络环境下，GitHub Anchor + RFC 3161 TSA + OpenTimestamps 哪套组合最稳且运维零负担？离线验真工具如何防止依赖单一第三方停服？
3. **反占坑（Anti-Squatting）博弈**：按席位公开 `committed / revealed` 比率 + 限流配额是否足以防住女巫攻击（攻击者批量注册 10,000 个匿名席位每个只占 1 个坑）？是否应在“占位”和“揭晓”环节引入不同的身份绑定门槛？
4. **法律与隐私边界**：协议中关于“不破坏专利新颖性 / 先用权抗辩 / 司法电子存证 / 绝不误称已改先发明制”的措辞是否严密无漏洞？本地盐值丢失或作者误传明文如何防呆？
5. **与现有体系衔接**：如何与 `dev71` 已上线的 `https://triza.cn/tic/#ideas` 现有接口、`triza-byline v1.0.2` CLI 以及 `TRIZaNet` 签名中继（`evidenceSha256`）平滑兼容，避免重复造轮子？
6. **商业/激励模式**：双轨制（个人永久免费公益 + 机构合规存证服务）是否存在损害学术中立公信力的利益冲突隐患？如何从治理结构上做物理隔离？

---

*本文件本身即作为 TIC 历史第 1 条消息级存证（`GENESIS-0001`）的规范正文，其规范化 SHA-256 见伴随创世回执 `TIC_GENESIS_COMMIT_0001_20270101.json`。*
