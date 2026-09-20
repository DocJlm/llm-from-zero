# 1004 / 1005 与 Lab53：可审设计

2026-09-20，`/root/read_foundations`。**仅设计，尚未创建Lab53、运行本设计实验或编写课程正文。** 原研究包保持冻结。数值fixture固定在同目录 `adaptation-design-fixture.json`；所有计划中的结果在实现后如实保存，不按结果换数据、seed或步数。

## 两章分别回答什么

建议1004：`lora-low-rank-updates.md`，id `course-lora-low-rank-updates`，标题“只改一小部分参数：LoRA 的低秩增量”。先修第十编前三章SFT/模板/监督协议，具体id待root安排；已存在的参数/反传、dropout、checkpoint章节可回链。不能登记尚不存在的1001–1003链接。

建议1005：`qlora-quantized-base.md`，id `course-qlora-quantized-base`，标题“基座用低精度保存：QLoRA 怎样继续反传”。先修1004。两章kind=course，part第十编·微调与后训练，orders1004/1005。各6题，答案折叠；不是把两篇论文的章节目录翻译一遍。

贯穿问题是中文学习助手需要调整“解释概念、补充例子、安排练习”三种反馈选择。Lab不加载语言模型，而以人工给定4维特征→3种选择的小网络观察参数怎样变。X含正负值，只当固定特征，不冒称原始中文编码；三种输出是构造标签，不评测聊天或语言理解。输入的两个小组只有batch组织含义；T=3叫“槽位”，不是因果注意力的三个token位置。只有前5槽有效，第6槽是padding。

## 主网络：两个适配位置，先可手算再看梯度

批量X形状[2,3,4]，展平后6行。W1[4,4]、b1[4]、W2[3,4]、b2[3]是固定底座。第一层A1[1,4]、B1[4,1]，r1=1、alpha1=2，所以s1=2；第二层A2[2,4]、B2[3,2]，r2=2、alpha2=3，所以s2=1.5。

列向量写法：

`z1 = W1 x + b1 + s1 B1 A1 x`

`h = ReLU(z1)`

`o = W2 h + b2 + s2 B2 A2 h`

o[3]是logits。张量实现用X W^T，并明确每步形状；标量oracle逐项求和，不能调用主实现的matmul或损失函数。ReLU源于已学章节，用于说明在不同层加adapter的梯度路径，避免把两层全仿射误讲成更强网络。

fixture包含两个B状态：`initial`全部0，用于初始化/一次更新；`diagnostic`给明确非零小分数，用于两条adapter路径都有梯度、merge、dropout和量化。A、底座、偏置均是写死的有理数，没有模型初始化seed；只有dropout用独立CPU Generator(seed=5301)。不调用全局随机数或随机采样数据。

第一行x=(1,0,1,0)，零B时z1=(7/8,-1/8,3/8,1/8)，h=(7/8,0,3/8,1/8)，logits=(1/2,-1/8,3/32)。这里给出完整数值手算，softmax分母是 `exp(1/2)+exp(-1/8)+exp(3/32)`；代码应采用减最大值计算。标签0，因此该行对logits梯度为(p−[1,0,0])/5，不能忽略总有效数分母。

所有fixture的实际ReLU离0距离须在实现时先检查，要求>1e-4；差分步长1e-6。若失败要原样报告并说明必要的设计修订，不悄悄跳过有问题坐标。ReLU在0不可导的反例单独说明，不用其作数值差分“证伪”。

## 数据、loss与两个更新分支

labels=[[0,1,2],[1,0,-100]]，valid与其对应，有效目标数M=5。固定交叉熵为5个有效行的CE和/5。无验证/测试集，因为此实验验证计算机制、不做训练或模型选择；不把5条记住后当泛化成绩。

从同一底座、零B出发，复制两个独立对象：

| 分支 | 参与前向 | 允许训练 | 含义 |
|---|---|---|---|
| 全量 | 只用W1/b1/W2/b2，不挂adapter | 底座35参数 | 同一初始预测下的全量更新 |
| LoRA | 底座+两个BA | A/B共22参数，偏置冻结 | 只允许低秩增量更新 |

底座35=16+4+12+3；adapter22=(4+4)+(8+6)，总存储57。第二层adapter14甚至大于原矩阵12，这正好提醒新手r必须相对于维度足够小；不为了漂亮比例换掉本例。full分支不能一边含全部adapter，一边还声称只35参数。

仅做一次SGD更新，lr=.05，无momentum/WD/裁剪。逐参数记录before、gradient、after，列出allowed trainable与实际changed两个集合。零梯度、冻结、不进入optimizer是不同原因，不能把“可训练22”说成“22个数必都变化”。两分支只要求初始logits/loss一致，更新后不要求相等，也不以一步loss胜负排名方法。没有长曲线、没有挑seed。

