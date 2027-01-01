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
