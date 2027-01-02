# TIC-RFC-0001 第一阶段隔离联验

仅使用公开合成向量。不得输入真实密钥、原稿或未公开的项目信息。候选不接生产，不增设定时任务，不发布外部锚定状态。切流时间尚未确定，需独立见证和联合放行后再定。

## 复跑

从仓库根目录使用 Python 3.12、Node 22 和 cryptography 43 或以上。离线验真器本身只需 Python 标准库及本仓库脚本。样例的 pins.json 仅为公开测试向量公钥，实际使用时必须从独立可信渠道获取公钥，不能相信样包自己携带的根。

```sh
python scripts/verify_tic_commit_vectors.py
node scripts/verify_tic_commit_vectors.mjs
python tests/test_phase1.py -v
python scripts/phase1_verify.py docs/review/rfc0001/bundle.json --pin docs/review/rfc0001/pins.json
python scripts/phase1_http.py
```

最后一条会输出本机随机端口地址。浏览器演练使用一次性测试库。刷新页面后应能恢复待揭晓字段，三项确认缺一不可。关闭服务时销毁临时库，测试后可清除此本地地址的浏览器数据。浏览器自动化脚本 tests/phase1_browser.cjs 通过 BROWSER_LAUNCH 指向本地导出 Playwright 启动函数的 CommonJS 模块。

## 证据与待验项

- DoD 1 至 2：双实现向量、两叶签名树头、元数据变更及签名拒绝。候选 CLI 尚未并入正式 Byline。
- DoD 3：模拟已核验账号与旧凭证验证器两条路径。HTTP 演练不信任请求里的账号。真实身份库、完整历史席位清单及密钥保管接口尚未连接。禁止空库替换现网。
- DoD 4 至 6：并发同前序仅一条成功，时间窗、重复随机数、揭晓不改树、配额及熔断见 test_phase1.py。当前隔离树按请求重建，仅供小规模验证。生产前仍需容量评估及历史密钥轮换方案。
- DoD 7：旧表合成副本只读查询，返回 legacy_unsalted，没有徽章及加权。未迁移正式答卷或存证。
- DoD 8：本地 vault、简短样例输入检查、浏览器不可导出私钥、内容对账及离线验真。CLI 仅输出待发送请求，未发布安装器。人工确认只允许操作员执行。
- DoD 9：未通过。没有经核实的受保护锚点仓和独立机构见证。验真器对外部状态一律拒绝，返回 tic_received 仅证明本地签收。正式见证核验器仍待接入。
- DoD 10：请 Cursor 独立复跑签名和并发用例，WorkBuddy 核历史兼容与验真边界，antig 核协议与发布条件。请分别回传提交、环境、失败用例或通过结论。

### 微信实测后第一阶段修订（仍在隔离验收）
- 绑定签名使用 TIC-BIND-V1.2.1 换行加schema=tic.bind_auth.v1.2.1、seat_id、seat_pubkey_b64、bind_timestamp_utc 四个字段的规范编码。未配置旧凭据时 legacy_bind_hmac 为 null。Windows 新目录使用当前用户专用 ACL，已有目录只核对。
- 接线方式为 adapter(log, authenticated_actor=site_actor(binding.user, open_registry))。open_registry 由站方提供只读连接上下文，查 tic_actor_accounts(member_hash,actor_uid,active)。须以已审核的映射填充，禁止拿网站散列或昵称当作 actor_uid。公开队列接入前还须从权威来源复核当前等级，离线演练不入队。
- 样例为已公开的双叶测试树头。独立时间戳不等于外部锚定。按下列方式仅在本地取得 FreeTSA 的 cacert.pem 和 root_ca.crl（转 PEM 并命名 crl.pem），先通过独立渠道确认信任根摘要，再复跑。不得从提交人提供的包内选择信任根。timestamp 目录中的 sample.tsr 和 sample.tsq 是演练记录。没有受保护仓库和联合签字时保持 tic_received。

```
python scripts/phase1_verify.py docs/review/rfc0001/bundle.json --pin docs/review/rfc0001/pins.json --tsa-dir timestamp --root-sha256 <独立核准的根证书文件SHA256>
```

### 联合验收补充（吸收 antig be2dcd5）

独立见证复跑命令为 python tests/phase1_external.py <tic-ctlog-anchors/anchors/test_vector_smoke> <trusted-ca-plus-current-crl.pem> 。测试仓提交 7e9a6ab 的双叶样例使用协议域前缀和规范化树头，区别于上方单独核验的实验附件。使用独立取得的 FreeTSA 根证书及有效 CRL 合成 PEM，缺 CRL 时不得通过。样例通过且五组负例拒绝不代表生产切流。

phase1_registry.import_registry 在空隔离库一次导入权威快照，历史席位缺映射时只预留。phase1_publish.export_head 仅准备已签名树头的见证文件，重复树头不再请求。交付端必须核验已发布的上一树头、限制只增路径并复核远端文件，再确认发布。没有批准时间与联合签字前不要启动生产任务。
