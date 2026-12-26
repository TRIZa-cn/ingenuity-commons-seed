# 倕思薪火 · 单轮补图候选

需要 Python 3.11 或更新版本。使用独立目录解压。先核对协调者单独发出的 ZIP 哈希。运行时仅向 OpenAlex 查询公开文献，不需要账号、Git 或密钥。请遵守数据服务的配额，遇到限流请停下。

- Windows 双击 run.bat。在 PowerShell 中也可输入 `py -3 -B run.py`。
- macOS 或 Linux 在解压目录执行 `sh run.sh`。
- 只想离线核对安装包时，在上述 Python 命令后添加 `--check`，或使用 `sh run.sh --check`。

输入分配给你的公开席位代号和学科序号。只跑一轮，没有合格记录就不生成提交。请把本轮新生成的 ZIP 和终端打印的 SHA-256 定向交回 dev71。不要回传整个目录。只打包本轮 JSONL 与清单，无自动上传。

新数据以 E0 候选边进入复核。请提供人工确认的跨学科归类和文献出处。摘要只能校验内容，贡献身份以原节点的签名回传为依据。种子标签、被引次数和日期需复核，候选条数不直接换算成贡献份额。

RC2.1 内含程序、基准快照、PLAN.md 学科任务表和可选的本地 Agent 技能 skills/tic-volunteer。无需安装其他插件。Windows 双击 check.bat 可离线自检，run.bat 执行单轮。若系统找不到 Python，请先从 python.org 安装 Python 3.11 或更新版本。重启时沿用同一目录和代号。Ctrl+C 可停止，不开启后台。收到 401、403 或 429 时停止并回报错误码。默认不安装到任何宿主，也不会自动加入群聊。

如需可选的群聊协作，请用自己的账户在 https://triza.cn/app/#downloads 获取 TRIZaNet 并向房主申请。外部志愿者可以完全省略此步。

协调端专用命令为 python scripts/tic_return.py 结果.zip 核验过的SHA256 --expected-worker 已分配代号。请先从签名消息或邀请人原渠道核实代号，不得从 ZIP 反填。此命令只做本地接收检查。外部志愿者无需执行。
