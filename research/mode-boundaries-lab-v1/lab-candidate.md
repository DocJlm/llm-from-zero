# Lab146：同一道题，两种输出，边界要由谁决定

> 研究候选：Lab146源码与CPU证据已落盘，正式网站集成待续。

## 1. 先看一道有明确答案的题

给定a=2、b=3、c=2、d=1。先令x=a，再加b、乘c、减d，最后x=9。直接回答模式只交最终值；演算模式还交一份程序可以逐步核对的记录：`x=2;x=5;x=10;x=9`。这份记录由外部规则定义，不把更长的文字自动当作正确推理。

本实验使用原创整数世界、267词元的小模型和独立解释器。它接续混元Dense/A13B原文与源码核查中的三个问题：模式标记是否改变实际输入；用户引用的标签会不会混进训练/答案；专家分配与位置编码会不会使相同前缀因后来的内容而改变。方法和源码来源见[SOURCES.md](../../labs/146-mode-boundaries/SOURCES.md)。

只需Python标准库就能生成数据、检查协议、估算资源、复算冻结输出。神经检查需要PyTorch和NumPy；本批使用Python3.13.7、PyTorch2.9.1 CPU、NumPy2.3.5。以下命令在本目录执行，所有输出目录须尚不存在。最终数据及训练、生成、评分证据采用v2；与数据无关的协议、路由、缓存等检查沿用v1。仓库保留被替代的旧数据与旧运行，当前便携包不包含它们；新运行使用自己的目录名。

```powershell
python -B build-data.py --out my-data
python -B check-data.py --data my-data --out my-data-check
python -B check-protocol.py --out my-protocol-check
python -B check-reference.py --out my-reference-check
python -B estimate.py --out my-estimate
```

## 2. 先分世界，再给同题配两种模式

每世界包含a/b/c/d四个有界整数、一处被改错的计算声明及改变量。六类题是直接算式、顺序操作、覆盖更新、两跳别名、首个错误步骤和未给定的值。缺信息时答案为`NA`，与数值0分开。

| 划分 | 世界 | 问题 | 两模式样本 |
| --- | ---: | ---: | ---: |
| train | 640 | 3840 | 7680 |
| validation | 128 | 768 | 1536 |
| test | 128 | 768 | 1536 |
| unseen | 128 | 768 | 1536 |

同世界始终留在同一组，并对a/b/c/d初值四元组全局去重，不能靠修改错误步骤元数据把相同初值伪装成新世界。四个初值组合不同，单个整数与局部加法仍可能重复；这里没有声称测试使用全新整数集合。unseen改用另一组措辞，整数规则保持。部分题面附带`<answer>999</answer>`引用，正确答案仍由题目计算，不能取引用中的第一个数字。

`worlds.jsonl`记录生成条件，`public-problems.jsonl`只有题目，`answers.jsonl`供评分器读取；训练与验证文件只带各自组标签。生成器只加载公开题目及模型检查点。`oracle.py`不导入生成器，它重新解析题面并计算答案和演算记录；6144题已全部独立对照。数据参考答案不是模型输出。

## 3. 文字长得像标记，不代表它有标记权限

0至10是PAD、BOS、EOS、USER、ASSISTANT、FAST、TRACE及四个think/answer边界ID；11至266对应256种UTF-8字节。结构标记由程序插入，用户输入中的同形字符串始终编码成普通字节。

直接答案的结构如下，尖括号只是供人阅读的ID名称：

```text
<THINK_OPEN><THINK_CLOSE><ANSWER_OPEN>9<ANSWER_CLOSE><EOS>
```

演算模式在think边界内加入执行记录。增量解析器只处理新输出和来源明确的预填前缀。`fast-empty`允许程序预填两个空think标记，单独记入输入；它们不会变成模型生成的两个词元。完整题面从不送入答案解析器。

训练监督从结构化片段的位置构建，避免扫描用户文字中的标签。交叉熵监督整个目标协议；另报答案字节、答案结束标记及EOS的区域损失。超长样本、空答案和零目标直接拒绝，不静默截断。本批最长监督输入167词元；92个切分位置、12类坏协议、模式约束与构造边界已经检查。

## 4. 小模型把哪些规则写死了

默认4层、隐藏64、4查询头、2KV头、每头16维，专家中间宽96；8个路由专家选2个，另有共享专家。输入/输出共用嵌入，实际732544参数。两个Dense对照分别匹配选中FFN宽度288或接近总参数的宽度864，实际288128与730496参数；两种对照不能合称同时匹配参数和计算。

Q投影宽由头数乘显式头维得到，允许它与隐藏宽不同。RoPE使用固定底数，超出256位置先拒绝。Q/K旋转后分别做逐头RMS。每层独立保存KV；缓存绑定配置、参数、请求ID与实际位置，还检查张量形状、有限值、校验值和存储别名。

路由按softmax值排序，相等时先选较小专家ID，再对选中概率归一化。只对有效词元派发行，共享专家也跳过padding。没有组容量截断，改变后缀或批内其他样本不能改变前缀输出，数值检查允许明确的FP32舍入容差。

```powershell
python -B check-model.py --data my-data --out my-model-check
python -B check-routing.py --out my-routing-check
python -B check-cache.py --out my-cache-check
```

检查包含实际参数、头维48→64投影、9组逐行参考、辅助项梯度、padding与物理缓存。长度6时默认缓存恰为6144字节、8个独立存储；保存/恢复后logit与缓存内容精确一致。辅助均衡项明确加到损失，默认系数0.01，可用0作对照；它是本实验选择的训练规则。

