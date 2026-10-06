# Lab89：能回到原文的检索向量

[返回课程：词面没对上时，怎样找意思相近的原文](../../docs/zh-cn/course/15-applications/retrieval-vectors.md) · [实验入口](retrieval.py)

先冻结原文与人工支持关系，再用固定小编码器得到真实向量，查看它怎样给允许资料排序。本实验不训练模型、不调用API、不租GPU；几何手算、模型分数与资料支持关系分别保存。

## 准备与运行

BGE-small-zh-v1.5固定revision7999e1d3359715c523056ef9478215996d62a620，模型卡许可MIT，[来源与固定文件](https://huggingface.co/BAAI/bge-small-zh-v1.5/tree/7999e1d3359715c523056ef9478215996d62a620)。权重不随Git提供；prepare_model.py仅用Python标准库，从此revision下载config.json规定的六份文件，逐一核大小和SHA。已有正确文件直接复用，已有不符文件会报错并保留，不静默覆盖；无需先运行论文采集脚本。

当前锁定运行路线为Windows x64、CPython3.13，使用独立环境：

```powershell
python -m venv .venv-dense
.\.venv-dense\Scripts\python.exe -X utf8 -B labs/89-retrieval-vectors/prepare_model.py
.\.venv-dense\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r labs/89-retrieval-vectors/requirements-win-cpu.lock.txt
.\.venv-dense\Scripts\python.exe -X utf8 -B -m unittest discover -s labs/89-retrieval-vectors -p test_retrieval.py -v
.\.venv-dense\Scripts\python.exe -X utf8 -B labs/89-retrieval-vectors/retrieval.py --out labs/89-retrieval-vectors/results/my-first-run
```

已经准备过环境时直接使用，不需每次重建。测试中的真实模型前向会花时间；可设置LAB89_TEST_REPORT为一个新JSON路径保存单条/批量对照的完整向量。其他系统需要另建并验证依赖锁，不能把此Windows wheel文件当跨平台安装方案。

模型文件合计约96.4MB，另需下载Python依赖，文件大小不等于运行峰值内存。prepare_model.py可再次运行以核对已有文件；加--check-only则只做离线检查。损坏文件报错后，应先确认配置与路径，再由读者自行移开该文件后重试；脚本不会替换它。成功下载的其他文件可继续复用。

--out必须是新目录，参数不接受缩写或重复。绑定失败发生在创建输出前；运行中失败保留failure.json且没有成功report，不删除旧结果重试。

## 具体算什么

14份原创教学资料围绕甲/乙/丙组记录，包含已完成8次、80次计划、不同实验组、未记录次数、仅等待8分钟等区别；另有教师可见副本、空白、NUL、字面PAD/MASK与长尾截断。queries.json的人工支持关系不是模型排名目标，执行入口不读取这些标签来制造分数。

主profile保留原始大小写，query加固定中文检索指令，资料不加；最大512含特殊token与前缀，right padding/truncation。固定CPU float32/eager，2线程/batch4，最后层CLS后归一。查询无前缀、lowercase、masked-mean作为单因素对照，各有独立space_id；mean包括所有mask有效位置，不声称它是另一个专门训练的mean模型。

资料先经过当前actor允许集合再编码。空白和规范化后无内容的资料排除，但仍在view身份中；问题先判原文空白，防止前缀伪装成有内容的问题。原文的字面PAD可有attention_mask=1，必须使用tokenizer给出的mask。

对所有有效允许资料精确计算点积：保存float32向量后转Python float，由math.fsum累加，并以NumPy float64矩阵乘法交叉检查。按(-score,doc_id)稳定排序，返回min(k,N)，没有质量阈值。无关问题也可能得到top-k，不能因此声称资料支持答案。

同文不同来源保留各自原件与访问规则，可以共享一份相同编码结果。模型/词表/输入规则/pooling/归一/dtype/版本及执行配置构成space身份，actor/索引/权限/允许候选构成view身份；同维不允许任意混用。

## 与Lab87的关系

默认S3当前快照；S0–S2明确是历史重放。恢复固定可信快照后实际调用Lab87原Engine.candidates，不advance、不重解析或切片。24个绑定包含原源码、schema、快照和9份原件；运行前后检查字节未变。

保留body/context的原来源。主profile的token offset映到search_text拼装片段，人工分隔符标synthetic；原文规范化只用于核码点与原字节坐标，不重建索引。lowercase对照若改了文字，则明确不直接投射原件offset。这个本地教学流程没有提供登录认证或磁盘文件保密。

## 产物

- inputs：冻结输入与实际源码/说明副本，期待文件仅复制，不用于制造向量或排名。
- tokenizer-results：19个原始分词例子（含明确展开的长文本），保留模板、未知词、字面特殊符号与截断区别。
- encodings：每条真实编码输入、token轨迹、原始/归一向量、范数与实际batch信息；空输入没有伪造向量。
- views：允许集合、来源与可验证的token到原件映射。
- toy、lab87：24+12个实际请求的完整分数、排名和精确矩阵对照。旧Lab88请求只继承actor/query/index/policy/k，词法评分和retrieval_id不参与本实验。
- invalid-results：40个完整错误输入及实际错误，拒绝前后状态一致。
- report：实际加载信息、运行版本、CPU前向计数与耗时、全部其他产物SHA。耗时只描述这次运行，不是跨硬件性能承诺；峰值内存未测时不报告。

单卡/多卡扩展设计见research/reading/application-dense-lab-design.md；本实验的通过只证明这些限定实现检查，不代表dense总优于BM25、问答正确、独立审校完成或全书验收。
