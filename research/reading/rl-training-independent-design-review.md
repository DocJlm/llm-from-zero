# 1108独立设计审校

2026-09-20。状态：所列设计与复用接口静态审校完成；两项实施前合同建议已由作者补入，最终补丁与交接已读并核身份，均关闭。未运行模型，不能据此宣称训练或恢复通过。设计的采样、shift、固定目标、分组与半轮预算没有发现剩余算术或概念冲突。以下先保留原建议，再记录补丁位置；旧段行号按初审快照，新段行号明确另列。

## 两项合同建议

**R1，`rl-training-course-design.md:67`、outline:17。明确定义终止率/非法率。**奖励规则:42已经清楚，但验证表将同时显示“严格正确数/终止率/非法率”，尚缺独立判定与分母。建议固定：是否在cap内实际生成EOS；是否恰好生成本任务允许的一字符加EOS；是否该字符等于gold。三者不能互相替代。例如`[EOS]`已终止但格式非法，`[PAD,EOS]`同样已终止且格式非法，`[错误Y/N,EOS]`可格式合法但内容错误，cap内没有EOS则是截断。报告逐条状态并以该任务完整题数为分母；若非法率包含截断，明说它们不是互斥分桶。无须扩大解析器或增加模型样本。

**R2，`rl-training-course-reuse-and-resume.md:49、59、63`。让pending、提示流与历史真正互相绑定。**文中已有“检查身份与组结构一致”，建议实施合同明确必要关系：有pending时提示流已消耗该批4个提示；第5批inner1对应completed_outer=4、completed_updates=9、cursor=20，不能接受16或24；pending的四条prompt ID与该排列对应段相同，各自四份回答顺序明确；有效mask为真实长度的连续前缀，长度与首EOS/截断一致；组均值和固定优势满足保存reward的定义。恢复时可以只校验这些确定性关系，不能把current当成old或重新采样/替换优势。

该建议不要求再保存一份旧actor、不要求从更新后的actor重算old logprob，也不声称局部字段检查能抵御同时改写所有数据。可在已有恢复schema检查和既定错例内落实，不新增训练、FD或故障套件。Lab30 BatchStream本身只验证排列、游标范围和Generator格式，`train.py:198–210`不验证它与RL pending阶段的关系；这部分必须由新driver承担。

## 已自洽的主要机制

**真实LM与序列对齐。**使用Lab28现行Config/TinyDecoder可得到未绑定的22类输出和两层因果Transformer。算式prefix长度9，完整SFT长度11、输入10；复制prefix长度6，完整8、输入7。每例只监督回答字符及EOS，共2目标。外部shift之后真实响应目标位置为`P−1`到`P+L−2`，最长rollout输入9+3−1=11，小于context16。原 `language_loss` 不再内部shift，且以−100忽略标签；不能沿用Lab54的旧BOS/EOT ID。

**实际PAD与补齐PAD。**原Lab28仅有因果attention，没有通过token值屏蔽PAD，因此右补齐在真实位置之后，不会逆向污染真实前缀。采出的PAD属于22类动作之一，既是该步目标，也可能成为后续动作的输入；其概率和长度必须保留。design:42、reuse:35和outline检查2/7已明确，不把`token != PAD`作为response mask。检查7只断言非响应logit位置没有直接损失梯度，不错误要求真实上下文embedding没有梯度。

**旧策略、reference与固定目标。**rollout温度1、无过滤，采样和old logprob采用同一22类分布。每批16回答、最多48动作，EOS也计入真实动作；只在当批第一次更新前核采样与teacher-forcing概率一致。两次inner update中样本、mask、old logprob、reward、含自身均值优势均固定。PPO的min/clip用于正负优势；loss外负号使KL惩罚为正。分母固定48，实际有效16至48另记，没有无意切换为有效token平均。

