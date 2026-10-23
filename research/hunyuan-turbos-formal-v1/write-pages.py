from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/state-budget-recovery-v1';L=R/'labs/147-state-budget'
def write(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
def sections(name):
 s=(P/name).read_text(encoding='utf8');parts=re.split(r'(?m)^(## [1-8]\. [^\n]+)\n',s);assert len(parts)==17
 return {i:(parts[2*i-1],parts[2*i]) for i in range(1,9)}
def finish(parts,title):return '# '+title+'\n\n'+''.join(h+'\n'+s for h,s in parts.values())
def alter(parts,n,old,new):
 h,s=parts[n];assert s.count(old)==1,(n,old);parts[n]=(h,s.replace(old,new,1))
parts=sections('model-candidate.md')
parts[7]=(parts[7][0],parts[7][1].split('状态块的采用实现还要')[0])
parts[3]=(parts[3][0],parts[3][1].replace('本批用5461条原创短序列','可复算的原创检查用5461条短序列')+'''公开Mamba2构造还包含一段短卷积：门、写入内容、B/C和时间间隔来自同一输入，但x/B/C先经过局部卷积。这样，跨词元要保留的不只有SSM矩阵，还包括最近的投影历史。Lab147独立实现这些公开构造，不把它冒充TurboS闭源配置。

下面把卷积历史缩成一格q，把矩阵状态缩成一个h。先选“只恢复摘要”，再改为“两份状态都恢复”，看同一段后缀为什么得到不同结果。

<StateCarryLab />

''')
parts[4]=(parts[4][0],parts[4][1]+'''精确重置又是另一类边界。简明SSD示例有前缀和相减，直接把清零写成log衰减负无穷可能产生NaN。Lab147用有限乘积或显式重置处理这一点；独立样本开始时同时清SSM与卷积。同一道题中的两份账本仍需相互比较，不能因为账本ID变化就抹掉历史。

''')
alter(parts,5,'原创Lab147因此计划把上限写死：教师最多尝试若干次，失败也保存；生成预算在看测试答案前确定。训练时可以用规则解释器提供标签，推理时只允许模型读题面。模式选择错误、答案错误、协议不完整和预算耗尽分别记录。','''Lab147当前用独立解释器给训练数据打规则标签：历史、首错和跨账本题采用trace教师，其余采用short；自主模式的第一个SHORT/TRACE必须由模型自己生成。完整扩展设计给教师重试设最多3次，RL候选也全部记账；当前CPU流程没有把这两项扩展伪称已运行。

模式选择、协议闭合、答案正确和证书有效分别检查。拖动下面的输出片段，观察“选了short”与“已经有一个可以评分的答案”之间还差什么。

<AdaptiveBudgetLab />''')
parts[7]=(parts[7][0],parts[7][1]+'''原创Lab147采用隐藏64、S/A/S/S混合和740996参数，另有纯注意力、纯状态与两种Dense控制。6次更新与2+4恢复的完整状态一致，但相同160输出上限的18请求全部未形成合法协议、全部未答对。短诊断验证了恢复与评分路径，没有验证解题能力；[原始评分](/labs/147-state-budget/score-v2/results.json)也保留这些失败。

''')
s=finish(parts,'混元TurboS：少存一些历史，何时还要多算几步')
s=s[:s.index('\n来源：')]+'''\n来源：[固定TurboS报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)、[arXiv v3](https://arxiv.org/abs/2505.15431v3)、[Mamba2固定源码](https://github.com/state-spaces/mamba/tree/e9594ce1c732d97440f0332fdc43170a2294dbfa)。[表格核算](/labs/147-state-budget/references/report-arithmetic.json)与[标量/资源计算](/labs/147-state-budget/references/state-budget-reference.json)保留各自输入和口径。\n'''
s=s.replace('本次核对的TurboS与TurboS3仓库','所固定的TurboS与TurboS3仓库')
write(D/'turbos-body.md',s)
parts=sections('paper-candidate.md')
parts[7]=(parts[7][0],parts[7][1].split('可对照[此前的选择性状态实验]')[0])
parts[3]=(parts[3][0],parts[3][1].replace('本批算术通过','算术通过')+'''先看[选择性状态主线](/zh-cn/course/09-modern-architectures/selective-state-spaces)，再把递推放回完整块：局部卷积也有历史，跨块不能只传一个SSM末状态。下面的两格记忆把这件事放大成可手算的差异；它不是图4的多卡运行结果。

<StateCarryLab />

简明SSD接口还要求块长整除、入口状态多一个块轴；中间组数的B/C需明确展开。生产内核、简明算法和逐步备用路径并非同一个接口。Lab147的有限乘积实现支持精确零、尾块和padding，并对全部输入梯度及完整卷积参考作了独立检查。

''')
parts[4]=(parts[4][0],parts[4][1]+'''Lab147已经用审计子进程封锁实际答案文件，再执行训练和生成；评分阶段才读取答案并独立复算。这里的模式标签来自规则，不是T1教师的真实轨迹。下面只重放受控片段，先把模式、答案与预算的分母分清。

<AdaptiveBudgetLab />

''')
parts[5]=(parts[5][0],parts[5][1].replace('Lab147计划采用公开写明的原创奖励和预算规则。','Lab147的RL扩展设计采用公开写明的原创奖励和预算规则；当前CPU版完成SFT与生成，不称RL已经实现。'))
parts[7]=(parts[7][0],parts[7][1]+'''[Lab147](/zh-cn/labs/state-budget)保存两种实际预算的所有失败：相同160上限输出1818词元，short32/trace160输出1377词元，两者都是0/18正确。共享随机流会随预算改变，不能把这两个总数当作单题同随机数的纯预算因果效应。完整设计把请求级独立随机流、完整学习和多卡条件另列出来。

''')
s=finish(parts,'带读TurboS：一份状态、一段输出和一个分母');s=s[:s.index('\n来源：')]+'''\n来源：[固定GitHub报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)、[arXiv v3及版本历史](https://arxiv.org/abs/2505.15431v3)。[版本映射](/labs/147-state-budget/references/version-review.json)、[逐行转录](/labs/147-state-budget/references/tables-transcribed.json)和[明确口径的算术](/labs/147-state-budget/references/report-arithmetic.json)可分别核对。\n'''
s=s.replace('本批映射的是实际读取的文本与指定原页','这里对齐的是实际读取的文本与指定原页').replace('本次PDF提取工具','PDF提取工具')
write(D/'paper-body.md',s)
parts=sections('t1-candidate.md');parts[7]=(parts[7][0],parts[7][1].split('节省输出预算和保存中间状态')[0])
parts[3]=(parts[3][0],parts[3][1]+'''先用可判定的账本题分开“协议闭合”“答案正确”“证书正确”。自主模式的第一个结构标记也算输出；即使选了短答，答案仍可能错。下面的正确片段是受控夹具，不是模型实测成绩。

<AdaptiveBudgetLab />

''')
parts[5]=(parts[5][0],parts[5][1]+'''输出预算与缓存恢复也不能合并成一件事。混合模型保存SSM、卷积和注意力KV；只有位置计数不能撤销已覆盖的状态。下面的简化把这种差异压成两格记忆，随后可在[Lab147](/zh-cn/labs/state-budget#training-recovery)核对真实训练和生成恢复。

<StateCarryLab />

''')
parts[7]=(parts[7][0],parts[7][1].replace('截至本批核查，腾讯云公告已经明确列出','腾讯云公告列出的历史下线安排是：').replace('这部分保持未验证，不以转载补齐完整模型。','这部分保留未知，不以转载补齐完整模型。').replace('原始微信页返回验证页面，',''))
parts[7]=(parts[7][0],parts[7][1]+'''Lab147的当前数据共6144题、18432模式样本，按完整世界划分；它使用固定规则教师，未调用T1。连续6更新与2+4恢复精确，真实18次生成却都没有完成合法协议。工程恢复正确与学生已经学会推理，是两种不同证据。

''')
s=finish(parts,'混元T1：底座、奖励与输出预算怎样分开核对');s=s[:s.index('\n来源：')]+'''\n来源：[T1固定发布说明](https://github.com/Tencent/llm.hunyuan.T1/tree/c5652457d8e4d8dd3003a731fa5f5c6c6a3c021e)、[正式发布事件](https://cloud.tencent.com/product/events/detail/6702)、[官方产品动态](https://cloud.tencent.com/document/product/1729/97765)、[ADP模型介绍](https://cloud.tencent.com/document/product/1759/112876)、[旧语言模型下线公告](https://cloud.tencent.com/document/product/1729/131925)。[事件与来源范围](/labs/147-state-budget/references/lineage-review.json)保留历史接口条件和仍未知的技术部分。\n'''
s=s.replace('本次按当前固定图像逐行核对','按固定图像逐行核对').replace('本次固定了当前commit和SHA','读取时固定了commit和SHA')
write(D/'t1-body.md',s)
write(D/'lab-body.md','''# Lab147：状态怎样续接，回答预算怎样选择

## 1. 先把两份账本读明白 {#download-and-start}

甲账本的A仓有3件，乙账本的A仓有7件。问“两个A仓分别有多少”时，两份账本都属于同一道题，不能读到乙账本就清空甲账本的记忆。独立样本之间才需要重置模型状态。

[下载完整Lab147 v2实验包](/labs/147-state-budget/state-budget-v2.zip)，解压到新建的`147-state-budget`目录，再进入该目录。下面命令从这个目录运行。包内有源码、数据、配置、真实输出、许可和逐文件SHA；也可查看[原始说明](/labs/147-state-budget/README.md.txt)、[内嵌清单](/labs/147-state-budget/PACKAGE-MANIFEST.json)和[发布文件SHA](/labs/147-state-budget/SHA256SUMS.txt)。

先手算这一行：

```text
D0:1,2|A,A,3|T,A,B,2|C,B,9|R,A,1,A|K,B,8
```

D0开始时A=1、B=2。`A,A,3`给A加3；`T,A,B,2`从A转2给B，得到A=2、B=4；`C,B,9`把B更正为9；`R,A,1,A`把A设为第1步之后的A，即4。最后`K,B,8`宣称B=8，但实际为9，因此这是首条错误声明。K不改余额，也占一个事件编号。0号状态是初值。

每题给D0、D1两行。S设值、A增减、T转移、C覆盖更正、R引用已有历史、K核查声明；初值和每一步余额都限定在−50到50。两仓合计可以到±100，所以答案规则不能只接受两位数。未知实体答NA，已知的0仍答0。

## 2. 按世界划分，再生成三种模式

```bash
python build-data.py --out my-data
python check-data.py --data my-data --out my-data-check
```

这两步只用Python标准库，已存在的目录会拒绝覆盖。固定种子147生成1024对账本，按完整初值与事件流去重，再分640/128/128/128世界为训练、验证、测试和未见措辞。换worldID或查询索引不能把同一对账本变成新世界；局部数字和操作可以重复。未见措辞只改变DSL包裹词，不声称覆盖广泛自然语言改写。

每世界六类题：最终余额、历史状态、合计、首错、跨账本同名实体和缺失信息。共6144题，每题short、trace、auto三种模式，合18432样本；训练文件11520条，验证2304条。独立oracle不导入生成器，已经逐题重算所有答案与状态轨迹，规范题面跨组重复为0。

trace证书按时间列出两份账本的完整状态，例如`D0:1,2/4,2/...;D1:...`。它是可复算的执行记录，不冒充模型内部思考。固定规则教师把历史/首错/跨账本标为trace，其余标为short；没有把这些标签伪称教师模型的表现。

## 3. 模式标记放在输入，还是放在输出？

强制short/trace把模式ID放进输入；auto的输入只到ASSISTANT，模型自己生成SHORT或TRACE，选择本身进入监督和输出预算。普通文字里的`<SHORT>`是UTF-8字节，不会自动变成结构ID。

解析器依次检查模式、演算块、答案块和EOS。short演算块须空，trace必须有内容；语法闭合后再检查答案和证书。下面的片段由规则构造，专门展示上限、截断和错位，不能当作模型正确率。

<AdaptiveBudgetLab />

真实数据最长监督输入280词元、完整目标130词元。因此模型上下文定512，等输出预算定160；初稿的256/128会截断合法目标。监督程序遇到超长会拒绝，不静默切掉答案。

## 4. 让状态、注意力与专家各自做一件事 {#model-contract}

默认隐藏64，单元顺序为S/A/S/S，每个单元后一个8专用选2加1共享的MoE，专家中间宽96，没有容量丢弃。这是原创教学排列，不从TurboS未公开顺序中猜配置。

S使用4头、头宽16、状态维16、B/C一组、宽4卷积；同一输入同时投影成门、x、B、C和时间间隔，x/B/C经过局部卷积。离散衰减乘旧矩阵，再写入delta乘x与B的外积；用C读出、加D跳连、乘门、做RMSNorm再投影。A使用4查询头、2KV头、显式头维16和固定RoPE。

|配置|参数数|控制什么|
|---|---:|---|
|hybrid|740996|3状态+1注意力，默认MoE|
|state|743856|4状态，其余主设置相同|
|attention|732416|4注意力，其余主设置相同|
|dense-compute|296580|Dense宽288，对齐主要激活FFN工作|
|dense-parameter|738948|Dense宽864，接近总参数，仍差路由器2048参数|

SSM矩阵与卷积历史都要保存，注意力还有KV。每个新缓存先核请求/独立样本、位置、模型/配置/词表/源码身份，再产生新张量。分支不能共享可变存储，参数更新后要重新计算前缀。下例把矩阵和卷积分别简化成h与q，方便直接观察遗漏。

<StateCarryLab />

核心36组核FP32/64、尾块、padding、重置、零衰减及全部输入梯度；独立标量oracle对78坐标作有限差分，另以整段Conv1d核卷积宽1/4。完整模型核因果、同批影响、缓存与所有参数梯度。通过的是这些计算约定，不是语言能力。

## 5. 用六次更新核训练恢复 {#training-recovery}

训练需要现有CPU可用的PyTorch和NumPy，[依赖声明](/labs/147-state-budget/requirements.txt)记录检查版本。下面是短诊断，`--batch-questions 2`表示2道题各取三模式，即每步6样本。

```bash
python train.py --data data-v2 --out my-full --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2
python train.py --data data-v2 --out my-paused --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --stop-after 2
python train.py --data data-v2 --out my-resumed --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --resume my-paused/checkpoint.pt
```

损失先对每个样本的有效目标平均，再对样本平均；辅助路由损失系数0.01，确实进入梯度。AdamW主学习率3e-4、beta为0.9/0.95、梯度裁剪1；时间尺度、norm等参数不随主组施加weight decay。

连续6与2+4的模型、优化器、全部RNG、完整计划、两种游标和验证历史精确，六步日志也相同；Torch容器SHA可不同。校验必须拒绝始终使用参数缺失Adam状态、负二阶动量和缺验证历史，不能悄悄从新状态继续。旧校验漏掉这三项的原始证据与修正重跑都保留。

只在第3/6步检查前两验证题，并不是完整验证学习曲线。完整三seed各1000更新仍是下节的实施设计，不能把分散诊断更新相加说成一个长训练。

## 6. 冻结参数，保留每一个失败请求 {#generation-score}

```bash
python generate.py --data data-v2 --checkpoint my-full/checkpoint.pt --out my-generated --limit 6 --max-new 160
python evaluate.py --data data-v2 --samples my-generated/samples.json --out my-score
```

生成只读公开题面，evaluate才读答案并用独立解释器复算。实际审计子进程先主动尝试受保护读取、确认被拒绝，再执行真实训练/生成；执行期受保护读取为0。该检查针对这些CLI路径，不宣称一个通用安全沙箱。

固定短模型的六道题、三模式共18请求，等160上限实际输出1818词元：short638、trace637、auto543。正确0、可解析0，auto六次都没有生成合法选择。short32/trace160的另一轮输出1377词元，也为0/18；共享随机流的后续轨迹随预算变化，不作纯预算因果归因。

生成加`--stop-after 163`时，首请求已完成，第二请求生成3词元。再用相同参数加`--resume my-paused-generation/generation.pt`继续，保存的输出与连续运行同字节。29种坏训练payload、25种坏生成payload明确拒绝；位置计数、两种状态、解析器和随机流缺一不可。这是显式保存边界的恢复，不承诺任意断电前最后词元自动落盘。

原始[等预算评分](/labs/147-state-budget/score-v2/results.json)、[差异预算评分](/labs/147-state-budget/score-split-v2/results.json)和[恢复/读隔离结果](/labs/147-state-budget/recovery-check-v2/results.json)都可查看。六题来自同一世界，单世界bootstrap区间不能证明泛化可靠性。timings.json是模型调用/采样分量，也不是端到端首词元延迟或受控速度基准。

## 7. 资源分账与完整训练设计 {#full-design}

```bash
python estimate.py --out my-resource-estimate
```

单请求三S层的FP32矩阵与卷积共16896字节；一个注意力层每历史词元再加256字节，12词元实际缓存19968字节。权重、梯度、Adam、训练激活、分支副本和临时空间各自另算。低精度权重不意味着SSM也应低精度保存，固定状态大小也不表示完整训练激活与长度无关。

下面保留从CPU到八GPU、含三seed学习与RL的完整实施方案。当前已实现单进程CPU/CUDA入口，CPU有限检查已有记录；多GPU通信和RL是扩展设计，默认不会购买计算资源。

FULL_DESIGN

## 8. 六个自查问题

<details><summary>1. 为什么D1出现不应自动清空D0的模型状态？</summary>
两份账本属于同一个问题，可能要同时查询。独立样本边界与题面里的命名空间不同。
</details>

<details><summary>2. auto模式可以把规则教师的SHORT预填进去吗？</summary>
那会把自主选择变成强制模式。auto必须自己输出选择，并把这个词元计入监督和生成预算。
</details>

<details><summary>3. 当前输出相同，能证明两份缓存相同吗？</summary>
不能。卷积历史可能不同却暂未影响当前摘要；再读一个输入就可能分叉。要核完整状态和独立存储。
</details>

<details><summary>4. 两次checkpoint文件SHA不同就说明恢复失败吗？</summary>
不一定。比较模型、优化器、RNG、计划、游标等完整payload，以及对应输出与日志；容器元数据可能不同。
</details>

<details><summary>5. 为什么坏格式也留在正确率分母中？</summary>
它仍消耗了一个请求和输出预算。只保留可解析或成功样本，会把失败隐去并夸大有效性。
</details>

<details><summary>6. 六次更新0/18正确，是否表示状态模型不适合这类题？</summary>
不能。当前只做短诊断，尚未完成固定多种子、预算和模型控制的学习实验。它也不能被包装成已经学会解题。
</details>

来源与原创改动见[SOURCES.md](/labs/147-state-budget/SOURCES.md.txt)；[运行摘要](/labs/147-state-budget/execution-summary.json)区分真实短运行、受控夹具与完整扩展设计。两个交互另附[独立逐状态参考](/labs/147-state-budget/interactive-reference.json)与[计算源码](/labs/147-state-budget/interactive-calculation.mjs.txt)。
''')
print('four coherent article bodies written; metadata/integration next')
