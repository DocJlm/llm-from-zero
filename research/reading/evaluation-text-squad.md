# SQuAD 1.1评分器：有限源码阅读

2026-09-21。状态：采用范围已读完。官方历史链接已定位；该CodaLab原件本轮无法获取，实际全文阅读的是Ai2官方BiDAF项目保存的固定副本。root已接受这个有说明的来源边界。本轮不运行脚本、不导入函数、不下载评测数据、不安装依赖；以下分支结果来自源码阅读与纸面推导。

## 1．从哪里找

从[项目官网](https://rajpurkar.github.io/SQuAD-explorer/)进入，当前首页展示SQuAD2.0，另有1.1探索入口。点击官网的GitHub链接得到作者仓库[rajpurkar/SQuAD-explorer](https://github.com/rajpurkar/SQuAD-explorer)。仓库README说明网站由`gh-pages`分支托管；下一步沿该分支实际目录定位1.1脚本，不使用当前根目录的`evaluate-v2.0.py`代替。

当前`gh-pages`提交为`e0c66cfec263165fb3c15cb76a22175e371b71d7`，`master`为`eee5fdbf62f8613a7812b03419e6b29617b74fd1`。实际读取网站分支根目录与dataset目录的条目，没有在那里找到1.1脚本；没有下载目录里的数据。

经作者仓库历史记录，固定到2017-10-25的提交`1e91a3501a63bd7412bd34548365c15d2d016b51`。实际读取其`views/index.pug`第1–119行，其中[第86–96行](https://github.com/rajpurkar/SQuAD-explorer/blob/1e91a3501a63bd7412bd34548365c15d2d016b51/views/index.pug#L86-L96)给出1.1运行接口及[官方脚本CodaLab地址](https://worksheets.codalab.org/rest/bundles/0xbcd57bee090b421c982906709c8c27e1/contents/blob/)。该文件Git blob为`9fb55c430659ad211992c6fb1c4fdf677d320662`，本地5850字节、SHA256 `b514342122b96bad50baf49822b07a7de4af1973ef3f77fca9e531330b336be9`。

CodaLab的bundle id是`0xbcd57bee090b421c982906709c8c27e1`，不是Git提交。IWR下载报TLS帧错误，web工具不可访问，独立curl连接8秒超时；没有取得原件，因而**没有原件字节／SHA，也没有完成原件与副本的字节同一性比对**。不继续扩找更多镜像。

Ai2官方项目的[固定README第55–57、72–79行](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/README.md#L55-L79)明确说明它把官方评分器复制在`squad`目录，并提醒自身训练时显示的指标不等于这个评分器。本次据此使用该副本，不能把副本的提交号写成CodaLab原件的提交号。

| 实际阅读的评分副本 | 固定身份 |
| --- | --- |
| 仓库／提交 | `allenai/bi-att-flow@49004549e9a88b78c359b31481afa7792dbb3f4a`，提交日期2018-01-25 |
| 文件 | [squad/evaluate-v1.1.py](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py) |
| 原始下载地址 | [固定raw文件](https://raw.githubusercontent.com/allenai/bi-att-flow/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py) |
| Git blob | `0137fbca04cf93b3dbb5744832d25723420a4861` |
| 本地字节／行 | 3419字节／94行，原始下载字节未改写 |
| SHA256 | `f5a673dbbd173e29e9ea38f1b2091d883583b77b3a4c17144b223fb0f2f9bd09` |
| 缓存 | `.references/evaluation-text/squad/bidaf-evaluate-v1.1.py` |

## 2．完整阅读了哪些函数

评分副本第1–94行全部实读，不是只看签名、README或搜索摘要。边界如下：

| 范围 | 完整单元 | 实际要点 |
| --- | --- | --- |
| 1–8 | 说明及导入 | 使用Counter、string、re、argparse、json、sys；没有模型推理或外部评分包 |
| 11–26 | `normalize_answer`及4个内嵌函数 | 小写、删标点字符、去英文冠词、折叠空白的顺序固定 |
| 29–39 | `f1_score` | 规范化后按空白分词；Counter交集；零重叠提前返回 |
| 42–43 | `exact_match_score` | 比较规范化后的完整字符串，返回布尔值 |
| 46–51 | `metric_max_over_ground_truths` | 逐参考完整算某个指标，再取max；不输出参考id |
| 54–75 | `evaluate` | 遍历全部qa；缺失预测仍计总题数；EM／F1分别加总，最后百分制平均 |
| 78–94 | CLI主入口 | 两个JSON文件；版本不符只打印提醒；取`data`及预测映射后输出两个总体指标 |

辅助阅读为官网开头版本说明和链接、作者仓库README托管说明、历史页面1–119行、BiDAF README上述有限段落。没有通读两仓库、两套数据、榜单或SQuAD原论文；2.0脚本没有下载或读取。

## 3．“exact”比较的是哪一份字符串

第26行从里向外执行：`lower`→`remove_punc`→`remove_articles`→`white_space_fix`。不能按内嵌函数在文件里出现的先后顺序理解执行顺序。

- `lower`调用字符串的`lower()`，不是`casefold()`。
- `remove_punc`逐字符删除`string.punctuation`中的成员，删除后**不插入空格**。[Python 3.12官方常量说明](https://docs.python.org/3.12/library/string.html#string.punctuation)将它定义为一组ASCII标点；本次只核这个定义，不扩读完整运行时。它不是“所有Unicode标点”。
- `remove_articles`以`\b(a|an|the)\b`匹配并替换为空格。这是该英文任务采用的特定规则，不是中文停用词规则。
- `white_space_fix`用无分隔符的`split()`再以单个空格`join()`；去掉外围空白并折叠内部空白序列，不是仅调用strip。

纸面例：`The U.S. Navy`经过这条链变为`us navy`；`red-blue`则变为`redblue`，不是两个词。类似地，ASCII负号会被删除，所以不能把它直接搬去判带符号数值。中文句号`。`不在上述ASCII常量里，不能声称被同一步清除。

源码没有NFC／NFKC、单位换算或同义改写。名称`exact_match_score`也不等于本书先前的raw-string EM：它先做这些规范化，再比较整个结果。输出变换后的字符串相同，只证明这条规则把两边归在一起，不独立证明任务语义正确。

## 4．F1保留重复次数，但不知道中文应该如何切词

第30–31行先执行同一个规范化函数，再调用空白切分。它没有接入模型tokenizer，也没有中文分词器。一个无空格的中文串可能成为一个完整词元；不能把此处token F1自动解读成逐汉字或逐模型token的F1。

第32行用Counter交集，对每个词元保留两边出现次数的较小者。令重叠次数为m、预测长度为p、参考长度为g。m大于0时，代码依次计算precision=m/p、recall=m/g及调和平均；可以纸面化简为`2m/(p+g)`。m=0时第34–35行直接返回0，不进入后面除法。

例如预测词元`[red, red, blue]`、参考`[red, blue]`，重叠是2而非3；P=2/3、R=1、F1=4/5。预测里再多写一个red，不会给它第二个参考匹配位置。顺序没有进入Counter，所以词袋一样但词序改变可仍得1；这不是序列比较，更不是意思判断。

函数只返回F1标量，不返回P、R、重叠计数或token数组。若本书报告需要这些中间量，应由自己的实现明确保存，不能声称上游接口已经给出。

## 5．多参考是先分别算完，再挑一个最大分

第46–51行对每一份完整参考调用一次传入的`metric_fn`，将标量结果放进列表，最后取max。`evaluate`第67–70行分别以EM和F1调用它；**不是将参考拼接，也不是先对P与R分别取最大值，再合成F1**。副本没有返回最大值来自哪一份参考，也没有约定对外输出平局参考id。

一个纸面反例足以说明为什么不能混拼P／R。预测仍为`[red, red, blue]`：

| 参考 | m | P | R | 完整F1 |
| --- | ---: | ---: | ---: | ---: |
| `[red]` | 1 | 1/3 | 1 | 1/2 |
| `[red, red, blue, green, yellow, black]` | 3 | 1 | 1/2 | 2/3 |

这份副本返回F1最大值2/3。如果从第二份拿P=1，从第一份拿R=1，会虚构出F1=1；没有任何一份参考支持这个分数。

最后是**先每题取该指标的参考最大值，再按题数平均，乘100**，不是在整个数据集先拼词元、先平均P／R或按答案长度加权。重复参考不会增加max；不同题的参考数也不会直接改变该题在最终平均中的权重。EM与F1是两个独立总体值；不要从接口臆造共同获胜参考。

## 6．空、缺失与坏输入并不是一种状态

以下是对固定源码路径的静态结论，不是本轮执行结果。

| 输入条件 | 固定副本的行为 | 原因／范围 |
| --- | --- | --- |
| 预测与某参考规范化后都为空 | 对该参考EM为true、F1为0 | EM比较两个空串；F1没有空空为1的特例，m=0先返回 |
| 一边规范化后为空、另一边非空 | EM为false、F1为0 | 不会在F1分支计算0/0 |
| 预测为`"the"`、参考为`""` | 与第一行相同 | 冠词规则可将非空原文变为空；这是代码派生例，不是官方数据样本 |
| 该qa的id完全不在预测映射中 | total已加1，stderr提示，两个累计分数均不增加 | 仍留在最终题数分母；没有用空串代替，也不进一步读取该qa的answers |
| qa有预测，但`answers=[]` | 第一次max空列表就失败，不能产出正常总体报告 | 不自动变成一个空参考，也不按0继续 |
| qa有预测，`answers=[{"text":""}]` | 这是一份实际的空字符串参考，按普通字符串路径处理 | 与空参考列表不同；多参考中若有别的参考，则各自评分后max |
| 数据集没有任何qa | 最后除以total=0会失败 | 没有空数据集返回0的分支 |
| 预测映射中还有数据集不存在的id | 不进入遍历，不计分、不增加total | 遍历驱动来自dataset，不来自预测文件 |
| 数据中重复qa id | 每次出现均令total加1、重复使用同一个预测 | 没有去重或唯一性检查，不把坏数据假定为正常基准 |
| 缺键、null／非字符串预测、坏JSON | 没有统一逐项异常捕获或状态报告；错误可能中止处理 | 不能宣称它会把所有畸形输入安全转成0 |

其正常输入预期是：顶层数据对象有`version`及`data`；data中的article含paragraphs，paragraph含qas，每个qa有id与answers，答案对象含text；预测文件以qa id映射到答案字符串。源码只实际使用答案text，不读取答案位置、题干或段落内容来确认语义或检查预测是否真是原文跨度。

第87–90行检查版本字符串，但只打印提醒，随后继续取data并评分；**“传错版本会被拒绝”是错误描述**。运行时Python／Unicode数据库、输入编码等也没有由这个文件锁定；本轮不推断官方当年的完整运行环境。

## 7．1.1与2.0、本书协议分别放在哪里

官网明确1.1是旧版本，2.0增加需要识别没有答案的问题。本次没有读2.0评分实现，因此不写它的阈值、概率输入、空答案得分或聚合细节。1.1副本里没有无答案概率或阈值接口，不能把它的“双方空时F1为0”推广成2.0规则，也不能把它当作本书所有未知状态的模板。

本书拟定的8条人工记录采用显式词元数组与各任务选定的identity／strip／NFC；会保留missing的null与详细中间量。它与此副本的空白分词、去英文冠词、删ASCII标点、缺预测计0策略并不相同。两者都可叫一个任务下的EM／F1，但不能因此宣称分数兼容。新Lab的缺失状态选择依据本书任务合同，不能冒称为上游原样实现。

教材可用的五个纠偏点：

1. SQuAD式EM要说清是否规范化，不能直接写成原始字符串完全相等。
2. 词元F1要列切分与重复计数，不能只给一个公式名称。
3. 多参考的max发生在完整指标上；混用两份参考的P和R会制造不存在的高分。
4. 空预测、空字符串参考、没有参考、没有预测记录有不同控制流；不要全部塞进`""`。
5. 一个标准基准的规则是特定任务协议；不能用去符号、去冠词的便利替代中文、数学、代码的语义要求。

## 8．精确出处与检查边界

- 规范化与EM：[固定副本11–26、42–43行](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py#L11-L43)。
- 词元重复、零重叠与F1：[29–39行](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py#L29-L39)。
- 多参考与逐题汇总：[46–75行](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py#L46-L75)。
- JSON入口与版本提醒：[78–94行](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py#L78-L94)。

本次实际检查是文件获取、字节／Git blob身份核对、94行全文阅读及手工控制流分析。未运行、导入或改写评分副本；未请求数据集、预测文件、模型或CodaLab任务；没有把纸面例写成实测成绩。辅助Python文档只读`string.punctuation`定义，未做运行时兼容审计。CodaLab原件不可获取与匿名API限流等事件保存在台账，原始缓存不提交。已完成这一有限源读，原件同一性边界保留。
