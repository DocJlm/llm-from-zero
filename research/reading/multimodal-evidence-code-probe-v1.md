# 1607评分源码与24个限定CPU探针

2026-10-16。作者静态阅读及机制执行，不是独立审阅、COCO复现或模型评测。来源快照只留`.references/`；manifest与ledger分开记录下载和实际阅读。

## 源码范围

| 固定仓库 | 文件与实际阅读 | 采用观察 |
|---|---|---|
| [RUCAIBox/POPE@08d957b9](https://github.com/RUCAIBox/POPE/tree/08d957b917e5a378a2f99d35b6293c536a66298b) | README1–109、LICENSE1–21 | 文本/代码块完整读；README引用的独立PNG未另读。README要求答案与问题同序，没有ID连接保证；MIT版权2024 Yifan Li |
| 同上 | evaluate.py1–62 | 首句截取、删逗号、按空格分词；No/no/not才判no，其余默认yes；zip截短，标签非no都当yes；分母没有零保护 |
| 同上 | main.py1–64 | 实际过滤是对象数>=3，与论文“more than3”不同；随机抽图未设置seed；路径和输出行为只是当前快照，不证明论文实际执行commit |
| 同上 | utils.py1–155 | 正例取对象列表前sample_num个；流行负例来自已抽图的对象统计；对抗负例按当前一个正例的共现表取候选，不是对全图所有对象汇总打分；缺足够负例可陷入循环，未执行此路径 |
| [LisaAnne/Hallucination@6e4d33c4](https://github.com/LisaAnne/Hallucination/tree/6e4d33c4bedf6dfcd24c61bf527f40714717be47) | README1–72、utils/chair.py1–321 | 全文静态读；未运行Python2程序、NLTK/pattern依赖或COCO数据 |

POPE requirements70行只下载、未读、未安装。未读SEEM内部、未下载COCO标签/图片/作者预测。CHAIR README写BSD2-Clause，但所查固定树没有独立LICENSE文件；本书不复制该源码，不把README声明补成不存在的许可文本。

CHAIR的caption_to_words将大小写和单复数归一、按同义词表筛选对象；没有一般否定/条件/引用语境解析。compute_chair累加每次对象提及，整体i按总提及数归约，整体s按caption条目计；某条没有匹配对象时局部i写0，全部都没有对象时整体除零仍可能发生。这里是静态路径观察，未宣称已运行复现。CLI定义annotation_path却读args.coco_path也存在静态不一致，不为本章扩做历史仓库兼容移植。

## 事前输入与运行合同

先写`research/evidence-pope-probe-v1/author-cases.json`，工具块79bda2确认SHA256 `b458b641f93fb866d070011def442405a7238fecaf8f88edd17ba4f6a05cd49e`；再写probe.py。作者预期区分“老实现实际将怎样处理”和“本章任务应如何解释”，不将重现缺陷记为正确的产品行为。

probe绑定evaluate.py和utils.py的完整SHA。12个解析例执行原AST中的回答解析for循环；9个评估例执行原evaluate.py全部逻辑，只把两个空输入路径赋值替换为本探针JSONL路径；3个题目例执行原create_question函数。原文件不改、无上游网络请求、无模型、无图像/SEEM执行。MIT通知留在UPSTREAM_LICENSE。results存在则拒绝覆盖；运行不自动另选目录。

58678b实际exit0，24/24符合事前“老实现行为”预期。报告6704B，SHA256 `66ce8789bc818588ff9e7ba8ae9fcb68b1c0eb5c30684684813bb6550f1b8c95`。2d1140读取关键逐项结果；不把24通过称为上游评分可靠。

## 观察与本章需要改变的合同

- `No.`为no，但`NO.`、`No!`、`No\tobject.`为yes；空串和“I cannot determine.”同样为yes。`Yes, not a dog but a cat.`在问猫时会被记成no；复杂语境不是简单否定词命中可判断。Lab103将使用预先规定的有限回答语法；其他表达保留manual_review/invalid，不能自动塞进yes/no。
- M02注册3问、只给前2条正确回答，老实现acc=1，剩余一条消失。Lab103以完整注册集连接缺失，分别报告全注册成功率、可解析回答覆盖率和条件二分类指标。
- M03注册2问、给3个预测，混淆矩阵仍只看前2条，而Yes比例却看全部3条，得到2/3。多余ID或重复ID应拒绝；不能把不同总体的指标放成同一个结果。
- M04问题ID互换，老实现按顺序仍得到acc=1；按ID连接本应两条都错。输入必须绑定run/condition/item_id与完整问题身份；排序变化不应改变连接关系。
- M05全答no、M06空预测、M07无金标正类、M08全反，各在不同除法位置产生ZeroDivisionError。本章混淆计数必须始终可读，零分母指标为null并附reason；有效但无真阳性的F1用计数公式可明确为0。
- M09把金标maybe视为yes并获满分。本章金标状态必须严格枚举，并区分数据合同错误与模型回答错误。
- C01原模板对apple生成`Is there an apple in the imange?`；C03把Can变为Cann，来自全字符串替换a为an。模板版本和最终问题必须逐字保存，不能只记录模板别名。该拼写问题未用于声称论文分数失效。

附带算术：正负均衡全答yes时accuracy0.5、precision0.5、recall1、F1=2/3；POPE表5打印P/R推得87.7654而打印F1=89.29，原表数值不改。不做任何模型性能推断。

## 不扩张本次审查

未运行随机采样循环、SEEM、真实模型、COCO评价或上游安装脚本；未修上游仓库、提交issue或向作者发消息。Lab103将实现自己的明确数据/评分合同，研究目的不是接管两份历史项目。现有Lab102冻结输入、36/312/22/55结果保持原样。
