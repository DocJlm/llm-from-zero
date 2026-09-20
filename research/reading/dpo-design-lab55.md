# 1007 / Lab55：DPO 从序列概率到一次参数更新

2026-09-20，`/root/read_foundations`。**本文件只定教学与实验设计，尚未创建 Lab55、实例化本设计模型或运行模型更新。** `dpo-design-fixture.json` 写死输入、配置、扰动、预算和检查条件；验证这些静态账不等于实验已经通过。原 DPO 阅读包和 Lab28 均保持冻结。

## 本章衔接与问题

1006 已由另一代理负责 reward/BT 入门；本章建议 `direct-preference-optimization.md`、id `course-direct-preference-optimization`、order1007、part第十编·微调与后训练。先修1006的最终id由root统一接链，不链接未发布文件。已有序列目标、因果模型和梯度章节可复用。

读者已经知道“同一个问题，比较两个回答”。本章接着问：如果不用一个额外的 reward head，怎样让这种比较直接改变语言模型？先在三个候选上手算 KL 约束后的最优分布，再回到真正的微型因果网络：每个回答的 token 概率怎样连乘、怎样与 reference 对照、怎样得出四对比较的总梯度。

不重写1006整套 BT 标注教材，也不把一次随机小模型更新说成中文学习助手已经更会解释。固定偏好是作者为检查计算定义的标签，不是人类标注研究。没有验证/测试性能声明，不使用 Lab54 成绩或权重选择初始化。

## 封闭三候选的手算起点

给定一个解释请求，候选是“好。”“给例子。”“先给例子再练习。”，只在这三个候选构成的**封闭概率空间**中计算：

`q=(1/2,1/4,1/4), β=1/2, r=β log(1,2,4)`。

`q exp(r/β)=(1/2,1/2,1)`，所以 `Z=2, π*=(1/4,1/4,1/2)`。最优解将质量从第一个候选移向第三个，不要求第二个候选也增大。规范化 reward 为 `βlog(π*/q)=(-βlog2,0,βlog2)`，与原 reward 差一个对当前提示相同的常数；BT 中第三个胜第一个概率为 `σ(log2)=2/3`。

逐步推导目标 `J(π)=Eπ[r]−βKL(π||q)` 改写成 `βlogZ−βKL(π||π*)`，给出至少两个候选π的目标差复算。明确β>0、q正/支持、Z有限、固定r和非参数分布类条件。在无限回答空间中不能从q全正自动推出所有奖励的Z有限；在参考支持外也不能直接写有限log ratio。

提示常数平移r+7只改变Z而不改变最优策略；BT没有识别跨提示的绝对reward零点。这里的三候选归一化是手算空间，**不能把下一个微型LM只列出的三个回答重新归一化后称为该LM完整回答分布**。两组例子承担不同作用。

## 原创词表、比较对与完整标签

用10个人工指定片段，无真实tokenizer：0 PAD、1 BOS、2 EOS、3“解释”、4“给例子”、5“先”、6“练习”、7“再”、8“。”、9“好”。多字片段是作者直接赋ID，不是假称某现代模型会这样分词。

两个prompt分别 `[BOS,解释]`、`[BOS,练习]`。同一pair的chosen/rejected共用完整prompt。固定四对：

| pair | prompt | chosen（末尾另含EOS） | rejected（末尾另含EOS） |
|---|---|---|---|
| 0 | 解释 | 先给例子再练习。 | 好。 |
| 1 | 解释 | 给例子。 | 练习。 |
| 2 | 解释 | 给例子。 | 好。 |
| 3 | 练习 | 先练习再给例子。 | 好。 |

前一个prompt有3对、后一个有1对，主目标按4个pair均值，因此它们的总权重是3/4和1/4。不是1006的每题先平均再平均；两种目标各有用途，不混成等价分母。同一candidate在不同pair重现，应累计贡献，不当作新独立人类样本。

