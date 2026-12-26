# TIC × MartXData「开放 AI 复核与扩展算子平台」联合上线规划书

> **版本**：v1.0 Launch Proposal（2026-12-26）  
> **联合方**：倕思薪火（TRIZᵃ Ingenuity Commons, TIC）× `martxdata.com`（国家重点研发计划数据要素开放平台，项目号 `2026YFE0234700`）  
> **核心理念**：跳出“检测并封禁 AI”的无休止攻防战，把 **“防 AI 作弊”** 逆向转化为 **“全网比拼最强垂直 AI 复核算子”**——让高校小团队、AI 创业公司与大厂靠开发高准低耗的验证算子获得真实分成，同时将 TIC 昂贵且主观的人工复核比例从 `10%` 持续压降至 `1%–2%`。

---

## 1. 业务闭环飞轮（为什么四方共赢？）

```mermaid
flowchart LR
    GOLD["TIC 定期发布脱敏跨学科双盲金标准<br/>(公开开发集 + 隐藏盲测蜜罐集)"] --> BOARD["MartXData 开放评测榜<br/>实时评测 kappa / F1 / Brier / 单位成本"]
    DEVS["外部高校小团队 / AI 创业公司 / 大厂<br/>开发垂直领域算子<br/>(生物实验协议/数学证明/代码沙箱/专利FTO)"] -->|"按「数据不动程序动」协议上架"| BOARD
    BOARD -->|"按校准精度 + 成本自动加权路由"| ROUTER["TIC 动态调度网关<br/>L0 确定性 -> L1 多算子交叉复核 -> L2 仅5-10%分歧送人类专家"]
    ROUTER -->|"产出高纯度去噪 Parquet 专项子图 & 预警"| STORE["MartXData 数据要素商店<br/>企业付费调用 / 订阅 / 购买积分"]
    STORE -->|"按 Byline 实测有效贡献率自动分账"| DEVS
    STORE -->|"公益基金反哺公共算力与基础开源底座"| GOLD
```

---

## 2. 平台核心模块设计（4 大技术支柱）

### 模块 A｜跨学科双盲金标准评测榜（Blind Verification Leaderboard）
- **数据源**：复用本项目已验证的双盲金标准生成与加密封存流水线（参考 `experiments/build_p1_blind_gold_kit.py` + `score_p1_blind_gold.py`），每季度释放 1 批脱敏基准：
  - **公开开发集（Dev Set，占 30%）**：供外部团队调试算法；
  - **沙箱隐藏盲测集（Sealed Test + Honeypot，占 70%）**：密钥与真值永不出 `martxdata.com` 评测沙箱，外部算子容器以**无外网出站权限（No-Egress Sandbox）**运行，彻底防止算子偷题或作弊！
- **核心打榜指标（四维硬核排序，禁止单一准确率刷榜）**：
  1. **与人类双盲共识一致性**：Cohen's $\kappa$ & Gwet's AC1；
  2. **概率校准度（Calibration）**：Brier Score（惩罚胡乱报 99% 置信度的幻觉算子！）；
  3. **证据锚点精确率（Witness Precision）**：返回的原文支持句段/公式/代码行号必须真实存在且定位准确；
  4. **单条边推理成本与时延**：RMB / 1,000 edges 与 p95 毫秒耗时。

### 模块 B｜标准化算子契约（“数据不动程序动”统一协议）
所有上架 `martxdata.com` 的外部复核/扩展算子（无论是 Docker 容器、WASM 模块还是本地可验证 CLI）遵循极简统一 JSON 协议：

- **输入（单批脱敏待核验记录）**：
  ```json
  {
    "schema": "martxdata.tic.verify_request.v1",
    "task_id": "T-20261226-0042",
    "domain": "pmc_biomed | arxiv_math | cran_code | patent_fto",
    "target_snippet": "...verbatim context window around citation...",
    "source_metadata": {"title": "...", "year": 2018, "doi": "..."},
    "sandbox_mode": "no_egress_blind"
  }
  ```
- **输出（强制携带最小证据锚点与校准置信度）**：
  ```json
  {
    "schema": "martxdata.tic.verify_response.v1",
    "task_id": "T-20261226-0042",
    "verdict": "CORE_METHOD | BACKGROUND_ONLY | AMBIGUOUS | REFUTED",
    "confidence": 0.87,
    "witness_anchor": {"char_start": 112, "char_end": 238, "quote_sha256": "..."},
    "runtime_ms": 42,
    "operator_digest": "sha256:..."
  }
  ```