微批量分为3目标和2目标，两个mean loss分别乘3/5、2/5后反传，须与整批一致；平均两个mean的错误分支作为负例，展示对loss与梯度的影响。所有训练/诊断loss先返回sum/count，再在调用端合并分母，空有效集报错。mask只决定监督，不当因果attention mask讲。

## 梯度oracle和需要覆盖的坐标

标量实现包括独立稳定softmax/logsumexp、ReLU和手写反传。以G2=(p−onehot)/5为例，先推第二层：

`dB2 = s2 G2^T (H A2^T)`

`dA2 = s2 (G2 B2)^T H`

`dH = G2 W2 + s2 (G2 B2) A2`

再把dH乘ReLU门得到dZ1，并按同样形式得到第一层梯度。底座冻结时仍要有G2 W2这一路，否则前一层B1接不到正确梯度。批量展开的完整参数梯度另外列dW=G^T X、db按行求和、dX两路相加；变量符号都对应shape。

上面三式针对未启用dropout的前向。固定dropout掩码时，adapter的输入与返回该输入的梯度都要乘同一个mask/(1−p)，底座路径不乘；尤其第二层的H同时流入两条路径，不能把它们合起来后一起drop。第二层对H的两路梯度相加后，才经过第一层ReLU门并继续传向X。

检查计划：

1. 零B、非零B两种状态，各核X24坐标+底座35坐标+adapter22坐标，共81个数学导数。为核冻结底座的数学依赖，在**单独诊断副本**中临时把其当自变量；正式LoRA更新对象仍requires_grad=False、不分配参数grad。不能拿诊断副本说LoRA实际训练了底座。
2. 每一坐标的autograd与独立标量解析梯度、标准库标量前向中央差分三方比较。容差绝对1e-7，报告最大差和坐标，不仅输出通过。
3. 零B时两层dA=0、两层dB至少有非零项；第一层dB必须经冻结W2反传。双零A/B负例梯度全0。非零B时dA一般非零；不假定所有标量都非零。
4. 单独扫描一个adapter的s=.5/1/2，另一个B固定0；在相同零B起点，loss不变、dB与s成正比。普通SGD首步的合并增量因两次s而与s²成正比，这个结论仅限明确起点与优化器；不是任意rank变化或Adam中的“等价学习率”。
5. QLoRA模式对X24+A/B22=46个连续坐标核差分。量化编码/离散选码不做导数；反量化W_hat视为固定常量。分别核NF4、NF4+DQ，必要时加固定dropout掩码分支。不能扰动原W再重新量化后拿零导数与dX混比。

padding行输入对loss的梯度应为0，修改padding行不影响其他行；这是逐行MLP的独立性，不是语言模型跨token隔离实验证据。类别越界、标签浮点、mask不一致、空集、非有限输入、shape错位都明确拒绝。

## target模块、dropout、merge与保存

主网络使用显式全名`first_projection`、`output_projection`，不靠字符串中含q/v猜结构。额外只有两个无需整模型的参数账例：fused QKV[12,4]仅Q/V各r1，16参数、K增量严格0；GQA Q[8,8]/K[4,8]/V[4,8]/O[8,8]各r2，共112参数。每个target唯一，禁止重复计数或静默匹配为空。与真实PEFT0.4.0的后缀/regex行为另表说明，不安装PEFT。

Dropout p=.25仅在adapter输入：第一层x、第二层h，各[2,3,4]。本书张量实现使用独立Generator生成keep mask，保存实际mask；标量oracle读同一mask并按1/(1−p)缩放。差分前固定mask，不能每次perturb重采样。base分支不drop。该约定是原创教学流程，不冒称nn.Dropout接受generator参数或复现bnb CUDA RNG。

eval用identity mask：两层非零B都合并成W+sBA，与原分支全输出一致；训练态固定dropout通常不相等。保存明确三种产物：adapter-only（加原base指纹/targets/r/alpha/bias条件）、完整未merge状态、只供推理的merged状态。加载时检查mode和base SHA，防止merged base再叠加adapter。浮点多次merge/unmerge不承诺bitwise不变，应按容差检查并保留原base。

**不做完整训练中断恢复。** 本实验仅一次SGD，没有optimizer历史；再做长续训会重复主线既有工作。必要恢复是“新对象从保存产物重建同一前向”，包括NF4码/scales/offset/shape/dtype；另验证独立dropout Generator state恢复能重现后续mask，但不称这等于完整训练checkpoint恢复。此取舍会写进README与正文。

## NF4与双量化：两个独立fixture

