# Paper Audit 1.1.1 · 公开引文提交通道

[下载中心](https://triza.cn/app/#downloads) · [GitHub 版本和校验文件](https://github.com/TRIZa-cn/triza-paper-audit/releases/tag/v1.1.1) · [审稿包交件](https://triza.cn/tic/#paper-audit) · [人工核查](https://triza.cn/tic/#review)

## 提交者

使用 Node.js ≥20。解压后先运行 `node --test`。在本机审计，再用一个新目录导出：

```sh
node bin/paper-audit.mjs --input published.json --out report.json --export-tic batch
```

输入示例见[公开样例](paper-audit-example.json)。示例取自 [PRISMA Statement](https://doi.org/10.1371/journal.pmed.1000097)（Moher 等，2009，CC BY）第 18 条参考文献，指向 [Liberati 等](https://doi.org/10.1371/journal.pmed.1000100)。仅用于本机演练，勿重复上传。作者字段为节选。实际交件请用自己的匿名代号。

仅提交已公开发表、有权公开分享的内容。请检查四项内容，删除不应分享的资料并重新导出。不要交未发表论文、私人审稿记录、身份信息或凭据。

- `manifest.json` 批次、文件摘要、公开声明
- `e1_amendments.jsonl` 逐条引文及证据
- `blind_review_batch.json` 不含机评标签的题目
- `e2_attestations.json` 可为空的随包判断记录

推荐在官网上传核过的原始四文件 ZIP，每包 ≤256 KiB，单独一包，确认 SHA-256 再提交。不要手工重压、混入报告或上传启动器。若已用 CLI 的 `--push-tic --confirm-public-push` 交件且 `shaVerified=true`，保留回执，勿二次提交。CLI 和网页凭证分离。回执只表示收件，不能据此声明双人通过、入图或正式贡献。

## 核查人

在同一浏览器先登录官网，回到核查台选「论文引用盲核」。请回避自交、作者、随包判断或利益冲突。核实两篇作品、原段落、章节及参考文献编号。选择实质沿用、背景、错误或暂缓，并写可复查依据。若不适合，请释放任务；24 小时到期也会释放。请勿公开待核答案。

每对文献先隔离，编辑核对公开原文与精确摘录后才放出两个独立席位。每人只能占一个席位。核查时只向核查人提供书目与公开引文，隐藏工具打分、投稿代号、评议附件及前一位意见。两人一致仍需独立终核，冲突、错误、暂缓需仲裁。与原有 69 条题池分开计数。
