# 四份候选能帮上什么忙

四个人交来四份译文，并不表示正确答案一定在其中。原文说“不得续期”，四份候选都写成“可以续期”时，多数票反而会巩固错误。这个分支把原文和四份候选一起交给一个真正的神经模型，分别观察单候选、简单选择和学习融合；它不会查真值挑一份最好答案。

当前四种比较均为0/16严格联合通过：单个SFT候选、合同规则选择、F接神经候选、同一个F接人工扰动候选。F只训练12步，提供候选的四个模型也都只有12步诊断；这没有证明融合收益或纠错能力。

## 候选从哪里来

固定顺序是教师、SFT、Doff、Don，每个输入各生成一份，预算均最多127个新token。生产器只读取输入与冻结模型；训练、验证、测试、OOD分别生成，F训练入口严格要求候选身份集合等于训练输入集合。语义真值文件不会进入候选生产或规则选择。

候选文件保留原始文本、完成/长度耗尽/错误状态、生成token数和模型校验值。F读取四份原始文本，因此也可能看到没生成EOS的残缺候选，并尝试重新生成完整译文。规则选择只接受非空且完整结束的候选。两者的使用方式不同，报告保留这个区别。

人工扰动从已有神经候选派生，另存`synthetic-candidates.jsonl`。四个位置分别尝试删否定、改匹配到的数字、加变量、加解释前缀；匹配不到的修改记录`changed: false`，不能冒称已经植入该类语义错误。没有用验证/测试参考译文制作正确候选，也没有额外神经生成。当前只训练一个接神经候选的F；人工扰动是对同一F改变输入的评估，不是另一份训练成果。

这批弱模型输出中，删否定40次均未匹配，改数字仅1/40次实际改变；加变量和加解释各40次改变。它没有形成覆盖全部语义错误类型的融合测试集，不能用扰动组名称代替实际覆盖情况。

## 规则选择看得见什么

规则只检查输入已经明确给出的要求：JSON结构、占位符多重集、术语字符串、数字、编号。先排除未完整结束的候选，再按这些检查的通过数选择，平局取固定靠前位置；没有合适候选就留空。

手写对照中，“会员可以在8小时内续期通行证R01”与原文相反，却能通过上述检查。规则因此可能优先选错。这证明这些检查不能替代语义判断，不说明模型生成了这条手写错句。

数字与编号提取还须处理中文相邻字符。英文单词边界会漏掉`8小时`或`证R01`；当前规则明确排除ASCII编号字符，而不把汉字当作数字边界的障碍。旧候选生成源码快照保留，生成函数未改变；这次修正没有重写已记录的候选。

## F究竟读了什么

输入先是原始翻译提示，后面依次追加四段编号文本，例如`1:`、`2:`。样本ID、来源名称、人工修改说明和任何评分都不进入网络。四个位置固定对应提供者，网络仍可从位置学到差别，不能据此声称提供者身份完全盲化。

实测神经候选输入最长531片段，人工扰动最长536；原192上限不足。F把上限扩为2048，超长直接拒绝，不静默截断。词表保持仅由原训练材料建立：神经候选在训练/验证/测试/OOD输入中分别出现30/107/17/117个未知片段；人工扰动分别54/119/29/129个。没有用测试材料补词。

F继承学生的全部共同初始权重，源位置表前192行逐位保持，新增位置另用固定随机数流初始化，不改变共同初始化的随机状态。诊断词表下，参数从1,009,664增至1,247,232，增加237,568个位置参数。网络、词嵌入和输出投影的共同部分相同，但参数量和输入计算量并不完全相等，不能单凭分数差就把效果全部归因于候选信息。

## 实际训练与恢复

F使用参考译文监督、按全局有效目标token归一的梯度累积、AdamW、验证集先联合率后loss选点。当前训练批次2条、梯度小批1条，验证每批4条，计划12步。候选已经生成并锁定，训练日志不把其缓存成本重复算成每步的新生成。