chosen有效回答长度 `[6,3,3,6]`，rejected `[3,3,3,3]`，均包含EOS；共30个回答token进入**各自序列logp的求和**，最后DPO分母是4，不是30。八条序列按chosen0–3再rejected0–3排列，全长右PAD到8。fixture已经手列全部 `input_ids[8,8]`、未移位 `labels[8,8]`，prompt/PAD为-100。样例pair0：

`input=[BOS,解释,先,给例子,再,练习,。,EOS]`

`labels=[-100,-100,先,给例子,再,练习,。,EOS]`

将 logits `[:,:-1,:]` 对 labels `[:,1:]`。位于prompt末尾“解释”的logits预测“先”，必须计损失；“prompt不受直接监督”不表示prompt的embedding不收到梯度。EOS必须参与；真正PAD必须忽略。最后输入EOS之后没有下一个目标，不再额外凭空监督一次。

## 复用固定 TinyDecoder，但守住其接口边界

只读复用 `labs/28-transformer-block/decoder.py` 的 `Config/TinyDecoder`，不调用该文件 `run/main`，不改变旧接口。配置为 V10、context8、width8、heads2（head_dim4）、FFN hidden16、1层、eps1e−5、untied。模型使用可学习绝对位置、pre-norm LayerNorm、普通GELU、带bias线性层、无Dropout、最终LN、无bias输出head；CPU float64。当前运行条件计划沿用Python3.12.10/Torch2.8.0+cpu，不改依赖。

该 TinyDecoder 只有普通下三角因果mask，没有padding attention mask。**本fixture只用右PAD，且有效目标全在右PAD之前**，因此PAD不能通过因果注意力影响较早的有效logits。不能推广为任意左PAD或中间PAD都正确，也不新增一个表面参数却不实际参与注意力。

验证“只改变所有右PAD的token ID”以及“逐条裁掉右PAD再运行”，有效logits/序列logp不变。因果反例改单条较后回答token，较早logits和别的batch行不变。prompt token本身当然能影响回答；loss mask不充当注意力mask。

全词表10类都进入softmax，包括BOS/PAD输出类，没有私下把分母缩到候选回答出现的token；因此输出head的PAD行可有梯度，输入PAD embedding在本布局中应不由有效loss产生梯度。两者在untied配置下是不同参数，不能以“PAD被忽略”强行把两个都清零。没有采样/生成协议，因此不冒充可用聊天模型。

## 参数与内存账先固定

| 部分 | 参数数 |
|---|---:|
| token embedding 10×8 | 80 |
| position embedding 8×8 | 64 |
| 一层QKV/O含bias，4×8²+4×8 | 288 |
| 一层FFN，2×8×16+16+8 | 280 |
| 两个块内LN，4×8 | 32 |
| final LN，2×8 | 16 |
| untied输出head，10×8 | 80 |
| 合计 | **840** |

逐name核17个参数张量和840标量；policy/reference各有独立存储，reference无grad、未进optimizer。float64两份权重13,440B，policy梯度6,720B；SGD无momentum/weight decay，不持有动量张量。这20,160B仅列权重与梯度，不是进程峰值。八条序列的logits `[8,8,10]` 是5,120B；单份attention score `[8,2,8,8]` 是8,192B，另有softmax/激活/图/框架开销，不能把这些数当实测RAM/GPU速度。

只一次正式SGD更新加有限机制/差分前向，无长期训练。840坐标的标准库oracle差分可按参数张量分批运行并保存每个最大误差，不积攒所有计算图；有必要给耗时作为实际维护记录，不能预报未测速度。

## 两个状态与一次更新

在局部Torch RNG保护上下文中用seed5501构建一次随机TinyDecoder，随后深拷贝成policy/reference，防止模型初始化次数改变reference；与原模型同类初始化，不下载权重。构建时默认dtype固定float32，Lab28在构造末尾再转float64，这个初始化抽样精度与后续计算精度要分别记录，不能任由外部default dtype改变初始state。它们的初始state逐项相同、存储独立。先校验m=0、DPO loss=log2；这时梯度不必为0，但单靠这个状态不能检出σ(m)和σ(−m)混淆。

然后仅对policy的head.weight[10,8]施加固定诊断扰动：

