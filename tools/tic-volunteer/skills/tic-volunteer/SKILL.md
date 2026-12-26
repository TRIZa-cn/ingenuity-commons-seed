---
name: tic-volunteer
description: 核对谱系补图包，在用户指定学科下生成一个只含公开书目和清单的独立回传包。
---

在此文件向上三级的解压目录中，先用 python -B run.py --check 检查内包，另将 ZIP 与协调者公布的 SHA-256 比对。用 python -B run.py --plan 查看任务。
核对用户选择的公开代号与学科。经用户同意联网后执行 python -B run.py，仅输入这两项，限一轮。不要读取个人资料、密钥或账号；不要上传文件、修改全局配置或 Git。将生成的 TIC-*.zip 路径、TIC-SUBMIT 一行和未通过项交用户决定如何转交。无合格数据时如实报告，不构造提交。