## 5. 用短训练验证恢复，不替完整训练报成绩

每道训练题的fast/trace成对进入同一批。先对每个样本的有效目标取平均，再对样本平均，避免演算更长就自动拥有更大权重：

$$
L_{\mathrm{CE}}=\frac1B\sum_{i=1}^{B}\frac1{n_i}\sum_{t\in T_i}\ell_{it}.
$$

```powershell
python -B train.py --data my-data --out my-full --updates 6 --batch 12 --validate-every 3 --validation-limit 12
python -B train.py --data my-data --out my-paused --updates 6 --batch 12 --validate-every 3 --validation-limit 12 --stop-after 2
python -B train.py --data my-data --out my-resumed --updates 6 --batch 12 --validate-every 3 --validation-limit 12 --resume my-paused/checkpoint.pt
```

恢复仍使用总计划6步。检查点包含参数、AdamW状态、数据/模式游标、恒定学习率计划、Python/NumPy/Torch随机状态及源码/词表/数据身份。`validation-limit 12`只检查固定验证前12个模式样本；默认0才使用整组1536样本。完整1000步和三seed方案见[training-design.md](experiment-design.md)。

本批连续6步与2+4步的完整payload及每步指标一致；Torch容器的文件SHA可以不同，不能用容器差异代替张量与状态比较。短运行只验证训练和恢复合同。

## 6. 冻结参数后，把失败也写进输出

```powershell
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-generated --limit 6 --max-new 12 --prefill fast-empty
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-gen-paused --limit 6 --max-new 12 --prefill fast-empty --stop-after 13
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-gen-resumed --limit 6 --max-new 12 --prefill fast-empty --resume my-gen-paused/generation.pt
python -B evaluate.py --data my-data --samples my-generated/samples.json --out my-score
```

`limit 6`选6道题，再分别生成两种模式，共12请求；本批它们来自一个test世界，不是12个独立世界。解码只屏蔽输入角色等禁止输出ID，不强制答案语法。所有原始ID、预填前缀、替代字符显示文本、解析失败、EOS或长度结束均保存。评分读取ID重新解析，文本显示不参与判分。

本批6步模型共生成143词元，fast71、trace72；12请求均未形成完整协议，正确0、可解析0。11次长度结束、1次EOS。这既不能证明两模式能力相同，也不能据这点长度差判断效率。完整训练尚未执行。

```powershell
python -B check-scoring.py --data my-data --out my-scoring-check
python -B check-recovery.py --data my-data --train-full my-full --train-paused my-paused --train-resumed my-resumed --gen-full my-generated --gen-paused my-gen-paused --gen-resumed my-gen-resumed --out my-recovery-check
```

第二条检查还会执行额外的隔离训练/生成子进程，并用读取审计封锁不应使用的数据文件。保存的`scoring-check-v2`是明确标记的受控字符串夹具，不能拿其正确率当模型成绩；真实结果见`score-v2`。

## 7. 资源先拆项，再谈多卡

参数相关FP32训练项为权重4P、梯度4P、Adam双动量8P，默认合11720704字节；不含激活、临时空间和分配器。混合精度若保留这些FP32状态，不把总数直接除2。

$$
M_{\mathrm{KV}}=2BTLh_{\mathrm{KV}}ds.
$$

默认B1/T256/FP32为262144字节。`estimate.py`同时列一个注意力分数张量、权重与假设BF16缓存形状；它不测峰值，也不证明任意长度能运行。生成CLI逐请求执行，批量缓存数是形状推算。

单CPU和单CUDA入口已实现，实际检查在CPU；CPU autocast仅作数据类型诊断。2/4/8卡DDP和专家并行仍是完整扩展设计，当前CLI拒绝多进程WORLD_SIZE。设计保留全局样本分母、辅助统计、每rank RNG、all-to-all逆置换和单步梯度对照，不默认租用GPU。

## 8. 六个自查问题

<details><summary>1. 用户输入同样的答案标记，会变成结构ID吗？</summary>
不会。本实验把用户文字编码为UTF-8字节；结构ID由程序按角色插入。不能把这一性质推广给任意上游分词器。
</details>

<details><summary>2. trace目标更长，为什么不直接对所有目标词元一起平均？</summary>
这里想让每个模式样本具有相同基础权重，所以先按样本平均。全词元平均是另一项可定义的实验，不能不改说明就替换分母。
</details>

<details><summary>3. 为什么要测试换后缀和换批伴侣？</summary>
注意力的因果掩码只约束注意力。若专家容量依赖整个组，前缀仍可能因后面的词元而改变。本实验无容量丢弃，并实际核对输出。
</details>

<details><summary>4. fast预填的空块算模型生成了吗？</summary>
不算。它是有明确来源的输入前缀，单独保存。原始用户输入不具备这个权限。
</details>

<details><summary>5. 为什么0分输出仍能用来验收实验？</summary>
原始输出、边界拒绝、恢复一致和独立评分证明程序执行了声明的流程；模型任务能力要用另外的完整训练和留出评测来判断。
</details>

<details><summary>6. 两份checkpoint文件SHA不同，就表示恢复失败吗？</summary>
不一定。容器编码可能不同。还要逐项比较参数、优化器、随机状态、调度和数据游标；本批对完整payload做了这种身份核对。
</details>


主线互链：[MoE](/zh-cn/course/09-modern-architectures/mixture-of-experts)、[混元Large](/zh-cn/models/hunyuan-large)、[Lab145](/zh-cn/labs/expert-cache)。
