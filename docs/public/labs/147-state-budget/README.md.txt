# Lab147：状态怎样续接，回答预算怎样选择

## 1. 同一道题里保留两份账本

甲账本写着A仓有3件，乙账本也有A仓，却有7件。问两份账本的A仓分别有多少，模型必须同时保留它们；读到乙账本不能清空甲账本。这里的账本ID是题目内容。模型的reset只用于拼在一起、彼此独立的样本，遇到reset才清空卷积、SSM和对应注意力历史。

本目录已实现原创数据、独立解释器、三模式协议、五种模型对照、训练/生成与检查点、独立评分和恢复检查。固定CPU短运行完成6次更新；连续6与2+4恢复的完整状态一致。它用于检验实验链条，18次真实生成仍全部未解析成功、未答对，不能声称已经学会解题。完整三seed训练、RL与单至八GPU实验设计见[training-design.md](training-design.md)。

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
python labs/147-state-budget/check-model.py --data labs/147-state-budget/data-v2 --out labs/147-state-budget/my-model
```

build-data、check-data、check-protocol只需标准库；reference/state/model神经检查使用PyTorch。实际固定环境Python3.13.7、Torch2.9.1+cpu、单线程，不安装或导入上游Mamba包。脚本可从其他工作目录以绝对路径执行，输出仍以调用位置解释。

核心36组比较FP32/64、长度1/7/12、块长1/2/5、重置/padding/零衰减及全部输入梯度；另有空序列和全padding身份检查。独立标量oracle对78坐标作156次有限差分目标计算，最大误差3.34e-12；整段Conv1d参考对卷积宽1/4核全部参数和输入梯度。完整模型核因果前缀、同行影响、左右/中间padding、重置、分块/缓存续接、分支、14种坏缓存拒绝无副作用、全部参数梯度和aux损失连接。原始JSON保留误差和计数，不把通过包装成质量提升。

先运行下面的小规模训练，再生成并独立评分；每个输出目录都要是新目录。`--batch-questions 2`表示2道题各取3种模式，即每次更新6个样本。

```bash
python labs/147-state-budget/train.py --data labs/147-state-budget/data-v2 --out labs/147-state-budget/my-train --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2
python labs/147-state-budget/generate.py --data labs/147-state-budget/data-v2 --checkpoint labs/147-state-budget/my-train/checkpoint.pt --out labs/147-state-budget/my-generated --limit 6 --max-new 160
python labs/147-state-budget/evaluate.py --data labs/147-state-budget/data-v2 --samples labs/147-state-budget/my-generated/samples.json --out labs/147-state-budget/my-score
python labs/147-state-budget/estimate.py --out labs/147-state-budget/my-estimate
```

train只读训练和验证文件，generate只读公开题面；实际审计子进程已封锁答案/世界文件，先确认封锁生效，再执行训练与生成且没有触发受保护读取。独立evaluate才读取答案并用oracle重新计算。训练loss先对每样本目标词元平均，再对样本平均，不能让长证书仅凭更长就占更大权重。

训练加`--stop-after 2`在第2次更新后保存；恢复时指定原checkpoint、相同总计划6和其他设置，把输出改到新目录并去掉stop-after。生成加`--stop-after 163`按累计输出词元停下；原运行中此时完成第一个请求、第二个请求生成3词元。加`--resume .../generation.pt`接着跑，冻结输出与连续生成同字节。这里验收的是明确保存边界，未承诺任意断电前最后一个词元都已落盘。

检查点保存模型、优化器、完整计划、游标、RNG和验证历史；生成还保存请求顺序、卷积/SSM/KV、解析器和独立采样RNG。身份或关键状态损坏会拒绝，已核29种训练和25种生成变异。校验还区分可能从未激活的专家与始终参与计算的参数；后者缺失Adam状态不能静默当新优化器。`.pt`留在本地并记录哈希，便携包用确定配方重建，不分发上游权重。

## 7. 怎样解释状态容量与现有边界

最小反例是两段输入[1,2]和[0,3]，固定a=B=C=1。最后状态都是3，但第一个历史值不同；只看最后的总和无法恢复被压掉的信息。这个例子说明有限摘要与完整历史的区别，不据此断言任何训练后的SSM都无法做具体检索题。

三S层B1的FP32矩阵+卷积为16896字节，注意力再加每个有效历史词元256字节；12词元实测缓存19968字节、8个非共享存储。这里统计张量实际存储，不包括Python对象、权重、训练激活、优化器或分支副本。增加N、改变头宽、复制分支或使用FP32都要重新按项记账。

当前采用data-v2与bytes147-v2。补查发现原版缺初始余额范围检查，且错误拒绝合法合计±100；现分别在事件前检查[-50,50]初始值、允许[-100,100]规范答案。五份样本JSONL与原版同字节，变化在验证合同和manifest身份；旧记录与旧核心包保留。

相同上限160的18请求实际输出1818词元：short638、trace637、auto543；差异预算short32/trace160输出1377：184/621/572。两次均0正确、0可解析，自主模式六次都没有生成合法选择。上限由可见模式决定，坏协议也不从分母删除。差异预算改变了共享随机流消耗，后续请求不保证相同抽样轨迹；这些数字是两个诊断运行，不能归因为纯预算效应或闭源模型能力。

六道题来自同一世界；世界级bootstrap虽有输出，但单世界区间不能代表泛化置信度。timings.json记录实际模型调用和采样分量，不是包含分词/传输/文件加载的端到端首词元延迟；并行诊断进程的耗时不作速度基准。正式速度研究按完整设计控制预热、设备同步、进程与token-ready测点。

当前采用runtime-source-v2：补查发现旧校验允许缺优化器状态、负二阶动量和缺验证历史，修正后重跑；v1原源、权重哈希、输出和日志保留，v1/v2模型与训练日志仍一致。完整三seed学习、RL和多GPU保持完整扩展设计；默认没有云费用。公开版本仍等待全书首版验收。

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