**KL边界。**对固定旧回答前缀的完整22类current∥reference做精确词表和，current概率参与求导，reference始终是暖身90步的冻结权重。它不是采样k3，也不是当前策略完整轨迹的KL；未误称原GRPO/Dr.GRPO/DAPO完整配方。reference应独立持有冻结权重，不能与actor共享可变参数；设计已有固定身份/无梯度检查。

**数据隔离。**无序加数对的真/假及交换顺序共四变体同划分；不是仅按字符串去重。加法规则本身公开，验证/测试只是未训练的事实组，不声称作者看不到gold或发现新算法。训练复制0–5才是暖身练过的旧技能；验证6–7、测试8–9是新数字上的复制迁移，不统称遗忘。固定词表由语法给出，不从测试扩表。未载入Lab30/Lab54权重、旧词表或测试指标。

**计数与预算。**静态规则得训练48算式+6复制，验证/测试各16+2；每训练轮108目标、522真实输入，10轮为1080/5220。SFT90步与RL24步分开，新RL Adam不继承暖身矩。中途点9次RL更新已完成，余15次；第5批pending的16份回答重用，第6–12批新采112份，主192份与恢复112份分账，总129次backward/optimizer上限。全同奖组保留、无std、无追分重抽；全零优势时KL/Adam仍可能更新，而全程完全不动也须如实记录。

**恢复与测试。**checkpoint在完整step并清梯度后deepcopy，保存Adam矩/step、两个数据流和rollout Generator、全局torch/Python RNG、pending及逻辑日志。构造结束后再恢复RNG，避免初始化消耗改变轨迹；下一更新、下一新批和最终状态均比。4个验证候选包括起点；选择按算式正确数、对应NLL、最早时点。新进程恢复通过与测前身份落盘后才测，选回起点去重。测试相关改写不当独立大样本给置信结论。机械修复若重放需另记实际成本，不用改seed/超参补漂亮结果。

**资源与GPU。**静态手核参数数为27392：两层各`4224+8352+128`，加704词嵌入、512位置、64末归一化、704输出头。float64单份219136字节，actor/梯度/Adam两矩加reference为1095680，仅数组下限。Lab28当前确实强制CPU/float64；可选单卡需另有device/dtype移植，当前未声称传device即可支持，也没有GPU运行预算。

## 实际阅读、只读检查与身份

全文读design93行、fixture38行、outline51行、reuse-and-resume79行和作者design-inspection57行。expanded data1223行未逐行人工读完：人工只读头部和若干连续样例，另按预定预算对全部90条/30组作一次标准库结构/规则检查。结果无问题：54/18/18条、18/6/6组、108/36/36目标、522/174/174输入；ID与完整prompt没有重复，四变体/复制和固定词表吻合，data内fixture引用相等。没有生成新样本、调用模型或读取旧测试成绩。

复用源码的实际范围：Lab28 `decoder.py` 1–271全文（首轮工具截断处由1–178补读覆盖）；Lab30 `train.py` 176–211的BatchStream；Lab54 `protocol.py` 68–195的compile/collate/evaluate及相邻baseline；Lab54 `train.py` 1–310的加载/身份/模型构造/训练/checkpoint/restore/save开头。Lab30/54其它匹配行只读搜索定位，不冒称完整通读这些文件或其历史数值包。

同一次标准库只读检查还对4份参考Python全文作AST解析/大小/SHA，均可解析；AST读取不等于执行或逐行人工审查。当前设计资料读取身份如下，均为审阅时快照，不是作者最终冻结：

