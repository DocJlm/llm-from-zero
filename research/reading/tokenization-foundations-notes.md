# 501–502 / Lab20：实际来源、设计与验证

日期：2026-09-19。范围只含第五编前两篇完整草稿、Lab20 与本记录组；未修改已冻结课程、共享配置、导航或依赖，未运行全站构建。两篇按根代理指定先放 `research/reading/tokenization-foundations-drafts/`，正式 docs 路径待统一移动窗口。

## 实际阅读与版本

下列阅读范围逐项实际读取，不继承他人“已读”结论，也不将下载、摘要或哈希核对当作正文通读。

| 一手来源 | 本轮实际范围 | 采用与保留边界 |
|---|---|---|
| Python 3.12 Unicode HOWTO，https://docs.python.org/3.12/howto/unicode.html | 工具返回的正文 L9–244：定义、编码、str、encode/decode、字面量、属性、比较与规范化；随后正则开头 L245–252 也实际返回。未把 L253–380 算已读 | Python 字符串、字节与规范化对应；没有沿用 HOWTO 中“UTF-8可编码任意码点”的宽泛表述，正文明确标量值与孤立代理区间 |
| Python 3.12 unicodedata，https://docs.python.org/3.12/library/unicodedata.html | 全部 API 正文 L1–107，含 name、category、combining、normalize、is_normalized、unidata_version 与例子；没有继续打开列出的外部数据文件 | 网页当时为3.12.14文档，声明UCD15.0.0；实际代码用3.12.10，直接打印也为15.0.0。不能把运行版本写成3.12.14 |
| Unicode UAX29 revision41，https://www.unicode.org/reports/tr29/tr29-41.html | `3 的用户感知字符、扩展/旧版、显示与字形差别；表1a部分返回、表1b/1c与`3.1开头；`3.1.1全部GB1–GB999，相关属性表L237–322完整返回并读过；`4开头L359–405也返回。未读整份词/句边界与实现说明 | Unicode15.0.0固定版；本章不实现完整字素簇算法。组合重音、ZWJ emoji、旗帜、CRLF只是按规则人工核对的固定例子 |
| Unicode UAX15 revision53，https://www.unicode.org/reports/tr15/tr15-53.html | 通过标准库HTTPS取回并提取文本，完整读标题版本、`1.1规范/兼容等价与`1.2四种形式；`1.3读到分解、组合类重排与重组导语，末段截断，不记`1.3全文 | Unicode15.0.0，2022-08-17。注意NFKC/NFKD可能抹掉有意义的区别，NFC也不保证原码点可恢复。网页工具两次报内部错误，未把报错视为已读；后续原站取回成功 |
| Sennrich等 ACL2016，P16-1162，https://aclanthology.org/P16-1162.pdf | 完整读`3.2、Algorithm1、Figure1与脚注，PDF第3–4页（印刷1717–1718）；看完整第4页图像确认算法与图。阅读工具亦返回`3.2前任务权衡段L174–203与`4开头，但未读完整评测 | 采用相邻频次合并和规则重放思想。2016方法以字符/字符片段与词边界为基础，本实验明确改为全256字节且可跨空格、不跨文档。没有阅读全文其他实验/附录，也未读Gage1994原压缩文章 |
| Kudo ACL2018，P18-1007，https://aclanthology.org/P18-1007.pdf | `3.1与`3.2完整（L185–291），看PDF第3页公式与训练步骤原图；`3.3开头L292–309、工具附带`5.1–5.4局部也返回，但本章不引用实验成绩、不计这些小节全文 | 明确Unigram对子词切分使用概率乘积，候选词表概率估计/剪枝与BPE逐次合并不同；没有实现EM/Viterbi或采样 |
| Kudo/Richardson EMNLP2018，D18-2012，https://aclanthology.org/D18-2012.pdf | `2与`3.1–3.5完整，含PDF第3页规范化脚注3；工具同时返回导语L48–66、`3.6代码及相邻段，未读完整评测；本轮未打开其页图 | SentencePiece是工具、支持BPE与Unigram；还原目标是规范化文本。特别保留当时NFKC实现缺少完整CCC重排的脚注，未把工具名称当成当前任意版本行为 |

另实际读本地 CPython3.12.10 的 `encodings.utf_8.IncrementalDecoder` 整个类、`codecs.BufferedIncrementalDecoder` 整个类与 `IncrementalDecoder.decode` docstring。关注保留未消费字节、final参数传递和reset；没有把这当作底层C UTF-8解码器全文审查。跨块边界的实际行为另由代码检查。

版本摘要（原站取回字节，仅供核对；没有将上游资料复制进待发布正文）：

