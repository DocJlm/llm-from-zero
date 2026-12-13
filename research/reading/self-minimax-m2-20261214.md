# 18 道题，三个分数分别回答什么？

[MiniMax-M2 第四篇](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/MiniMax-M2/4-MiniMax-M2-EvalScope.md#L224)里有一张工具调用成绩表。六行各有三题，后面接两行汇总。最后两行题数都是 18，分数却是 0.8055 和 0.0806。先保留原表的任务名称，自己当一次记分员。

## 先按题数，再按任务分

假设每题只记对错。每行只有三题，按显示的四位小数都能唯一倒推出通过数。

| 子集 | 通过数 | 本行题数 |
| --- | ---: | ---: |
| simple_python | 3 | 3 |
| simple_java | 1 | 3 |
| simple_javascript | 1 | 3 |
| multiple | 3 | 3 |
| parallel | 3 | 3 |
| parallel_multiple | 2 | 3 |

问“这 18 题一共对多少”，直接加起来得到 13/18，约 72.22%。

第二个问题换了单位。把前三行合成简单调用这一类，三种语言等权，得到 (1 + 1/3 + 1/3) / 3 = 5/9。再把简单调用同后三类等权相加后除以四，得到 29/36，约 80.56%。现在前三行的每一道题只占 1/36，后面每道占 1/12。答得较好的后几类，单题影响变成了前面的三倍。

要对齐表中的末位，还得看中间结果怎么存。下述重算按 [EvalScope 1.2.0](https://pypi.org/project/evalscope/1.2.0/) 发布包里的报告实现。每次构造 Subset 都调用 Python 的 round 保留四位，使用相同的相加顺序和浮点类型。简单调用存成 0.5555，再把它和 1、1、0.6667 合起来，四项平均存成 0.8055。如果保留精确分数到最后，四位显示会是 0.8056。这一位差异可以复查。

第三个问题问这部分在一张更大考卷里贡献了多少。总表按智能体、多轮、非实时、实时、幻觉五项依次给 40、30、10、10、10 的百分比权重。本例只给出了非实时这一项。报告代码先创建各组，空组也有键，分数和题数都是零。总分函数按键是否存在取权重。等到显示时才跳过空组。因此非实时分数乘 0.1，得到浮点数 0.08055000000000001，显示为 0.0806。其他部分没有新题进入分母，题数仍是 18。

报告时可以说“六个子集共 18 题，按表反推通过 13 题，非实时类内按指定方法得 0.8055，该类占总权重 10%”。其余 90% 没有在这张表里接受测试。不能由这个 0.0806 断言模型在完整测试中只能做对约 8% 的题。参见[任务权重和缺失项](../../docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md)。

## 有了算式，还差运行版本

- 教程第 21–22 行写 [EvalScope 1.1.1](https://pypi.org/project/evalscope/1.1.1/) 和 [bfcl-eval 2025.10.27.1](https://pypi.org/project/bfcl-eval/2025.10.27.1/)。前一个 wheel 的 bfcl_adapter.py 第 41–53 行注册的是 v3，要求的评测依赖也不同。检索该包 Python 文件没有找到 bfcl_v4。仅按这里的安装说明，无法从内置适配器对上示例。
- [1.2.0 的发布记录](https://github.com/modelscope/evalscope/releases/tag/v1.2.0)明确加入 v4。查这个版本的 benchmarks/bfcl/v4/bfcl_v4_adapter.py 第 36–69、222–229 行，utils.py 第 337–410 行，以及 report/combinator.py 第 91–184 行、report/report.py 第 25–54 行，可以重建上述表格。bfcl-eval 的 eval_runner_helper.py 第 233–247、309–347、508–519 行也区分未测与测得零分，并给出相应权重。两个包的分组排列次序不同，要按名称配对。
- 这次核对的是算法和公开包。原运行环境、缓存、命令历史和逐题原始输出都没有随表提供。没有证据指明当时一定跑的就是 1.2.0。
- 同文 IQuiz 两行按题数还原为 33/40 和 51/80，合计 84/120。AIME 限定第一个子集且只取五题。LiveCodeBench 的第 154 行末尾缺少 shell 续行符，第 155 行的十题限制无法随上一条命令送出。表列 0/10，缺少逐题记录，不能归因到模型、答案抽取或测试环境中的某一项。

## 另外三篇的交叉核对

[同一目录](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/MiniMax-M2)第一篇引用的 [Transformers 改动](https://github.com/huggingface/transformers/blob/252d02d304eafb90205405e4348814fe94a700d2/src/transformers/models/minimax_m2/modeling_minimax_m2.py#L53-L62)在选专家时给 sigmoid 分数加修正值，混合时从原始分数取值再归一化。若原分数为 0.8、0.6、0.5，第三项加 0.2，选两个就从第一、二项改为第一、三项。后两项参与比较的数改变了相对顺序，混合时仍用 0.8 与 0.5，分别占 8/13 和 5/13。第 117–118 行对训练期抖动使用乘法，触发还有条件。未由此推断训练时修正值的更新方法或消融收益。对照[家族章节](../../docs/zh-cn/models/minimax-m2.md)。

第二篇第 5 行的图名在 v 后用大写 LLM，冻结树里用小写 llm。严格区分大小写时会漏掉图 568。正文没锁 vLLM 版本，不能把相邻文章的命令行参数直接换过去。

第三篇标明 [SGLang 0.5.5](https://pypi.org/project/sglang/0.5.5/)。核 srt/server_args.py，找到 --context-length、--mem-fraction-static、--tp-size 和 --ep-size，未在该包 srt 下的 Python 文件找到 --max-model-len。另查两个解析器中给出的 MiniMax 选项名、模型文件的 TopK 实例和 layers/moe/topk.py 第 604–668 行的带偏置实现。其他设备和融合内核没有逐一测试。

重看图 570 的启动、571 的显存和 573 的八项外部比较。570 里有请求成功的状态码。571 的八个设备各显示 89,049 / 97,887 MiB，进程栏各 89,038 MiB，利用率当时为零。静态占用无法给出峰值或并发容量。573 的八个图中没有上面那张 BFCL 子集表，不能把前者当成后者的复测。

## 范围和材料

[逐图补记](self-minimax-m2-20261214.jsonl)仅新增三项。三张旧图另定位。四篇正文沿用先前阅读状态。使用[关联和复算脚本](self-minimax-m2-20261214.py)从根目录读取固定树及本地 `.references/self-minimax-m2-20261214/`，在[清单](../manifests/self-minimax-m2-20261214.json)保存包版本、SHA-256、变更文件 Git 对象及中间值。清单中的四份 wheel 按原文件名保存，相应 PyPI 元数据以包名、连字符、版本和 .json 组成文件名。下载的 wheel 只读源文件和注册信息，未安装、执行或启动服务。上游 self-llm 清单报告 Apache-2.0，软件包许可按各自元数据，标识与第三方图仍各归权利方，未收入教材资源。