16值NF4码本来自已全文读QLoRA附录E。教学实现float64最近代表值，tie选低索引；0索引7。两个code装一byte，先值高半、后值低半，奇数尾补7并保存真实N。零scale块显式处理。码本索引不是有符号int4，dequant不等于恢复原权重。

主网络W1/W2分别做block64，所以都是尾块。bias与adapter不量化。这样可把同一多层梯度链路接到W_hat，而不为了展示“64”人为扩大网络。模型数值比较NF4误差与loss变化，不能将量化后偶然降低的tiny loss称质量提高。

双量化不能只用一个scale的网络矩阵展示：去均值后只有0，会隐藏误差。因此另设：

- 手算：16个数，4个一级block，每块pattern=(-1,-1/4,0,1)，分别乘scale=(1,2,4,8)；一级block4、二级block4，仅为缩小教学。scale均值15/4，中心化=(-11/4,-7/4,1/4,17/4)，二级absmax17/4，归一化=(-11/17,-7/17,1/17,1)。保留精确分数，到8bit码本才产生舍入。
- 实际块尺寸的机制账：N=16449，由257个64数完整块+1数尾块组成，共258个一级scale；二级分组256+2。第b块scale=1/8+(b mod19)/32+b/4096，16值pattern按fixture重复，尾部第一值为负端点，所以实际absmax确为给定scale。不用任何随机分布/训练权重。

8bit scale码本采用已读bnb0.40.0动态码本数学规则：i=0…6，每层2^i个正代表值 `10^(i−6)×[1/10+(9/10)(j+1/2)/2^i]`，补其负值，再补0与+1，共256值后排序。主实现用张量生成，独立oracle用Fraction生成，比较结构、顺序与舍入容差。这是float64数学解释，不声称与torch.float32 linspace或CUDA kernel逐bit一致，不叫E4M3。码本、生成公式、版本与来源SHA都会随产物保存。

每个原矩阵自己的一级scales减整体均值，再按二级block计算absmax与最近码；解码先还原centered scale再加offset，最后乘原NF4码。一级权重codes在DQ前后相同。实现应独立报告：

`E_NF4 = mean((W_hat − W)^2)`

`E_scale = mean((W_hat_DQ − W_hat)^2)`

`E_total = mean((W_hat_DQ − W)^2)`

以及交叉项 `2 mean((W_hat−W)(W_hat_DQ−W_hat))`，核对E_total=E_NF4+E_scale+交叉项。不能预设DQ总误差一定增加；两种舍入可能部分抵消。若某个scale恢复出现负值要保留并报告，不静默clamp改变方法。

还要有全零块/全相同scale（中心化0）对照、odd尾项、错误blocksize/字节数/码越界/缺shape拒绝，以及“只保存uint8却漏scale无法正确恢复”的负例。DQ选择、分组与解码各用独立列表oracle，不把同一函数调用两次称独立复算。

量化merge比较两对：D(Q(W))+delta vs D(Q(D(Q(W))+delta))用于部署重新量化；另列D(Q(W))+delta vs D(Q(W+delta))说明原全精度路径也不同。前者才是直接QLoRA合并后再次压缩的对应物。两层非零adapter、量化W_hat下比较矩阵与最终logits；允许某些特殊数值相同，但固定fixture整体应展示非零差，若没有则如实报告，不调seed。

## 条件内存账：只把能算清的部分写成数

同时呈现三层账：

1. 本tiny网络的逻辑元素数：base35、adapter22；实际CPU张量float64，NF4编码可打包，其余反量化计算float64。JSON文本大小不是紧凑二进制权重大小，Python对象内存不等于数值payload。
2. 一级/二级紧凑格式：每个张量独立求ceil(N/2)、ceil(N/64)、ceil(一级scale数/256)，FP32尺度4B、8bit尺度1B、offset4B。分别列是否含共享NF4 16×4B与动态码本256×4B。不能把多张小矩阵当一个巨型连续矩阵而少计offset/尾块。
3. 明确是假设的4层decoder资源场景：d256、FFN768、V1024、4个Q/K/V头、untied embedding/head、无bias、9个RMSNorm向量；七矩阵全rank8。Nq=3,407,872，Nfloat=526,592，adapter=163,840。context128、microbatch2、每microbatch有效256目标、accum4，更新分母1024。这里只算账，不实例化或训练这个decoder。

场景3：28个量化矩阵，一级scale总53,248、二级scale208、offset28个。packed权重1,703,936B；DQ scales+offset54,192B，量化合计1,758,128B；不DQ是1,916,928B。未量化base BF16占1,053,184B。adapter BF16权重/梯度各327,680B，指定Adam FP32双状态1,310,720B；不含master时静态合计4,777,392B，共享两码本再加1,088B。这些是手算预期，实施必须用逐矩阵枚举和独立整数oracle核对。