| 来源 | SHA256 |
|---|---|
| UAX29 revision41 HTML | 11c4f0a61ae1a2dccfc8c703160f813948591c916ccf345d731857f3707cb1e0 |
| UAX15 revision53 HTML | 0ed23fb393dc79dbb31dc3056f93c5b5da3d3e2ed4f490759fc4abeacbdcc214 |
| P16-1162 PDF | ebf5b38456ca47ca5e8dc194e9df50ba6dda5fa5a841c8b6de18741774ecd9ce |
| P18-1007 PDF | 865dc7461d2e3980c29270ad903637c660e1ee2146d93d23cdef17fedb4db633 |
| D18-2012 PDF | cf056aa0380bfe6b483e46b21585cf9e90fb40485ace1d8793f0f1ebad7c9924 |
| Python3.12 unicodedata网页快照 | 10712f3702af5609b1e01b62e4ebb3ea0cb4e94b22bb1c169e243b56a1d4270c |
| Python3.12 Unicode HOWTO网页快照 | 9c9b4134560f8842da3d1d82bb5b9b1624d12c57f15bffdee86e9d1c17935bf7 |
| 运行库codecs.py | 000cf1d683c677ed3de6d8e284376f81def4b91f93d68ee41bdf07c4e04cea77 |
| 运行库encodings/utf_8.py | 9c54c7db8ce0722ca4ddb5f45d4e170357e37991afb3fcdc091721bf6c09257e |

Python网页的minor系列URL可后续更新，故同时给查验日期/显示版本及快照哈希；实验依赖仍固定3.12.10。Unicode和论文使用固定修订/会议版本，未声称它们是2026最新Unicode。PDF视觉核查采用已有PDF skill，在系统临时目录渲染对应两页；主实验环境没有安装PDF包，也未修改共享环境。

## 原创设计与知识依赖

501承接413设备与205 UTF-8文件基础，补足文本表示本身：码点/字节/字素簇/token不是四个名字描述同一单位；严格解码、增量缓冲与规范化分开。全部例子有明确预期数值。字素簇采用UAX29扩展规则的固定案例，不用“相邻组合符”简化算法冒充Unicode完整实现。

502统一用同一个字节级BPE贯穿手算和实验，没有另造字符级算法后再偷偷替换。训练文本为项目原创跟读/识别短片段 `AI AI`、`AI A`、`我学AI`；验证 `学AI🙂`；测试 `AI\n新课`。不是论文示例，不是已有模型真实训练数据，不作语言能力评价。

规则：全部256个基础字节ID；EOS256由API显式追加；新片段257起；不规范化、不预切词、可跨空格、不跨文档；最高频后以最小ID对解同频；统计重叠相邻位置，替换不重叠；规则按rank保存，编码新文本不重学。两轮为(65,73)频次4及(257,32)频次2，训练长度17→13→11，含EOS词表大小259。

特殊符号拼写不自动解释；解码只在显式声明时去掉唯一末尾EOS。基本字节覆盖合法UTF-8文本，但任意生成编号串可能非法UTF-8，严格拒绝而不伪造替换后的“无损结果”。没有实现对话模板、Embedding、目标错位、Unigram或真实模型词表。

## 实际输出与独立检查

正式运行：

```text
.venv/Scripts/python.exe -B -X utf8 labs/20-text-tokenization/text_tokenization.py --output research/reading/tokenization-foundations-run-20260919
.venv/Scripts/python.exe -B -X utf8 research/reading/tokenization-foundations-verify.py
```

正式输出位于 `tokenization-foundations-run-20260919`，其中有 `report.json` 与 `tokenizer.json`。正式程序默认不写文件；指定目录必须不存在，保存拒覆盖。全流程标准库，实际运行无需网络。

验证器不导入Lab程序来复算报告：独立重新计数/排序，使用固定宽度字符串替换复算两轮结果；编码则按“当前可合并对的最早rank、最左位置”逐次替换，和Lab的按规则逐轮扫描是不同实现。检查两轮全部候选计数、前后序列、实际替换次数、五条编码/解码、数据/代码摘要、七个Unicode固定例与六个规范化例。

结果：20项行为检查通过、正文7个Python块各自启动独立临时进程通过。README的保存加载代码也实际运行，仅将读入路径改为此次正式输出；其余代码原样执行。随机构造测试固定seed31，15份训练语料、每份4条训练+5条新文本，共135条编码与独立优先级实现比较，均精确一致并可往返。不是性能或语言任务基准。

`tokenization-foundations-validation.json` 保留实际输出。正文12题已作者逐题读算；脚本只检查12个答案容器结构，不证明解答正确。已核算的重点：中A🙂为3码点/8字节、e+重音切片、增量补字节、NFC信息合并、NFKC上标变化；BPE17→13→11/+3EOS=14、同频abac选ab、aaaa频次3但替换2、规则顺序abc反例、测试选规则的泄漏边界。

剩余根代理独立内容审读、移入docs、全站与移动端/图检查。两篇草稿和Lab可独立审阅，不把尚未移入的草稿算作网站已发布章节。

### 后续根代理验收

上述为交接时状态。根代理已全文核读两章、12题、Lab主代码/检查/README/环境/数据及验证器，移入docs并重跑独立复算、7正文块、README例和20检查，均通过；正式report不变。修README末段排版。65页构建及手机/深色/搜索/下一节/答案检查完成，详见../mimo-v2-and-tokenization-browser-review.md。这里的完成仅指这两章与Lab20，不表示全部第五编完成或已经公开发布。
