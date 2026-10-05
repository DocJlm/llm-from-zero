# Lab88：能逐词解释的词法检索

查询“更新次数”怎样找到材料？本实验先让四份完整短文本变成词项、词频与倒排表，逐项算BM25，再把相同检索核心接到Lab87保存的当前允许片段上。没有模型、检索向量或外部服务。

## 运行

在仓库根目录的Python环境中：

```powershell
python -m pip install -r labs/88-lexical-retrieval/requirements.txt
python -X utf8 -B -m unittest discover -s labs/88-lexical-retrieval -p test_retrieval.py -v
python -X utf8 -B labs/88-lexical-retrieval/retrieval.py --out labs/88-lexical-retrieval/results/my-first-run
```

依赖继承Lab87锁定的markdown-it-py4.2.0、mdurl0.1.2与jsonschema4.26.0，只为加载其原查询边界；本实验的词项分析、倒排和评分使用Python标准库。启动核实际版本和15个上游文件的字节身份。无需重新执行Lab87、下载模型或提供密钥。

--out必须是新目录，只接受一次完整参数，不接受--o缩写。输入绑定失败在创建目录前拒绝；运行中失败可能留下诊断文件，但成功report只在全部步骤完成后写入。

## 先看主语料

| ID | 全文 | v1词项 |
|---|---|---|
| D1 | 更新次数 | 更新、次数 |
| D2 | 更新，更新，更新次数 | 更新、更新、更新、次数 |
| D3 | 学习率初值 | 学习率、初值 |
| D4 | 更新说明说明说明 | 更新、说明、说明、说明 |

N=4、平均长度3；更新DF=3、CF=5。查询更新次数的手工预期为D1、D2、D4，D3没有共同词项。程序必须从原文字得到词项，再得出这些统计；expectations.json只由检查代码解释，不给执行入口制造结果。

config.json给完整规则。v1只用六项中文词表做最长前向匹配，未知的U+4E00–U+9FFF汉字回退为单字；ASCII标识符转小写，ASCII数字保留可选小数部分，其余字符作为边界跳过。没有NFC/NFKC、停用词、同义词或模型tokenizer。

学习率与查询学习可能没有共同词项；C++/C#及0.1/-0.1会丢掉区别。21个分析例子保存这些失败边界及码点区间。v2只加更新次数，展示一个词表变化怎样使旧词项和统计失效。它是有明确局限的教学分析器。

## 一份确定的评分约定

自然对数IDF为`log1p((N-df+0.5)/(df+0.5))`；每词乘以`tf*(k1+1)/(tf+k1*(1-b+b*L/avgL))`。主参数k1=1.2、b=0.75，不代表调优结论。

查询词项去重并按码点顺序计算，资料重复计入TF。只枚举至少有一个共同词项的文档；总分用math.fsum累加，按未舍入的(-score, doc_id)排。同文不同ID保留两条结果，同分按ID，top-k不以无命中文档补齐。

N只数当前允许且分析后非空的记录；零词项记录单列excluded_empty，不进入平均长度。身份有效后依次区分no_searchable_documents、empty_query、no_match与ok。分数不是相关概率，词法命中不证明资料支持某个答案。

数学形式采用正值IDF与常见的(k1+1)分子；没有复现Lucene的压缩长度norm、float计算或查询实现，不能据同一公式名称声称逐位兼容。

## 接住Lab87

默认恢复Lab87 reference-v1的S3，核对active.json。S0–S2只用于明确标记的历史阶段对照。按绑定文件SHA校验代码/schema/快照后，调用原Engine.candidates；不调用advance，不重做解析或切片。

查询的index_id/policy_id实际传给Lab87原入口，旧请求仍由它拒绝。Lab88额外检查retrieval_id，绑定actor、profiles、完整分析/评分配置和允许候选的原记录及文字身份。权限在分析、DF与平均长度计算前过滤。teacher-only资料更新时，learner的上游身份可以变化，但可见统计与分数应保持；这些由完整场景明确对照。

每个chunk独立打分，输入为原search_text，保留标题、表头及窗口重叠。词项位置仅在search_text内；真实来源仍由原body/context各自的位置给出。MIRROR与C01曾同文，也不合并它们的来源与访问范围。

快照恢复是固定可信教学数据的适配，并不是任意JSON恢复或认证接口。所有本地原件仍可由有文件权限的人查看。SHA绑定帮助发现字节变化，不能证明能够同时重写文件与清单的写入者可信。

## 在结果中检查什么

- inputs：本次代码/说明/原始fixtures和15个Lab87绑定文件的实际副本；预期仅作为未解释的文件副本保留。
- analysis-results.json：21条原始输入与实际词项、surface和码点位置。
- toy/每个场景：允许集合、词项/位置/TF/长度、N/DF/CF、完整倒排、全部匹配的逐词贡献与top-k。
- lab87/每个阶段和actor：同样的完整视图及结果，附原chunk来源。
- scan-comparison.json：真实倒排与全扫描两条候选枚举路径的结果比较及实际访问计数。两者共享评分函数，因此公式仍由独立手算分数核；访问计数不是速度测试。
- invalid-results.json：42个完整错误输入、实际拒绝码与失败前后当前状态身份。绑定故障只改临时镜像，原Lab87文件保持。
- report.json：版本、实际状态/计数和全部其他文件的长度/SHA。

六组检查覆盖边界、手算、全扫描对照/空态/同分、旧索引与权限、失败状态保持、实现前输入身份和CLI拒绝覆盖。源码审阅额外检查了过大整数参数与显式None替换，避免意外OverflowError或把非法替换当作未传入。

FIXTURES.md与research/application-sparse-fixtures-freeze-v1.json保留实现之前的状态，不改成事后成功记录。测试与正式CLI分开保存；独立审查尚未完成，实验不构成检索质量、模型准确率或全书验收。