连续12步与另一路5步加新进程7步的全部状态一致，共比较342个张量项。共同初始化校验值与原SFT一致。两个重复诊断共24次更新、48次神经反向，最长单次轨迹仍12步；当前选第12步，验证联合率0/8。

完整F计划在`plans/fusion-full-v2/plan.json`：三个seed各1000步，全局32条、梯度小批2条、验证4条，warmup50。共33个候选生成、输入审计、训练和推理命令；构建或查看计划都不会执行，需显式加`--execute`。计划锁定源码、词表与数据文件。旧`fusion-full-v1`为补数据校验前的草案，不作当前入口。完整三seed训练尚未执行。

## 使用现有入口

以下从本Lab目录执行。四个原模型已在私有备份中，候选和训练输出使用新目录。

```powershell
$fusionProviders = @("runs/core-v2/teacher-continuous/model.pt", "runs/core-v2/sft-continuous/model.pt", "runs/core-v2/doff-continuous/model.pt", "runs/core-v2/don-continuous/model.pt")
python -B -X utf8 candidate_cli.py generate --inputs data-v2/diagnostic/train/inputs.jsonl --models $fusionProviders --out fusion-new/train
python -B -X utf8 candidate_cli.py generate --inputs data-v2/diagnostic/validation/inputs.jsonl --models $fusionProviders --out fusion-new/validation
python -B -X utf8 fusion_train_cli.py --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --train-candidates fusion-new/train/candidates.jsonl --validation-candidates fusion-new/validation/candidates.jsonl --out runs/new-F --steps 12 --until 5
python -B -X utf8 fusion_train_cli.py --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --train-candidates fusion-new/train/candidates.jsonl --validation-candidates fusion-new/validation/candidates.jsonl --out runs/new-F --steps 12 --until 12 --resume
```

先用`fusion_audit_cli.py`可单独检查某份输入及候选是否超过预算，不读取真值，也不运行模型。改变候选文件、源码或计划后，恢复会拒绝旧签名。

`candidate_cli.py select`做规则选择，`candidate_cli.py perturb`制作明确标注的扰动副本；`fusion_infer_cli.py`保留一次性入口。后续新增`backend_queue_cli.py --backend fusion`支持F逐批恢复，FP32与量化后端均已检查，见[量化与后端队列](PTQ_GUIDE.md)。

## 比较时怎样算成本

| 方法 | 应计的神经计算 |
| --- | --- |
| 单个SFT候选 | SFT提供者的一次生成 |
| 四候选规则选择 | 四个提供者的全部生成；选择本身另记耗时 |
| 学习融合 | 四个提供者的全部生成，加F的编码与解码 |
| 人工扰动对照 | 标明复用的原候选成本，另记文本处理和F计算，不虚构额外提供者调用 |

提供者和F分别记录编码token、反复计算的解码前缀token、新生成token、尝试状态与耗时。当前没有解码KV cache，不能只记最后输出字数。比较表中的提供者成本是已提交计算，不包含权重加载；项目外完整调用另有本次耗时。缓存归属成本和本次新增工作分开，不能把两次复用的归属成本相加当成实际新工作。

## 已验证与未完成

19项初始化/输入/选择检查、11项输入审计/计划检查通过。原候选共40输入×4提供者=160行真实模型输入；19项检查中的手写反例另列。比较使用诊断测试8条与仅新条件OOD8条，各方法仍0/16联合，无法解析的输出不被宣称为自然语言事实错误。

输入专用包`fusion-package-v1.zip`在项目外重新生成四份候选后运行F，16行候选及F输出与项目内一致；复开候选任务新增生成0，改ID后F内容一致。包内没有生成器、训练器、语义评分器或真值；这是导入与文件边界检查，不是OS沙箱。

后续已完成教学PTQ实际打包/回读及F/PTQ队列，见[量化与后端队列](PTQ_GUIDE.md)。完整训练/三seed、GPU/DDP及正式实验页/交互仍未完成；下一步见[当前续作定位](../../research/reservation-translation-ptq-v1/adoption-next.md)。
