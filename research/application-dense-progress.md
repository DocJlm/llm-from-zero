# 1507检索向量与Lab89：制作进度

## 2026-10-05：首批研究证据

1506正式接入在e62efb6已完成限定验收；全书尚未完成、1503–1506独立复核待做，Goal继续active。当前分支main，持续私有备份，不部署公开半成品。

完成：

- 1507八节设计保存为 `research/reading/application-dense-intake-design.md`。拟页retrieval-vectors.md，id course-retrieval-vectors/order1507；仍未写候选正文、未建Lab89。
- SBERT正式11页文字+全部页图实际读完，2图7表含参考文献；BGE候选模型完整共享README+七配置读完；Faiss度量文章正文读完。没有跑论文代码或模型。
- all-in-rag两篇全文与两份配套代码复读；Notebook3全部38cells复读；Notebook4沿用旧62cells完整阅读，本轮只补限定段落和配图旁文。7张过去未看的Notebook3/4图已抓取核Git blob并逐图亲看。
- 来源说明 `research/reading/application-dense-source-notes.md`；状态 `application-dense-source-ledger.json`；固定身份 `research/manifests/application-dense-sources.json`。e7b8bd核对12个一手文件和18个Datawhale文件，24条阅读状态，不靠下载自动产生“已读”。
- 保留失败：f1c546错误假定4-2.png的实际格式必为PNG；755a1b修复并核固定commit/blob，实际JPEG。9cf1d1的Notebook4大段输出截断，不算本轮新全文阅读；后续065615完整读cells29–39。

尚未做：

- DPR只下载/抽取13页，正文及图表未读；不要把摘要定位或PDF已落盘当通读。
- BGE的小写处理差异、Normalize无配置的load流程待源码核；model.safetensors只读元数据，未下载。
- 小模型CPU路线的版本、tokenizer、prefix、pooling、normalization、truncation、空间身份和fixtures未冻结。当前venv与bundled Python都没有torch/transformers；尚未安装新包。
- 几何probe、Lab89实现/运行、1507正文/独立审校/构建/浏览器验证均未做。本轮没有修改网站或重跑1506检查。

下一步：读DPR需要的真实方法与评测范围，核ST历史wrapper与模型输入差异；固定原创几何输入、可比较空间合同及CPU模型路径，再写前三节与完整实验设计。范围仍包含整书17方向、模型家族、原文精读和CPU至多GPU实验设计；不是只做完这一章就结束Goal。
