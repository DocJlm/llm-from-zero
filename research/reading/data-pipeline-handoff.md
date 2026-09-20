# 801–802 / Lab34 冻结交接

2026-09-20。两章全文、12题详解、标准库实验/原始材料/真实输出/作者检查完成，交root独立审校与网站整合。从本交接起保持当前草稿、实验和正式结果冻结；没有写docs、共享配置、已冻结旧包或依赖。

## 页面与路径

- `research/reading/data-pipeline-drafts/data-provenance.md`：801，`course-data-provenance`，先修704。来源/获取记录/原字节/派生正文、版本/hash、不同许可范围与合成情境中的未知状态。
- `research/reading/data-pipeline-drafts/data-cleaning-dedup.md`：802，`course-data-cleaning-dedup`，先修801。UTF8/NFC、完整行清理、精确/近重复、连通组、评测重叠、source组划分、人工误删/漏检复核。
- 建议移入 `docs/zh-cn/course/08-data-pretraining/` 保持同名。作者验证器目前fallback到该目录；若root选另一目录，需一并调整验证器fallback，不影响实验结果。
- `labs/34-data-pipeline/` 包含 pipeline/oracle_review/check_examples/verify_saved、README、stdlib requirements、config、predeclared-inputs、22份raw文件、来源清单/原题/oracle，以及正式输出。
- `data-pipeline-design.md` 在代码/正式运行前保存；`data-pipeline-create-fixtures.py` 保留原创数据形成过程，不应对已存在目录重跑；`data-pipeline-sources.md`、`data-pipeline-reading.jsonl` 记录实际来源范围。
- `data-pipeline-independent-validation.json` 与 `data-pipeline-validation.json` 保存真实检查；`data-pipeline-verify.py` 验证正文块/链接/19组检查。

完整文件/字节数/SHA清单见 `data-pipeline-delivery-sha256.json`。它排除自身和生成的pycache，不含其他代理文件。

## 复验命令

在仓库根使用现有Python环境，全部CPU标准库、默认不写新文件：

```powershell
.venv/Scripts/python.exe -X utf8 labs/34-data-pipeline/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/34-data-pipeline/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/data-pipeline-verify.py
```

`verify_saved.py`会在临时目录从不同cwd运行CLI，核五份内容输出字节与正式文件一致，再核拒覆盖。源码不导入生产pipeline或oracle_review，另写集合/BFS/决定/划分与人工统计复算。

新流水线可运行：

```powershell
.venv/Scripts/python.exe -X utf8 labs/34-data-pipeline/pipeline.py --output labs/34-data-pipeline/outputs/recheck-new
.venv/Scripts/python.exe -X utf8 labs/34-data-pipeline/oracle_review.py
```

必须选尚不存在的新目录；oracle_review默认只打印，人工标签不参与生产决定。

## 真实结果与解释

正式运行 `outputs/formal-20260920/`。生产程序SHA `daa40093d10ba6e017842a3c7adf7efd9871bbb6519f79bcff38136c1b33c2e4`；报告SHA `8c94f1902cc623763ed0b4f1aa56ae31cc896a5043450c6cb1410320838e5889`。

原22条→17条清理合格→15个精确代表；近重复比较105对。最后keep13、精确重复2、近重复1、short3、encoding1、provenance1、overlap1。train7/validation6/test0，未修改salt凑比例。全部是人工构造的流程审计材料，不是完整训练/独立泛化划分。

人工语义重复关系TP2/FP1/FN3，precision2/3、recall2/5。r07/r08的学习率0.1/0.01关键差别被大量相同文字盖过（43/48），r08被误删；短代码r10被长度误删。r09追加提醒后31/39、r05/r06同义改写1/75导致漏检。原题r15命中，但改写r16和重复广告r21留在候选。所有失败如实保留。

oracle为造样本时手写的意图，不是盲审，也不是从网页总体随机采样；程序检查只能说明这些固定材料按规则产生了这些决定。原始材料全部原创，r14的unknown只模拟来源记录未补齐，实际原创身份另记。

## 实际检查完成

- 19组有针对性行为检查通过：输入hash/严格解码/NFC/缩进/完整行、Jaccard空集与手算、传递组件、真实边/污染、已知group不交叉、稳定重跑/输入重排、oracle不参与生产、明确误删漏检、坏配置/路径/ID/字节、计数与拒覆盖。
- 独立从raw复算全部清理正文、105比较、BFS组件、参照匹配、每条决定、split映射、保存文件与手工算术；foreign cwd输出完全一致。
- 两章5个独立Python块在临时文件/单独进程运行通过；实际输出包含`False/False/True`、解码区间14–15、NFC/NFKC区别与Jaccard1/3。内链及related IDs通过。
- 作者已全文读两章及12题答案，核算集合、连通、分母、空test及许可边界；答案容器计数仅格式核查。

## 来源与未执行范围

复用既有个人Smol全文记录；新增FineWeb固定卡必要正文和官方博客相关章节、ODC-By1.0覆盖范围、PythonUnicode接口。新台账4条均为真实范围的partial，不把下载/目录/摘要或外链当全文。FineWeb原图和完整论文、OLMo一手报告本批未读，不采用其未核图上成绩。

没有第三方大型语料、模型训练/下载、GPU、网络推理API或大规模去重实测。未实现HTML抽取、MinHash分布式索引、通用隐私筛查/法律审核、混合/packing/预训练稳定性；留后续明确任务。源码与案例原创，无复制上游许可文本或代码需要另增通知。

root接手网页公式/导航/移动端/浏览器和共享构建。本批不对外部署，也不把首两章称完整数据工程。
