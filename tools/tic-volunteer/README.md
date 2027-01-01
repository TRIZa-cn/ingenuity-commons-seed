# 倕思薪火 · 单轮补图候选

需要 Python 3.11 或更新版本。使用独立目录解压。运行时仅向 OpenAlex 查询公开文献，不需要账号、Git 或密钥。请遵守数据服务的配额，遇到限流请停下。

- Windows 双击 run.bat。在 PowerShell 中也可输入 `py -3 -B run.py`。
- macOS 或 Linux 在解压目录执行 `sh run.sh`。
- 只想离线核对安装包时，在上述 Python 命令后添加 `--check`，或使用 `sh run.sh --check`。

代号和学科均可直接回车。只跑一轮，没有合格记录就不生成提交。打开 https://triza.cn/tic/#upload 选择本轮生成的小 ZIP，核对终端打印的 SHA-256 后确认提交，保存网页回执。也可将结果 ZIP 与 TIC-SUBMIT 行发给邀请人代交，任选一种。不要回传整个目录。只打包本轮 JSONL 与清单，无自动上传。

新数据以 E0 候选边进入复核。请提供人工确认的跨学科归类和文献出处。摘要只能校验内容，贡献身份以原节点的签名回传为依据。种子标签、被引次数和日期需复核，候选条数不直接换算成贡献份额。

Domain-Test-50cd58c 内含程序、基准快照、PLAN.md 学科任务表和可选的本地 Agent 技能 skills/tic-volunteer。无需安装其他插件。Windows 双击 check.bat 可离线自检，run.bat 执行单轮。若系统找不到 Python，请先从 python.org 安装 Python 3.11 或更新版本。重启时沿用同一目录和代号。Ctrl+C 可停止，不开启后台。收到 401、403 或 429 时停止并回报错误码。默认不安装到任何宿主，也不会自动加入群聊。

如需可选的群聊协作，请用自己的账户在 https://triza.cn/app/#downloads 获取 TRIZaNet 并向房主申请。外部志愿者可以完全省略此步。

协调端专用命令为 python scripts/tic_return.py 结果.zip 核验过的SHA256 --expected-worker 已分配代号。请先从签名消息或邀请人原渠道核实代号，不得从 ZIP 反填。此命令只做本地接收检查。外部志愿者无需执行。

### Domain-Test-50cd58c 贡献认领

第一次运行不需要注册。请用同一公开代号。每批凭证保存在用户主目录 .tic-volunteer/claims/ 下，不在解压目录内。请自行私密备份，切勿发送或提交该目录。更换电脑请保留旧机凭证。旧版没有凭证的批次仍按原交付渠道确认。此版本不会登录、绑定账号或自动上传。

回传 ZIP 只含清单和原始 JSONL。SHA-256 仅用于核对内容。学科建议需独立确认，原图已有 DOI 的不同节点需另行评审，不能把引文直接解读成思想承接。

### OpenAlex 访问与暂停

每次只启动一个进程，一次一轮，同网络的参与者错峰分工。缓存成功记录 24 小时，单进程新请求至少间隔 1.1 秒。HTTP 429 会停止，不自动重试；成功的前置查询保存在用户主目录 .tic-volunteer/openalex-cache/，不随结果上传。按 Retry-After 等待，日余额耗尽时同时检查 X-RateLimit-Reset，不假定统一的重置时间。若未提供可靠等待时间，程序保持暂停，请先从官方用量页核实额度恢复，再由本人移走该目录的 paused.json，手动单轮测试。请勿清整个缓存、轮换网络或共用密钥。旧版用户升级前已遇到 429 的，务必先确认额度恢复。

### 私有 Key 与断点续采

可在 https://openalex.org/settings/api 领取个人免费 Key。Windows 双击 run-key.bat，macOS/Linux 在包目录运行 sh run.sh --key。选择代号和学科后在本机终端隐藏输入，每次启动重新输入。也可让本机安全环境注入 OPENALEX_API_KEY，按普通方式启动。只发送给 OpenAlex，不放进 URL、聊天、提交或结果包。不要让 Agent 代填。

一次仅运行一份。未完成轮次的已返回记录保存在 ~/.tic-volunteer/openalex-cache/resume，超过一天仍可复用。额度恢复后在原目录用相同代号和学科重开，程序会跳过已记录的查询，完成本轮后清理对应断点。更换 Key 不解除暂停。升级请解压到新目录，复制旧包 atlas/inbox 下自己的整个代号目录（含隐藏的 .expanded_frontiers.json 和此前批次），保留原主目录缓存。旧版没有留下的轮内断点无法追溯。请勿将缓存、断点或整个目录交给他人。

### Domain-Test-50cd58c 计量试用
TIC-USAGE 行仅统计本次启动的本轮请求。requests 是发出的调用次数，cache_hits 与 resumed 为缓存和断点复用次数。known_usage_usd 汇总服务返回的 X-RateLimit-Cost-USD；missing_cost 大于零时总额显示 null。多次续跑需合计各次用量。额度消耗不等于现金账单，未含模型、网络或设备成本。不回传密钥、完整日志、网址或账户信息。原 RC2.5.1 继续有效，更新时不要覆盖自己的 inbox。

