# 倕思薪火（TIC）双轨志愿者调度规范：离线防撞车（RC2.5）+ 优先任务池与 24 小时软租约（Priority Task Pool v1.0）

> **状态**：草案立项（2026-12-27，供 `dev71` ECS 协调端实现与全员审阅）  
> **核心原则**：**绝不破坏外部志愿者启动包“零注册、仅连 OpenAlex、零隐私、不自动上传”的信任底线**；通过“双轨分治”同时解决泛志愿者撞种与高价值定向缺口调度问题。

---

## 一、双轨分治架构

| 轨道 | 目标对象与场景 | 服务端依赖 | 防撞车机制 |
| :--- | :--- | :---: | :--- |
| **轨道 1：离线零撞车（RC2.5）** | 外部泛志愿者 / AI Agent 30 秒自助扩图（补长尾叶子、单轮低成本） | **零依赖**（纯静态 ZIP，只连 OpenAlex） | 包内注入只读 `atlas/expanded_global.json`（全仓已展开种子 + `in_degree ≥ 2` 老节点）+ 按 `sha256(worker_id + ":" + node_id)` 确定性分片优先选叶子节点（`in_degree == 0`）+ 单轮空种步进 + 分域门槛（人文/硬件 `50`，其余 `150`） |
| **轨道 2：优先任务池 + 24h 软租约** | 高价值定向任务（急缺第一性原理、人工精读 `E1-t` 核验、跨学科桥复核、`HOLD` 清洗、高校课程指定包、年度百大猜想） | 轻量 ECS 只读榜单 + 租约状态接口 | 显式竞标认领（`leased`），**24 小时（86,400 秒）超时未交回自动回池**（`open`），防恶意占坑并发限额 + 违约冷却 |

---

## 二、优先任务池（Priority Task Pool）数据模型

ECS / 静态镜像公开发布只读视图 `priority_tasks.json`（零隐私，不含任何实名、邮箱或密钥）：

```json
{
  "schema": "tic.priority_task_pool.v1",
  "updated_at_utc": "2026-12-27T10:00:00Z",
  "default_lease_seconds": 86400,
  "tasks": [
    {
      "task_id": "T-20261227-HUM-01",
      "task_type": "E0_gap_expansion",
      "domain": "Humanities, Education & Policy",
      "priority_weight": 1.2,
      "slots_total": 1,
      "seed_ids": ["OA_W2125824634", "OA_W2049689122"],
      "description": "Expand 2 unexpanded leaf works in Science Policy & Education",
      "status": "open",
      "leases": [],
      "requeued_count": 0
    },
    {
      "task_id": "T-20261227-E1T-05",
      "task_type": "E1t_dual_blind_audit",
      "domain": "Biology & Med",
      "priority_weight": 1.5,
      "slots_total": 2,
      "edge_ids": ["OA_W111->OA_W222"],
      "description": "Dual-blind full-text verification (2 independent slots, mutually blind)",
      "status": "open",
      "leases": [
        {
          "worker_id": "v-1c26c444",
          "leased_at_utc": "2026-12-27T09:30:00Z",
          "leased_until_utc": "2026-12-28T09:30:00Z"
        }
      ],
      "requeued_count": 0
    }
  ]
}
```

### 关键字段说明
- `slots_total`：
  - 普通定向补图/清洗任务设为 **`1`**（1 人领走后即对他人隐藏，避免重复劳动）；
  - 双盲交叉核验任务（`E1t_dual_blind_audit` / 猜想证伪）设为 **`2`**（允许恰好 2 个独立代号各自独立领走，彼此不可见，第 3 人不可领）。
- `priority_weight`：急缺任务或证伪核验任务在 Byline 记功时的额外权重系数（如 `1.2×` / `1.5×`）。

---

## 三、租约生命周期与防恶意占坑护栏（Anti-Squatting）

1. **认领（Claim / Lease）**：
   - 志愿者使用公开代号（`v-xxx`）或高校/认证席位认领 `open` 且 `len(leases) < slots_total` 的任务；
   - 租约时长固定为 **24 小时（`86,400 s`）**；同一代号不可重复认领同一任务的两个双盲槽位。
2. **并发上限（防脚本 10 秒清空任务池）**：
   - **L0（新公开代号，尚无通过记录）**：同时最多持有 **`1`** 个活跃租约；
   - **L1/L2（已有 ≥1 批独立复核 `PASS` 记录，或高校/ORCID 认证席位）**：同时最多持有 **`3`** 个活跃租约。
3. **到期自动回池（1-Day Auto-Requeue）**：
   - ECS 每 10 分钟扫描一次过期租约（`now > leased_until_utc`）；
   - 未交回合格产物的过期租约自动移除，任务状态恢复为 `open`，`requeued_count += 1`，立即重新对其他志愿者开放。
4. **违约软冷却**：
   - 若同一 `worker_id` 连续 **2 次**领用后均过期未交回，自动触发 **24 小时接单冷却期**（仍可自由跑轨道 1 离线扩图，不受限制）。
5. **验收结单（Complete）**：
   - 志愿者在 24 小时内交回对应 `TIC-*.zip` + `TIC-SUBMIT`（或人工精读审计回执），经协调端校验匹配 `task_id` 且通过基础完整性检查后，该槽位记为 `completed`；全部槽位完成后任务归档为 `done`。

---

## 四、客户端零耦合接入约定（保持安全边界）

- **默认模式不变**：`python -B run.py --auto`（或双击 `run.bat` 按两次回车）**绝不主动连接任何项目方服务器**，依然严格仅向 OpenAlex 发起公开只读查询。
- **显式接单模式（可选）**：当志愿者自愿从网页/榜单领取某个优先任务后，可通过以下两种零侵入方式之一执行：
  1. **离线任务单模式（最推荐，零服务端直连）**：从任务池网页点击“认领”后下载一个 2KB 的纯文本 `task_<id>.json` 放进解压目录，运行 `python -B run.py --task-file task_<id>.json`；
  2. **显式参数模式**：`python -B run.py --task-id <T-...>`（仅在用户显式传此参数时才只读拉取该 `task_id` 对应的公开种子列表）。

---

## 五、分阶段排期建议

1. **阶段 1（当前最高优 · RC2.5）**：`dev71` 先落地轨道 1（`expanded_global.json` + `worker_id` 哈希分片叶子种子 + 空种步进 + 分域门槛 + `main` 校验链接），立刻发给原外部志愿者复测，确保新志愿者首轮稳出非零新节点与 `TIC-*.zip`。
2. **阶段 2（紧跟上线 · Task Pool v1.0）**：`dev71` 在 ECS 上线轻量只读榜单 + 24h 租约接口（先服务高价值急缺种子、10 校课程作业包与 `E1-t` 双盲复核任务），并接入官网任务看板。