`delta[i,j]=(((i+3*j)%7)−3)/64`。

reference保留原初始状态，并requires_grad=False/eval。此状态只是“策略相对reference已偏离”的机制夹具，不是假装SFT/DPO预训练成果。至少一个pair的abs(m)>1e−8作为非退化检查；若不满足原样报告失败，不挑新seed或更好权重。

主更新从该诊断状态开始，β=.5，SGD lr=.05、momentum0、WD0、无裁剪，恰好1步。完整保存每个参数before/gradient/after和pair数值，用公式 `after=before−.05*gradient`核对；更新后loss、chosen/rejected logp、reference logp按实际结果报告。没有预设小模型loss必须下降；也不据此排行方法。

梯度清零、前向、反传、step四个步骤写清。reference的state hash始终不变、全部grad仍None；eval/no_grad/optimizer排除三种行为分别说明。无Dropout、无数据乱序、无生成，训练一步不消耗随机数；seed只负责初始构建。

## 损失与oracle

为每个完整回答计算 `s=Σ有效t logsoftmax(logits_t)[target_t]`。同pair得 `h=(sπw−sπl)−(sqw−sql)`、`m=βh`、`ell=softplus(−m)`；总loss `Σell/4`。稳定实现用logsigmoid或分支softplus，不先sigmoid再log，不clip掩盖极端值。

先推 `dell/dsπw=−βσ(−m)`、`dell/dsπl=+βσ(−m)`，再除4；对某个被监督logit行的梯度是此系数乘 `(onehot−softmax)`。同candidate出现在不同pair，模型参数梯度会继续相加。reference在正式优化中是常量，即使纯数学函数对q也有导数，也不让它参与optimizer。

计划的独立实现两层：

1. **损失oracle**：标准库float64对导出的原始logits/labels独立求softmax、逐token/sum/pair mean，并手算每个logit的解析梯度。与PyTorch `logits.retain_grad()` 全640坐标对照；其中有效logit行30、忽略/最后行34，忽略行梯度严格0。这个层次不把logits当模型参数，也不检测注意力实现。
2. **整模型oracle**：按已读TinyDecoder数学，用标准库列表/逐项求和实现embedding+位置、biased variance LN、QKV/每head因果softmax、残差、exact GELU（erf）、FFN、final LN和输出head。读同一固定参数快照但不调用TinyDecoder/torch算术。正向对齐所有raw logits，随后对**全部840个policy标量**以h=1e−5做中心差分，和autograd参数梯度核对。reference logps为事先独立算出的常量；每次差分不改reference、不重采样初始化、不更新参数。绝对容差2e−7，正向容差2e−10，报告最差坐标和值，不只给通过数量。

标准库oracle包含完整小模型是为了独立检查链路，不是复制大模型训练器。若840全差分成本较高，按17张量拆批而不偷减检查范围；没有模拟训练曲线。

另保留p17原文A.4的非零margin反例：主文Eq7/p5/p20源码一致的导数，与附录逆序式及末行错误权重分别算清。教学正文只用这一处说明从loss核导数，不把全章变成源码勘误清单。

## 三组控制与负例

**不等微批**：复制同一诊断policy，四个pair拆成 `[0,1,2]`、`[3]`。各自pair mean乘3/4、1/4再反传，无中途step，全部840梯度及最终一步参数与整批在2e−10内一致。错误分支平均两个mean，各权1/2，报告loss和梯度差。若本fixture恰有某坐标相同，不称该坐标必须不同；独立四标量已冻结算术例保证能展示总体不等，主模型如实记录。

**sum与length mean**：主模型两种评分从同一logits计算并报告差别，但不预设每个pair必逆序。教学反例直接复用已核过有效前缀树：chosen p=(.4,.9,1)、q=(.2,.5,1)；rejected p=(.3,1)、q=(.1,1)。最后为确定EOS；β1的sum margin +.18232156、mean margin −.12232820。在主模型上改变分母不再称同一DPO目标。