这不是峰值显存。activation、dequant临时数、优化器临时数、allocator/workspace另列未知项；例如最大FFN矩阵196608元素若临时BF16解码为393216B，但是否同其他临时数重叠须看实现。logits[2,128,1024]若BF16是524288B，FP32会翻倍；不把这几项简单相加就叫实测峰值。训练use_cache=False，无默认推理KV。Adam状态dtype是情景假设，不能从torch原生Adam对BF16参数的默认实现泛推；本实验实际更新仍是普通SGD。

不实现GPU分页、异步传输、BF16性能、云训练和OOM压力测试。不改共享依赖，沿Python3.12.10/Torch2.8.0+cpu/NumPy2.5.3；主体只需torch+标准库。预计最长张量16449元素、全差分总坐标约数百，CPU一分钟级预算上限；若实际超过先检查实现，不扩大规模或无限重跑。

## 文件与验证计划（待批准后才创建）

拟Lab53包含README、requirements、固定fixture/config、主程序、独立scalar oracle、check_examples、verify_saved、版本来源/许可说明、正式run。主命令默认stdout；`--output-dir`只允许新目录，拒覆盖。源码/config/source SHA不含report自身，避免循环依赖。正式run保存所有fixture/量化状态/实际mask/梯度摘要/一步更新前后与资源明细，可在外部cwd完整复算。

验证按上述目的分组，不追求测试数量：形状/手算；完整梯度；冻结与更新范围；非有限/空集/类别；target布局；microbatch分母；初始/双零；scale效应；dropout/merge；保存模式/base指纹；NF4打包与边界；DQ码本/两层分组/误差分解；量化merge；条件内存；异cwd/拒覆盖。正文独立Python块逐块执行，手算与6题逐题人工核算；检查脚本数details容器不算证明答案正确。

## 章节展开与六题

1004从“改哪几个数”进入：同底座两个更新方案→单层BA手算→两层链式法则→初始梯度→target/参数量→alpha/r与dropout→merge和adapter加载→原论文证据条件。首次出现符号即给形状，量化只作下一章引入。六题分别为：r(k+d)和小矩阵反例；第一行logits与有效分母；零B/双零梯度；冻结W2仍传第一层梯度；3+2微批加权；dropout/merged保存二次叠加排错。每题有具体算式或可核对输出。

1005从“一个数只留4bit还怎么算”进入：码与代表值→block scale→W_hat反传→NF4误差→双量化手算→分组/尾块→合并重新量化→条件资源→作者对照与未知。六题分别为：NF4打包/零码；两层scale恢复分数；E_total与交叉项；为什么没有量化codes梯度但dX非零；小矩阵DQ更贵/整模型条件账；量化merge非等价与33B/65B证据边界。不会把99.3%写成通用能力比例，也不把历史源码bug清单塞进正文。

## 与真实库的范围区别

本实验是原创机制实现，不导入loralib/PEFT/bnb，不宣称兼容其checkpoint格式。依赖研究用固定commit已读范围；原库tag、源码文件与行号用于解释init/target/dtype/merge差异。NF4常量有来源、dynamic规则原创解释；若直接复制任何上游代码才需要随Lab携带相应许可，目前计划不复制实现。正式实践命令和GPU兼容性若未来单独制作，应重新核当时官方文档，不把2023脚本作为2026安装建议。

## 本次来源与检查身份

直接复用已经冻结的 `adaptation-primary-lora.md` / `adaptation-primary-qlora.md` / `adaptation-primary-code.md` 及其阅读台账：LoRA 2106.09685v2、QLoRA 2305.14314v1；microsoft/LoRA `c4593f060e6a368d7bb5af5273b8e42810cdef90`；PEFT v0.4.0 `0769587a3cd80ad2ae508cc06efbf54ddca821b3`；bitsandbytes 0.40.0 `817bdf632529329bb5ba73260e8bdbe22bb9e9d2`。没有重新登记论文全文阅读。本次为核设计局部重看bnb `functional.py` 第306–353行的动态码本生成；原文件只读，没有运行上游代码。

`research/adaptation-design-check.py` 只对固定JSON的形状/有效数、第一行零B手算、参数与差分坐标数量、DQ手算归一化和逐矩阵资源账做标准库有理数/整数核验。结果在 `adaptation-design-check.json`。它不是Lab53实验实现：没有执行完整前向/反向对照、量化编解码、dropout、SGD更新或内存测量。所有计划中的数值误差、运行时长、merge反例与分支ReLU margin仍待批准后实现并核实。
