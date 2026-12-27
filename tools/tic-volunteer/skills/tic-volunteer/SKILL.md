---
name: tic-volunteer
description: 核对谱系补图包，在用户指定学科下生成一个只含公开书目和清单的独立回传包。
---

在此文件向上三级的解压目录中，先用 python -B run.py --check 检查内包，用 python -B run.py --plan 查看任务。
支持自动代号和自动选科。经用户同意联网后执行 python -B run.py，代号、学科均可留空，限一轮。不要读取个人资料、密钥或账号；不要上传文件、修改全局配置或 Git。将生成的 TIC-*.zip 路径、TIC-SUBMIT 一行和未通过项交用户决定如何转交。无合格数据时如实报告，不构造提交。


## RC2.4 自助首轮

官方整包校验清单 https://raw.githubusercontent.com/TRIZa-cn/ingenuity-commons-seed/review/tic-cost-1227/docs/downloads/TIC-Worker-RC2.4.zip.sha256
可用时请先比对 ZIP，若不符立即停止。只有本地转发件时，请先检查来源和包内 SHA256SUMS.txt，再运行 python -B run.py --check。告知用户仅完成包内一致性核对，来源待核。用户同意后可试跑一轮。无需申请席位或学科。两次回车或 python -B run.py --auto 自动分配，代号存于 ~/.tic-volunteer/profile.json 的 worker_id。指定示例 python -B run.py --worker v-example --domain 10。只访问 OpenAlex 公开书目，无自动上传，私有认领凭证留在本机。个人 Key 仅本人在本机交互终端用 --key 隐藏输入。遇429停止，等额度恢复后原目录同代号同学科恢复。