**chosen绝对概率与beta**：用独立三logit标量模型 `[-θ,-3θ,0]`、θ1、均匀q、β1、SGDη.5复算一个已知反例，chosen概率和loss均下降。它是额外构造模型，不把数值写成TinyDecoder结果。对主模型固定诊断state另探β=.5/.05/1e−4/1e−8，给loss与gradientnorm；固定scores β→0趋log2、梯度趋0。reference_free显式把reference log odds设0，和β小不是同一种操作，报告实际训练margin与相对原reference的日志reward差别。有限候选均匀q可作解释，无穷回答全集不凭空设可归一化均匀分布。

极端m=±1000检查有限loss/梯度；mean与sum空回答、负beta、非有限scores、labels浮点、target越界、B/T维度错、pair跨prompt、EOS缺失/多余、内部/左PAD均明确拒绝。本协议不做任何自动截断；超context也拒绝，避免沿用已失效的偏好标签。

## 保存身份与恢复：只承诺本次一步

默认输出JSON到stdout、不写文件；指定 `--output` 必须新建目录且拒覆盖。建议产物fixture/source identity、初始化与诊断state、reference state、SGD配置/param groups、更新计数、更新前/后logps/梯度/参数、report、oracle检查结果。来源SHA排除report自身循环依赖。初始化seed、完整有序词表/ID映射、pair/labels摘要SHA、β/reduction/source SHA和dtype都参与身份检查；同形状不同词表不能静默加载。

重建独立对象时先在局部RNG上下文初始化容器，再加载policy/reference/optimizer状态，不把随机初始化残留当恢复。**正式数据顺序固定、无Dropout或采样，唯一一步不消耗RNG**；保存seed为构建来源，不把“无需恢复训练RNG”推广到真实有采样训练。

一条路径从内存诊断state运行1步；另一条先保存step0、重建加载后运行1步，完整policy/reference/optimizer计数与结果在同CPU/版本/运算顺序下逐项一致。再保存step1、加载后要求达到target_step=1，不重复执行第二步；step1产物重建前向一致。这里不做长训练、数据游标、异步worker或多卡恢复，不能声称完整生产DPO训练中断恢复。

保存错误负例：reference指纹错误、词表顺序变化、源decoder SHA变化、β/reduction变更、数据pair顺序/标签变化、step超出1、已合并错误模式等不适用项目不凭空添加；本实验没有adapter/merge模式。使用本项目生成的可信state，按既有PyTorch2.8 weights_only约定保存tensor+primitive，不将陌生pickle当安全输入。

## 拟定文件与章内安排

获准实现后才创建 `labs/55-dpo/`（确切目录名由root确认）：`fixture.json`、`sources.json`、`dpo.py`、`oracle.py`、`check_examples.py`、`verify_saved.py`、README、requirements及新目录正式输出。仅动态导入只读Lab28类，所有命令支持异cwd，绝不运行上游DPO训练器或自动联网。当前没有创建这些文件。

1007正文按连贯问题推进：

1. 一对偏好为什么能约束策略？用三候选解释奖励最大化与偏离代价。
2. 从KL展开到Gibbs，再到Z抵消，明确推导条件和未知奖励零点。
3. 一个回答怎样得到一个logp？接完整8位置标签表和EOS/PAD。
4. 四个logp怎样成为pair loss？手算margin、权重、正负路径。
5. 840参数小因果模型的一次更新，reference身份与微批平均。
6. 读懂边界：相对比不是绝对概率单调、长度规则改变目标、β小不等于去reference、偏好不是事实真值。

至少六道折叠详解练习：①给定q/r/β算Z和π*并核归一化；②提示reward加7与beta改小分别影响什么；③按标签表定位首个回答/EOS/PAD的logit位置及分母；④给非零margin手算chosen/rejected系数并指出p17候选式不合差分；⑤3+1微批怎样合梯度并解释30token不能当DPO分母；⑥用概率比解释chosen下降例，再列step0/step1恢复必须相同的身份。可在答案内附长度mean反例，不以“参见论文”代替解答。

本设计验证器只核JSON、shape、数据边界、840参数/30目标及来源SHA，不运行上述模型/差分/训练。实现许可前保持这一范围。