| 文件（research/reading下） | 字节 | SHA256 |
|---|---:|---|
| rl-training-course-design.md | 11565 | `85606f1718f73e6ffaec1bde4b030f46140b89887daf675982ce4df9c9858358` |
| rl-training-course-fixture-draft.json | 4793 | `6ba6726e6789b1ad5e9800fd3b79b73388f627d3ead3aa14afc6e2b99e59601c` |
| rl-training-course-data-draft.json | 27093 | `91c6f8a915729e465a382e9837094088fc8b66fefd412fa5d03068350baa5e8d` |
| rl-training-course-outline.md | 8730 | `d877e89a7f346cc0f69df72226671ab25286401dd119aa2ffd36cc78508070f1` |
| rl-training-course-reuse-and-resume.md | 8784 | `14170921d9f8bf00d19529c54582b1fbea97839d1e5883f58d79ef901a07522d` |
| rl-training-course-design-inspection.json | 1691 | `ff4c21a35be2776bc7fbe27a12453be2d1526a279d8dd0814be10d026f8fb1a4` |

参考源身份：Lab28 decoder12945字节 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`；Lab30 train29250字节 `4dc8bde705c8cc052e82add39a83e74c1a1ebe2b538d9d32e695fe0b89316be4`；Lab54 protocol9811字节 `085db5062d332d258b38a9f13104571f3a82d2449b75e7061c70cde166d8163e`；Lab54 train19807字节 `c09722d85324e3456224ad33224a3e528b5c7e6856a66df204be5817905bea99`。

无训练、forward、backward、采样、torch导入、作者模块/CLI、FD或故障注入；无旧权重加载、上游论文重读或新模型下载。这里只审设计，未验收尚不存在的新实现、运行速度、真实学习效果、逐tensor恢复或网站正文。

## 最终补充与建议关闭

作者交接后全文补读现行design99行、reuse-and-resume87行及 `rl-training-course-design-handoff.md` 33行；没有再次检查90条或执行任何模型。第一条读取交接命令曾误用不存在的 `rl-training-course-handoff.md`，只产生文件不存在错误；随后按实际文件名完整读取，不把那次失败记作成功阅读。

- **R1已关闭。**现行design:44–46与reuse:71明确N/T/F/C，分别表示完整尝试、EOS终止、精确单字符加EOS合法格式、格式合法且内容正确。四互斥分桶为N−T、T−F、F−C、C，均除N，终止率另列，C/F的F=0记null。复制合法首字符为任意0–9，算式为Y/N，没有用gold本身定义格式。空EOS、合法错答案和截断分开。
- **R2已关闭。**现行design:83、reuse:37、51–53、67–69明确mask连续前缀、长度1–3、最后且唯一EOS/无EOS的cap截断、补齐槽约定；提示流size48/batch4/epoch0/cursor20与order[16:20]、4题×4回答、前9条更新历史共同绑定。固定seed重建的是独立提示流用于核对，不推进正式stream或生成新回答。reward/mean/A按保存token与固定评分合同核expected，仍加载原pending；模型第8步后/第9步前/采样actor身份相接。不额外保存旧actor或重算新old。
- **根审同步澄清已读。**现行design:67把“奖励推动更新”的证据限定为实际非零组优势与actor参数变化，排除了纯KL、Adam动量或浮点变化的误归因。这是结果解释条件，未变更seed、预算或追分策略；全同分组仍保留。

最终只读SHA确认fixture/data/outline/design-inspection四文件与上表完全相同。两份修订设计和实际交接身份为：

| 文件（research/reading下） | 字节/行 | SHA256 |
|---|---:|---|
| rl-training-course-design.md | 13350 / 99 | `edfd46d7bab8f935013919a11eb722d240436113f6cfa2f6283ef7d93a82b87c` |
| rl-training-course-reuse-and-resume.md | 10778 / 87 | `10ca90c0d2d5e0ccc8262fc0ff4b56c90872754fb695b2ef9425082e471ba127` |
| rl-training-course-design-handoff.md | 4188 / 33 | `76e4e4baf2733f283cabc53a8f860d86fada45824b991389d8daca9b3db4e826` |

本次未新增检查组、独立冻结清单、训练或恢复执行；129次拟backward/optimizer预算未动。完整可实施设计的静态审校已完成，后续是否按这一设计完成真实rollout、奖励作用和恢复，需审实际源码与保存结果，不能提前登记通过。