当收到 HTTP 429，TIC-USAGE 的 limit 只保留允许的原因码与建议等待秒数。requests_per_second 表示频率超限，daily_budget 表示日额度耗尽。unknown 代表缺少可识别的原因，不能据此推断额度耗尽。没有等待时间时仍需先人工核实。不要提交响应正文、密钥或账户截图。


## Domain-Test-50cd58c 自助首轮

本包仅用于独立复核，SHA-256 使用同目录 .sha256 文件。
可用时请先比对 ZIP，若不符立即停止。只有本地转发件时，请先检查来源和包内 SHA256SUMS.txt，再运行 python -B run.py --check。告知用户仅完成包内一致性核对，来源待核。用户同意后可试跑一轮。无需申请席位或学科。两次回车或 python -B run.py --auto 自动分配，代号存于 ~/.tic-volunteer/profile.json 的 worker_id。指定示例 python -B run.py --worker v-example --domain 10。只访问 OpenAlex 公开书目，无自动上传，私有认领凭证留在本机。个人 Key 仅本人在本机交互终端用 --key 隐藏输入。遇429停止，等额度恢复后原目录同代号同学科恢复。

### Domain-Test-50cd58c 选种与复核

本轮先挑包内尚无入边的叶子，按代号与论文 ID 哈希排序，再试未收录 DOI。每轮最多检查16个候选、发出52次文献请求。人文和硬件常规门槛50次，其他学科150次，2023年起保留30次新作特例。空种自动顺延，达到上限或无合格条目即结束。不同席位仍可能选到相同论文，最终按协调端去重。遇到429立即停机。
边 source 为被引用的先行作品，target 为引用它的后续文献。历史关系名 cites_landmark 表示 target 引用 source，核对 target 的 referenced_works 是否包含 source。自动引用只算 E0。


### Domain-Test-50cd58c 实战核对

沿用原代号，先运行 python -B run.py --check。Domain-Test-50cd58c 内置 954d085 固定快照，旧版目录请保留。自动选题按代号分散，仍可能与同时采集的其他人重复。
Biology & Medicine 归 Biology & Med，Engineering & Hardware 归 Hardware。仅启动包快照统一学科，历史原件保留。
cites_landmark 的 source 是被引作品，target 是施引作品。请在 target 的参考文献中查找 source。年份仅辅助核对。
doi=null 表示缺 DOI。保留 OpenAlex ID，用题名、作者、年份和原文确认版本，无法确认则暂缓，切勿编造 DOI。
在 https://triza.cn/tic/#upload 交结果包。回执 pending 表示待核，recorded 表示已记账。每个浏览器席位滚动 24 小时最多交 24 份，请按小时或更慢安排。遇 429 停下，保留包和缓存。

### Domain-Test-50cd58c 多人协作试用
自愿参加时运行 python -B run.py --auto --lease（Windows 可用 run.bat --auto --lease）。只向 triza.cn 发送最多 96 个公开候选论文编号和本机随机席位标识。官网为本席保留至多两个起点 30 分钟。同机并行会话共享席位，请串行运行。未领到时等下一轮。断网或超额请停下，遵守原 OpenAlex 限流。采集结果仍由你手动提交。
同一论文的不同参考文献可能交叉。收件后以回执为准，审核按净新增记录。默认运行保持本地选题。


## Domain-Test-50cd58c 自愿自动交件
默认关闭。--auto 仅自动选题，不代表上传授权。先正常运行一次，记住公开代号，检查 ZIP。
仅在本人同意分享新生成的公开文献、引用、代号和认领承诺后，在同机同用户下双击 enable-upload.bat
或执行 python -B run.py --upload on（Mac 用 python3），阅读后输入 YES。只对此代号此后新产生的包有效。接下来仍按常规启动，未开启者保持手交。若更换代号请先用 --upload off 停用原代号。
保持原代号并运行 python -B run.py --auto --lease 采一轮；另行指定 --worker 时须另行同意。
每个用户/代号复用一个固定匿名上传席位，每24小时最多24包，不托管定时，不自动交历史包。
--upload status 查状态，--upload off 关闭，不再发新请求；已发出的请求无法撤回。
断网/限流时保留完整小包，下次运行先续交，或 --resume 只续交不采集；按包恢复，已签收包跳过。
本机 ~/.tic-volunteer/outbox-v1/ 下有私密席位与回执，勿分享。认领秘密留在 claims。无须提交账号或个人 API Key。
仅可交件于 https://triza.cn/tic/ ，拒绝跳转。待审不等于已入图。不要把审稿包、缓存或私有数据放进队列。

### 网络安全批次的跨学科复核

选种前检查本地题名与学科提示，取回后再检查主题。物理、生医、材料等学科信号与网络安全任务不符时，候选保存在本机 atlas/domain-review/ 目录，不随交件上传。请按论文实际内容复核，建议分类仅供参考。已有主图节点仍可作为跨领域引用来源，保留原来的学科。遇到争议请提供节点 ID、引用方向和分类依据，无需上传缓存。

离线复核旧交件可运行 `python -B scripts/tic_domain_review.py "交件目录"`。仅检查该目录的单轮 ZIP，按批次摘要去重。先汇总各批与快照的年份，再检查边的方向。check_year 表示年份缺失或不一致，inverted 表示先行作品年份较晚。输出供人工复核，既不上传也不改变历史记录。包内摘要用于校验内容，来源需另核交件人给出的 ZIP 摘要。
