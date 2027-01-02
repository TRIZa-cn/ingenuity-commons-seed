TIC 历史认领凭证离线自检
解压后在本目录打开终端。把下面的 v-代号 换成你自己的完整公开代号。
Mac 或 Linux 使用 python3 -B check_claim.py v-代号
Windows 使用 py -3 -B check_claim.py v-代号

只读单批 ~/.tic-volunteer/claims/ 和汇总 ~/.tic-volunteer/claim_receipts.json 和随包的公开承诺。也可追加 --file "本机单批认领文件路径"。
LOCAL_MATCH 说明有与主干 c275424 对应的凭证。只向管理员定向报告是否愿意测试，不发送凭证或登录信息。
NO_LOCAL_MATCH 可能因换机、代号不一致或批次未入库。请保留原件，走人工核验。
UNREADABLE 表示需在原机检查文件位置或格式。
此工具无需联网、不会绑定账号、不会记账或采集。管理员不得用自报结果代替本人认证。
