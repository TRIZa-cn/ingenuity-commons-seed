---
name: tic-volunteer
description: 核对谱系补图包，在用户指定学科下生成一个只含公开书目和清单的独立回传包。
---

在此文件向上三级的解压目录中，先用 python -B run.py --check 检查内包，用 python -B run.py --plan 查看任务。
支持自动代号和自动选科。经用户同意联网后执行 python -B run.py，代号、学科均可留空，限一轮。不要读取个人资料、密钥或账号；不要上传文件、修改全局配置或 Git。将生成的 TIC-*.zip 路径、TIC-SUBMIT 一行和未通过项交用户决定如何转交。无合格数据时如实报告，不构造提交。


## Domain-Test-50cd58c 自助首轮

本包仅用于独立复核，SHA-256 使用同目录 .sha256 文件。
可用时请先比对 ZIP，若不符立即停止。只有本地转发件时，请先检查来源和包内 SHA256SUMS.txt，再运行 python -B run.py --check。告知用户仅完成包内一致性核对，来源待核。用户同意后可试跑一轮。无需申请席位或学科。两次回车或 python -B run.py --auto 自动分配，代号存于 ~/.tic-volunteer/profile.json 的 worker_id。指定示例 python -B run.py --worker v-example --domain 10。只访问 OpenAlex 公开书目，无自动上传，私有认领凭证留在本机。个人 Key 仅本人在本机交互终端用 --key 隐藏输入。遇429停止，等额度恢复后原目录同代号同学科恢复。

交件前请先让用户确认。用户可在 https://triza.cn/tic/#upload 自行提交结果 ZIP 并保存回执。不得上传私密凭证。


## Domain-Test-50cd58c 自愿自动交件
默认关闭。--auto 仅自动选题，不代表上传授权。先正常运行一次，记住公开代号，检查 ZIP。
仅在本人同意分享新生成的公开文献、引用、代号和认领承诺后，在同机同用户下双击 enable-upload.bat
或执行 python -B run.py --upload on（Mac 用 python3），阅读后输入 YES。只对此代号此后新产生的包有效。
保持原代号并运行 python -B run.py --auto --lease 采一轮；另行指定 --worker 时须另行同意。
每个用户/代号复用一个固定匿名上传席位，每24小时最多24包，不托管定时，不自动交历史包。
--upload status 查状态，--upload off 关闭，不再发新请求；已发出的请求无法撤回。
断网/限流时保留完整小包，下次运行先续交，或 --resume 只续交不采集；按包恢复，已签收包跳过。
本机 ~/.tic-volunteer/outbox-v1/ 下有私密席位与回执，勿分享。认领秘密留在 claims。无须提交账号或个人 API Key。
仅可交件于 https://triza.cn/tic/ ，拒绝跳转。待审不等于已入图。不要把审稿包、缓存或私有数据放进队列。