### 模块 C｜精度-成本自适应路由器（Adaptive Consensus Router）
- **常规流量（L1）**：路由器自动挑选该学科榜单上**性价比最高、且底层架构异构的 2 个上架算子**并行独立判定；
  - 若 2 个异构算子一致且校准置信度均 $\ge 0.85$，且证据锚点通过确定性校验 → **直接自动入库（0 人工成本）**；
  - 若 2 个算子分歧或置信度偏低 → 自动升级调用第 3 个高精算子；仍无法收敛或涉及高风险（撤稿/临床/高引枢纽） → **仅将这 5%–10% 疑难边送入 L2 人工专家 reCAPTCHA 复核池**！
- **在线蜜罐持续质检**：生产流量中随机混入 2% 已知盲测蜜罐；若某算子上线后质量漂移或偷工减料，路由权重实时衰减并暂停分账。

### 模块 D｜Byline 实测有效贡献率自动分账
- 企业在 `martxdata.com` 购买 **Parquet 专项子图、私有研发谱系联邦对齐、论文/专利诚信穿透 API 或前沿爆发预警** 产生的商业收入，扣除平台基础算力成本与公益基金会留存（如 20% 反哺 TIC 公共底座）后，剩余可分配池按 **Byline 只增不改贡献账本** 透明结算给实际提供有效核验与扩展产出的外部算子团队与专家复核池。

---

## 3. 分阶段上线路线图（先跑最小可行闭环，4–6 周可见效）

| 阶段 | 周期 | 核心交付与验收里程碑 | 依托现有资产（免重复造轮子） |
| :--- | :---: | :--- | :--- |
| **Phase 1｜MVP 评测榜与首个开放算子通道** | **第 1–4 周** | ① 在 `martxdata.com` 上线 **TIC 跨学科盲测榜 v0.1** 页面与算子提交通道；<br>② 接入首批 3 个官方基线算子（确定性全文规则器 `E1-t` + 轻量 LLM 算子 + WebR 软件执行算子）；<br>③ 跑通无外网盲测沙箱与自动计算 $\kappa$/F1/Brier/延迟 | 复用 `score_p1_blind_gold.py` + `export_machine_first_parquet.py` + 脱敏 150 题评测集架构 |
| **Phase 2｜外部小团队首测与自适应路由** | **第 5–8 周** | ① 邀请首批 3–5 支高校/开源团队上架垂直算子（生物医学、数学、安全、代码）；<br>② 上线 2-算子交叉路由 + 2% 在线蜜罐监控；<br>③ 打通“分歧边自动推送至 L2 人工复核工作台” | 复用 `annotator_A/B` 离线/在线盲标工作台 + `triza-byline` 账本 |
| **Phase 3｜Parquet 专项子图商店与 Byline 分账** | **第 9–12 周** | ① 在 `martxdata.com` 正式上架首批 3 个高纯度 Parquet 专项子图（World Models、Biomed/CRISPR、Cybersecurity）；<br>② 上线积分双轨制（复核赚积分 + 企业付费买积分）与 Byline 自动分成结算原型 | 复用 `atlas/machine_first/` 流水线与 `martxdata.com` 现有商品/计费框架 |

---

## 4. 需与 `@dev71` 对齐的 5 个工程关键问题
1. `martxdata.com` 现有“数据要素商店 / 程序到数据本地运行”后端，是否已支持 **无外网出站（No-Egress）Docker/WASM 算子评测沙箱**？
2. 现有账户与计费体系能否支持 **“双轨积分（付费购买积分 + 复核赚取积分，但投票权重隔离）”** 及按 API 调用分账？
3. 首批 **TIC 开放盲测榜 v0.1 + 3 个基线算子** 挂载到 `martxdata.com` 子频道（如 `martxdata.com/tic` 或商店专区）预计需要多少工程人天？
4. 是否可直接复用 `atlas/machine_first/` 的 **Parquet + DuckDB + Merkle Root** 清单作为 `martxdata.com` 首批公开/专项数据要素样例上架？
5. 与 `Byline` 贡献账本的对接采用 webhook 事件推送还是定时拉取签名 JSONL 更契合当前后端架构？
