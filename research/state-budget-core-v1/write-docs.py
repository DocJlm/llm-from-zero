from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget';P=R/'research/hunyuan-turbos-code-v1'
def write(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
def put(p,v):write(p,json.dumps(v,ensure_ascii=False,indent=2)+'\n')
write(L/'README.md','''# Lab147：状态怎样续接，回答预算怎样选择

## 1. 同一道题里保留两份账本

甲账本写着A仓有3件，乙账本也有A仓，却有7件。问两份账本的A仓分别有多少，模型必须同时保留它们；读到乙账本不能清空甲账本。这里的账本ID是题目内容。模型的reset只用于拼在一起、彼此独立的样本，遇到reset才清空卷积、SSM和对应注意力历史。

本目录已实现原创数据、独立解释器、短答/演算/自主协议、纯注意力/纯状态/混合模型和核心检查。训练CLI、训练与生成中途恢复、真实生成的独立评分、答案读取隔离及完整Lab便携包仍待接入；当前检查不等于学会解题，也没有训练结果。完整实施方案见[training-design.md](training-design.md)。

## 2. 先手算一份记录

`D0:1,2|A,A,3|T,A,B,2|C,B,9|R,A,1,A|K,B,8`从A=1、B=2开始。A操作使A变4；转移后A=2、B=4；C把B更正为9；R把A设为第1步之后的A，即4；K宣称B=8，因实际为9，这条声明错误。K不修改余额，事件编号包含它。

每道题提供D0、D1两行。S设值，A增减，T从一个实体转给另一个，C覆盖更正，R引用本账本已发生步骤的值，K检查声明。编号0表示初始状态。数值可为负，表示有符号账面余额。R不能引用未来；T两端必须不同。完整语法由独立oracle.py验证，陌生操作不会被猜测执行。

六类查询F/H/S/E/X/M分别问最终值、历史值、合计、首错事件（0表示无错）、两账本同名实体、给定实体查找。未知文档或实体答NA，已知的0仍答0。演算证书用`D0:1,2/4,2/...;D1:...`按顺序列出两账本全部状态。它是可复算的状态轨迹，不冒充模型内部思考记录。

## 3. 数据按整个世界划分

```bash
python labs/147-state-budget/build-data.py --out labs/147-state-budget/my-data
python labs/147-state-budget/check-data.py --data labs/147-state-budget/my-data --out labs/147-state-budget/my-data-check
```

输出目录已存在会拒绝覆盖。固定种子147生成1024对账本，先按完整初值和事件流去重，再分640/128/128/128世界用于训练/验证/测试/未见措辞。不能换一个worldID、问题历史索引或措辞，就把相同账本当成新世界。完整数值和局部操作仍可能重复，这不是“测试完全不同数字”的声明。

每世界6题、每题short/trace/auto三模式，共6144题、18432模式样本；训练文件11520条，验证2304条。public-problems没有答案或证书。独立解释器已逐题重算全部6144答案和状态轨迹，规范题面无跨组重复。短答教师用于final/sum/missing，其他用trace；这是明确的规则标签，不是假装调用了教师模型。

## 4. 自主模式必须自己生成选择

byte与结构token分别编码。强制short/trace把模式ID作为输入；auto前缀只到ASSISTANT，第一个输出必须是结构SHORT或TRACE，之后才输出演算区、答案区及EOS。选择本身进入监督和生成预算，评分器不能看答案后替它挑模式。

用户文本中`<SHORT>`、`<ANSWER_OPEN>`只是UTF-8字节，不会变成结构标记。short演算区为空，trace必须有证书；答案只允许有界规范整数、两个整数或NA。解析器可分段喂入，遇到重复模式、非法UTF-8、EOS后尾随内容等明确拒绝。监督不截断目标；当前最长完整输入280词元，故上下文定为512。当前完整目标最长130，后续等预算对照定为160，差异预算对照为short32/trace160。

## 5. 模型和两种状态

默认隐藏64，混合顺序S/A/S/S；每单元后一个8专用选2加1共享的MoE，专家中间宽96，无容量丢弃。S使用4头、头宽16、状态维16、B/C一组、宽4卷积；x/B/C卷积后生成选择性状态写入，D跳连后乘门，再RMSNorm。A使用4查询头、2KV头、头维16和固定RoPE。各层有独立状态，不从TurboS未公开层序猜出本排列。

|配置|参数数|对照含义|
|---|---:|---|
|hybrid|740996|3状态+1注意力，默认MoE|
|state|743856|4状态，其他主设置相同|
|attention|732416|4注意力，其他主设置相同|
|dense-compute|296580|混合；Dense宽288匹配每token三个激活FFN的主要矩阵工作|
|dense-parameter|738948|混合；Dense宽864接近总参数，仍差路由器2048参数|

核心递推输入a是离散衰减，X已乘delta；分块用有限乘积，不用负无穷表示重置，也不用除以累计乘积。块间顺序传入口状态，尾块按实际长度。该实现为可检查参考，块内构建矩阵和直接乘积不是高性能GPU内核。

每个S层保存卷积历史与矩阵状态；默认FP32 SSM，卷积跟激活dtype。完整模型推理缓存目前限定batch1、eval、非autocast，训练支持batch和mask/reset；CPU混合精度只在状态块做过算术检查。整缓存绑定请求/文档、模型、配置、词表、源码和摘要，先验证再产生新值。摘要用于发现损坏，不是不可伪造的认证。改变参数后须重算前缀，不能给旧缓存换标签。

## 6. 运行已经存在的检查

```bash
python labs/147-state-budget/check-protocol.py --out labs/147-state-budget/my-protocol
python labs/147-state-budget/check-reference.py --out labs/147-state-budget/my-reference
python labs/147-state-budget/check-state.py --out labs/147-state-budget/my-state
python labs/147-state-budget/check-model.py --data labs/147-state-budget/data-v1 --out labs/147-state-budget/my-model
```

前三个数据/协议程序只需标准库；reference/state/model神经检查使用PyTorch。实际固定环境Python3.13.7、Torch2.9.1+cpu、单线程，不安装或导入上游Mamba包。脚本可从其他工作目录以绝对路径执行，输出仍以调用位置解释。

核心36组比较FP32/64、长度1/7/12、块长1/2/5、重置/padding/零衰减及全部输入梯度；另有空序列和全padding身份检查。独立标量oracle对78坐标作156次有限差分目标计算，最大误差3.34e-12；整段Conv1d参考对卷积宽1/4核全部参数和输入梯度。完整模型核因果前缀、同行影响、左右/中间padding、重置、分块/缓存续接、分支、14种坏缓存拒绝无副作用、全部参数梯度和aux损失连接。原始JSON保留误差和计数，不把通过包装成质量提升。

## 7. 怎样解释状态容量与现有边界

最小反例是两段输入[1,2]和[0,3]，固定a=B=C=1。最后状态都是3，但第一个历史值不同；只看最后的总和无法恢复被压掉的信息。这个例子说明有限摘要与完整历史的区别，不据此断言任何训练后的SSM都无法做具体检索题。

三S层B1的FP32矩阵+卷积为16896字节，注意力再加每个有效历史词元256字节；12词元实测缓存19968字节、8个非共享存储。这里统计张量实际存储，不包括Python对象、权重、训练激活、优化器或分支副本。增加N、改变头宽、复制分支或使用FP32都要重新按项记账。

当前完成的是核心实现。训练checkpoint、生成中断文件和读隔离尚未实现，不要拿内存中可以续算就宣称磁盘恢复已验收。完整训练、RL和多GPU设计仍保留；默认没有云费用。公开版本仍要等待全书首版验收。

## 8. 自测与答案

1. D1出现时为什么不能立即reset？
<details><summary>查看答案</summary>同一道题可能询问D0和D1；两者只是题面中的命名空间。独立样本边界才需要隔离模型状态。</details>

2. 为什么生成auto时不能预先填入教师选择？
<details><summary>查看答案</summary>auto要测模型自己选择，模式是第一个被监督、生成和计费的token。预填教师选择会把自主选择偷换成强制模式。</details>

3. 只保存SSM矩阵而不存卷积历史会怎样？
<details><summary>查看答案</summary>下一词元的x/B/C取决于前面若干投影。卷积历史丢失会改变系数，即使矩阵相同也不能保持续算结果。</details>

4. padding的a应该是0还是1？
<details><summary>查看答案</summary>应为1并零写入、零输出，卷积和位置也不前进。a=0会丢掉有效历史，softplus(0)也不是零更新。</details>

5. 两个Dense控制为什么参数差很多？
<details><summary>查看答案</summary>一个对齐每词元激活的主要FFN工作，另一个接近所有存储的专家参数；共享加Top2与存储九个FFN是两本账，路由器另有参数。</details>

6. 一次梯度和缓存检查通过，能否称模型已经解对账本题？
<details><summary>查看答案</summary>不能。检查验证计算约定；解题质量要对冻结问题实际生成，再由独立解释器评分，并保留失败与消耗。</details>
''')
license=(R/'labs/146-mode-boundaries/LICENSE.md').read_text(encoding='utf8').replace('Lab146','Lab147');write(L/'LICENSE.md',license)
write(L/'SOURCES.md','''# 来源与原创改动

- [TurboS固定报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)：混合状态/注意力、输出预算和精度背景；具体层序/奖励等未公开处不补造。
- [Mamba2论文v1](https://arxiv.org/abs/2405.21060v1)：结构化状态空间对偶、分块计算、头与状态维度；沿用本书此前全文阅读。
- [Mamba2历史v2.2.2](https://github.com/state-spaces/mamba/tree/8ffd905c91d207f5c0cc84fc2a2fb748655094f0)与[当前固定源码](https://github.com/state-spaces/mamba/tree/e9594ce1c732d97440f0332fdc43170a2294dbfa)：同源投影、x/B/C短卷积、delta写入、门后RMS、缓存构造。上游Apache-2.0，作者Albert Gu/Tri Dao等；本包不复制或导入上游源码。

本实验代码、数据和解释器为本书原创。common辅助、FFN/TopK结构、RoPE和缓存校验思路改编自本书原创Lab145/146，继续保留项目许可；没有复制上游完整模型、数据或权重。state_core重新实现直接乘积与顺序块间状态传递，支持精确零、padding与尾块；state_block采用expand1、不分组RMS、独立FP32 SSM策略。A_log在[0,ln16]均匀初始化，即A幅值对数均匀，明确不同于上游A幅值均匀；delta按对数均匀目标作softplus逆初始化。

完整模型的S/A/S/S、字节协议、账本DSL、固定规则教师、独立解释器、可复算证书和缓存拥有者均为原创教学选择，不冒充TurboS/T1内部实现。主控制去掉Lab146的q/k额外归一化，使用明确头维与固定RoPE；这一选择计入参数公式。闭源模型的性能及成本不能由这些小算例推出。

source-contracts.json记录本批采用源身份和实际实现差异；详细阅读与有界源执行在research/reading/hunyuan-turbos-code-v1.md。当前目录仍是Lab147核心阶段，完整训练、生成和包外全流程完成范围由后续验收继续登记。
''')
source=json.loads((P/'acquisition.json').read_bytes());selected=[x for x in source['sources'] if x['path'].endswith(('mamba2.py','ssd_minimal.py','layernorm_gated.py'))]
put(L/'source-contracts.json',{'kind':'state-budget147-adoption-v1','current_mamba_commit':source['commit'],'historical_mamba_commit':'8ffd905c91d207f5c0cc84fc2a2fb748655094f0','selected_sources':selected,'upstream_code_imported':False,'upstream_code_distributed':False,'kernel_performance_reproduced':False,'original_differences':['expand1','functional immutable caches','direct finite products and ragged chunks','explicit packed-sample reset distinct from ledger ID','FP32 SSM independent of convolution dtype','log-uniform A magnitude initialization','strict adaptive byte protocol','rule teacher and original ledger worlds']})
for check in json.loads((L/'model-check-v1/results.json').read_bytes())['checks']:
 if check['name'].startswith('config_'):
  directory=L/'configs';directory.mkdir(exist_ok=True);put(directory/(check['name'][7:]+'.json'),check['config'])
text=(P/'experiment-design.md').read_text(encoding='utf8')
text=text.replace('> 完整实验设计，尚未实现Lab147。当前已完成原文研究、仿射/资源算术，以及采用Mamba2构造的有界CPU小张量与随机状态块检查；没有训练语言模型、运行GPU或模型API。研究脚本在本目录，最终采用cpu-contracts-v3.json。目标是理解混合状态和自主预算，不声称重建TurboS闭源系统。','> 完整实验设计；Lab147核心数据、独立解释器、三模式协议、原创混合模型和必要CPU检查已实现。训练/生成CLI、中途落盘恢复、实际答案读隔离、独立生成评分与完整Lab包仍待接入。当前0优化更新，没有解题质量结果；多GPU与完整训练保持设计。')
text=text.replace('上下文256','上下文512').replace('输出上限128','输出上限160').replace('短32/长128','短32/长160')
text=text.replace('数据文件计划分为worlds、public-problems、answers、train和validation。','数据文件已分为worlds、public-problems、answers、train和validation。每题short/trace/auto三模式，6144题18432样本，训练11520条、验证2304条；固定1024对账本按完整事件世界去重。')
text=text.replace('缓存需保存每层SSM、卷积历史、注意力KV、位置、文档ID、请求ID、参数/配置/词表/源码身份。padding不更新任何缓存；新文档在处理该词元前重置SSM、卷积及相应KV。','缓存保存每层SSM、卷积历史、注意力KV、位置、文档ID、请求ID、参数/配置/词表/源码身份。题面内D0/D1是同一问题的两个账本，不能因此重置；reset只表示新的独立样本边界，在该位置清SSM、卷积和相应KV。padding不更新缓存值和有效位置，物理cursor仍记录接收的输入宽度。')
text=text.replace('Lab147仍须核原创整段、逐步、1/2/不整除长度分块、padding、文档重置及所有参数梯度；该实现尚不存在，不能沿用本次通过数。','Lab147原创核心已核36组整段/不整除分块与padding/独立样本重置，78坐标独立有限差分，两种整段卷积参考；完整混合模型已核因果/缓存/边界和全部参数梯度。训练/生成落盘恢复与完整学习实验仍待实现，不能沿用源检查的通过数。')
text=text.replace('具体参数数目必须实现后逐项计数，当前不预报一个精确总数。','实际参数为混合740996、纯状态743856、纯注意力732416、Dense计算对照296580、Dense参数对照738948；差额和初始化分布写入源码/来源说明，不称严格同参数。最长监督输入280、目标130，故上下文512、等输出预算160，避免初稿256/128截断目标。')
text=text.replace('Lab147的数据、协议、小模型、缓存、训练/生成恢复与包外验收仍须实现。','Lab147数据、协议、小模型和内存缓存核心已实现；训练/生成恢复、实际读隔离、独立评分及完整包外验收仍须接入。')
text=text.replace('下一直接落实Lab147原创便携实现和必要CPU检查','下一接入Lab147训练/生成中断恢复、独立评分/读隔离和完整便携验收')
write(L/'training-design.md',text)
print({'docs':'README8sections6answers, complete8sectiondesign, sources/license,5configs','source_dependencies_copied':False})
