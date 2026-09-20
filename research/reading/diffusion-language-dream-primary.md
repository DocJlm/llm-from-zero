# Dream 7B 原始资料通读与实现证据

2026-09-20，`/root/olmo_lab_review`。本记录供911扩散语言模型章节与未来Lab52使用，属于研究交接，不是已完成的章节或实验。

## 身份与真正阅读范围

- 论文：[Dream 7B，arXiv:2508.15487v1](https://arxiv.org/abs/2508.15487v1)。固定PDF SHA256 `461f5ac618e86dd398af3662958178c3c243ee97b7e5ee9c20f5ed6399107a0d`，17页TXT全部逐页读完，17页完整PNG全部查看；图1—7、表1—2均直接核图。**这个版本没有附录**：p11进入参考文献，p17结束。逐页观察、文本与图片身份见 `diffusion-language-dream-ledger.json`。
- 日期分开：PDF封面写2025-04-02；arXiv v1提交日期为2025-08-21，已现场打开其元数据页核对。不要把两者混写成同一个首次发表日期。
- GitHub固定提交 `DreamLM/Dream@31f94a60d187e3fd481fee3bbc2c732eb94a879c`。全文读README、`src/diffllm/gen_utils.py`、SFT数据文件、SFT YAML、两份examples、token-control demo、三份eval shell脚本；大trainer与eval.py只读台账记录的精确范围，**未称整个repo通读**。
- 从固定GitHub README确认官方HF仓库，再由公开API锁定 `Dream-org/Dream-v0-Instruct-7B@05334cb9faaf763692dcf9d8737c642be2b2a6ae`。只补取模型卡、config、generation config、generation_utils、modeling_dream五个文本。完整读采样器464行及模型824行。未下载权重/tokenizer，未执行`trust_remote_code`，未导入这些上游模块。
- 这些公开代码快照不是论文580B训练运行的确切代码身份；最新SFT示例不能自动补成论文没公开的预训练配置。

关键源码身份：

| 文件 | SHA256 | 阅读范围 |
|---|---|---|
| GitHub `src/diffllm/gen_utils.py` | `ff0b102804ca69741a4affb9d6b825bf2fd76f3099dff0e78cc5519e3ee482cb` | 全110行 |
| GitHub `src/trainer/fsdp_sft_trainer.py` | `60785434cd259382fc857dd3788abc66f76a61bd177c8796ad70bdb45ab611a6` | 93—112、524—590、722—869 |
| GitHub `src/trainer/sft_dataset.py` | `8b0590b3cadaec6f7d556764cf1ee1a41d9ec8faba9ea6b029cbaf5ac2d5e794` | 全255行 |
| GitHub `eval/eval.py` | `8d964a5126a71ad8cdbfea034339709d9a4e50ec59c9bf12cfcb04349351c428` | 1—60、160—180、256—289、318—396、453—524 |
| HF `generation_utils.py` | `7f8ad01484898946b3c9c9d5ebc85e5ac726061d0fa7b4a522c4b8110c13a921` | 全464行 |
| HF `modeling_dream.py` | `3166e789f0d69beb1f4fbdee2317953d1c1c3b9bc21479b109afc5dd059de5b3` | 全824行 |
| HF `config.json` | `11afc7fe7a1881e73dcd70cca6868aaaf8eb89ad45ea5fc6426c3fb82dec9340` | 全36行 |

其他完整文件的身份与固定URL也在台账，避免这里重复17份SHA。初次无界目录/manifest打印被截断，不算阅读；随后所有上述阅读均以有界完整输出完成。LICENSE打印曾截断，不声称许可全文通读；所取源文件保留Apache2.0头，原始快照不提交。

## 1. 先把 Dream 放在正确的位置

Dream-7B不是从随机参数开始训练的7B扩散模型。p4—6说明它从 **Qwen2.5-7B** 权重初始化，保持架构、预测位置对齐，再改用双向上下文和扩散式监督。额外训练语料约580B token，表1四舍五入为0.6T：一般文本主要来自Dolma v1.7，代码来自OpenCoder，高质量文本/数学来自DCLM-Baseline。论文没有给三者精确配比、去重阈值、各阶段训练日程和完整预训练运行配置。

论文将0.6T与LLaDA从零训练2.3T相比，说新增训练数据约为四分之一。课程必须注明：**这里比较新增扩散训练量，Dream还继承了Qwen既有预训练。** 它不能证明得到Dream的全部知识只用了0.6T，更不能证明总GPU成本只需四分之一。表1也列Qwen2.5-7B的18T，不能把这部分历史抹去。

p6、p7：SFT使用约1.8M指令—回答对，来自Tulu3与SmolLM2，训练3epochs；只破坏回答，prompt保持干净。本文没有Dream RL阶段。表2对比中Qwen2.5与Llama3标作SFT+RL，训练条件不同，不能把最终分数差归因于单一生成范式。

现有示例 `examples/prepare_tulu3.py:25` 实际选取Tulu3前10000条；`run_sft_tulu3.sh` 用Base权重、2048长度、CART、lr=2e-6、microbatch/GPU=8、3epochs。这是可读的SFT起点，不是完整1.8M数据复建，更不是580B预训练配方。

## 2. “预测下一位置”不等于“只能看左边”

论文p4图2/§4.1：保留AR模型的shift，原隐藏状态$h_i$用于预测$x_{i+1}$。同时把causal attention改成full attention。这两个改动控制不同问题：前者决定哪个输出行对应哪个目标；后者决定隐藏状态能读到哪些输入位置。

实际训练 `fsdp_sft_trainer.py:763–790` 把有效位置mask做外积，形成双向注意力允许表，然后用

```text
aligned_logits = concat(logits[:, :1], logits[:, :-1], dim=1)
```

对齐原位置labels，再只保留被mask目标。长度5时输出来源行是`[0,0,1,2,3]`；位置0属于边界约定，常规有prompt/BOS时不对它计loss，不能无解释推广到空prompt。

推理采用同样shift：[固定HF采样器411—412行](https://huggingface.co/Dream-org/Dream-v0-Instruct-7B/blob/05334cb9faaf763692dcf9d8737c642be2b2a6ae/generation_utils.py#L411)。模型内部不会替外部训练器自动做这项对齐；`DreamModel.forward`直接输出各位置logits，外部路径决定如何shift与计分。

双向注意力的实证源码锚：[模型424—430行](https://huggingface.co/Dream-org/Dream-v0-Instruct-7B/blob/05334cb9faaf763692dcf9d8737c642be2b2a6ae/modeling_dream.py#L424)调用SDPA并写死`is_causal=False`；每层453行直接构造`DreamSdpaAttention`。看见类名“Decoder”或LoRA配置“CAUSAL_LM”，都不足以判定实际注意力方向。

给新手的合适例子是“我想去[MASK]看海”：被遮住的目标不能从自己的原词直接抄答案，但模型可以读到右边仍可见的“看海”。不同训练样本会遮住不同位置，最终在全mask或部分mask的画布上逐步补全。不要说训练时永远看不到右边，也不要说它能看到仍被遮住位置的真实答案。

## 3. 破坏过程、基础损失和 CART 必须分开

### 3.1 前向mask和基础目标

论文p3—4，线性保留率$\alpha_t=1-t$，$t\in(0,1)$。给定原文本，各个可破坏位置独立地以概率$t$变成MASK，以概率$1-t$保持原词。SFT中可破坏位置只含回答。固定GitHub `gen_utils.py:5–46` 的`q_sample`直接实现这一行为，返回被破坏位置表以决定loss域；没有把高斯噪声加在token编号上。

基础式3是masked-only CE加时间权重，线性保留率对应$1/t$。课程可以选固定有效token数$N$做显式尺度归一化：

$$
L=\mathbb E_{t,M}\left[\frac1N\sum_i\frac{M_i}{t}\,(-\log p_\theta(x_i\mid x_t))\right].
$$

这里$M_i$是是否被遮住的指示量，不是整段句子的掩码数量。固定分母与随机分母有不同意义。后者的分母会随抽样结果改变，并且可能为零。

论文的两处字面不一致不要写进课文：p3把前向$t=T$写成“fully denoised”，按上下文应是完全被破坏；p4先写$w(t)\in(0,1]$，紧接着给$1/t$，后者在$t<1$时大于1。可以在维护记录说明，读者正文直接讲正确方向与正权重范围，不写成整章勘误。

### 3.2 CART是利用可见上下文重新加权

p5式4/5与图3。若几何分布定义为$\mathrm{Geo}(p,k)=p(1-p)^k$，则被遮位置$j$的权重是

$$
w_j=\frac12\sum_{i:x_{t,i}\ne\mathrm{MASK}}p(1-p)^{|i-j|-1}.
$$

只在$j$被mask时使用，因此$i=j$不会贡献。`fsdp_sft_trainer.py:93–112`建立对称距离矩阵、对角线置零；802—818行用可见位置向量乘矩阵。邻近可见token贡献较大；$p$小使距离衰减更慢，但有限长度下$p\to0$还会使绝对权重缩小，不能只说“变成均匀权重1”。

特别需要避免两个混淆：

- 这段实现沿用原`q_sample`，之后替换loss权重；它没有按CART权重再次决定每个token是否被mask。
- CART不是这里已经证明与标准ELBO等价的$1/t$改写。论文把式4称作可灵活设计的权重形式，未给这项替换的完整ELBO等价推导，也没有单独的CART消融表。不能把表1总体提升都归因于CART。

原创六位置算例，clean位置为0、2、5、$p=.1$，masked位置1/3/4权重分别为`.13645/.1355/.13145`，已由标准库脚本独立算出。整段全mask时没有可见项，CART几何和为0。SFT有可见prompt通常不同于这个无条件边界；未来Lab必须分开测试。

### 3.3 公开 SFT 实现采用另一种分母

`fsdp_sft_trainer.py:798–831`支持original=`1/t`、linear=`1-t`、cart，以及常数权重；最终却除以**当前微批次实际被mask位置数**。它不是上面的固定$N$版本。837—855行再按微批次数简单平均。面向不等有效目标数的微批次，这不保证等于完整批次按目标数归一化的梯度。

独立枚举例子：两个目标的固定CE为`.7/1.3`，$t=.25$。遍历4种mask，固定分母$N=2$且保留$1/t$，期望为1；改为除mask数、空mask定义成0，期望为1.75；再条件于至少一个mask，期望为4。三个目标不是同一个东西。上游当前分支没有显式处理“整个微批次抽到零mask”的分母保护；本轮只做源码判断和数学对照，没有运行上游训练、没有据此声称其实际训练产生NaN。

## 4. 完整采样器的实际行为

固定HF `generation_utils.py`是已全文读完的真实推理实现，以下不是从README猜测。

### 4.1 时间步与揭示概率

388行在给定输入后补到固定`max_length`，新增位置初始全部MASK。405行使用`linspace(1, eps, steps+1)`，默认`eps=.001`。每轮对当前整段做一次前向，shift，再只取仍为MASK位置的logits。

`origin`在421—426行采用$1-s/t$决定每个仍遮住的位置本步是否揭示；最后一轮改成1。对线性吸收过程，给定一个位置在时刻$t$仍被mask，其时刻$s<t$仍被mask的概率是$s/t$，所以这个揭示概率有直接来源。被选中位置再从预测分布取词。温度0是argmax；正温度先缩放logits，经top-p/top-k筛选后抽样。最后强制转移不等于严格求解每个时间步的精确逆分布。

`maskgit_plus`/`topk_margin`/`entropy`先为当前所有mask位置提出词，再分别用候选词概率、最高与次高概率差、负熵排序，决定先揭示哪些位置。`alg_temp`控制位置选择的随机性，与词分布temperature不是同一个参数。源码`maskgit_plus`在正temperature时confidence是**抽中词**的概率，不能总写成最大概率。

共同转移数来自`int(平均剩余mask数 * (1-s/t))`，最后一步取平均剩余数。`max_new_tokens/steps`因此只是平均量级，不能断言每一步都恰好这么多。原创算例$L=7,S=4,\epsilon=.001$、各行剩余数相同、每次产出非MASK时，按标量公式得到`[1,1,2,3]`。

### 4.2 已填位置、批量与特殊token

默认等长新输出、identity hooks、模型不再次选MASK时，采样器从剩余MASK位置中逐步揭示，已经填好的普通词不再被主动改写。教程不宜概括为“每一步都把全部已经写好的词重新修一遍”。它仍会重新计算这些位置的隐藏状态，所以与只做一次独立填空也不同。

共同转移数还有适用条件：它是按batch平均mask数算的，随后每行都取同一个k。如果两行剩余mask分别1和3，最后共同k=2，少mask行会被迫选到固定位置，多mask行还留一个mask；源代码的中间`x_`在固定位置为MASK，选到它还会抹掉已有词。这是从436—450行重构的确定性索引反例，本轮没有运行上游采样器。未来原创Lab应按**每一行**计算k并只在可改位置中选，不能照搬为任意模板/不同mask数batch的通用保证。

采样器也没有主动把MASK词表项的logit设为负无穷；因此“不再留下MASK”的保证应注明词表候选约束或最后检查。EOS在配置准备中登记，但主循环没有EOS终止条件；会跑设定的全部步数。demo/eval在解码后按EOS文本截断。这与AR遇到EOS立刻结束不同，也影响速度比较口径。

### 4.3 Padding、位置与固定后缀

若attention_mask里含0，390—400行先给新增生成位置补1，根据cumsum构造位置号，再把一维有效位做外积为`[B,1,L,L]`布尔允许表。PAD行/列不能作为正常上下文。没有PAD时用字符串`"full"`，SDPA分支把非Tensor mask视为None并保持`is_causal=False`。

训练端的“padding”不是同一语义：`SFTDataset._tokenize_static:135–175`把不足max_length的尾部补为pad_token_id，但attention_mask补的是1，loss域只清掉prompt，尾部也参与可mask训练。`q_sample`还有可选的连续尾部EOS整体同揭示/同遮住分支。这种尾部结束token训练约定，不能与推理时真正屏蔽的批量左PAD混为一谈。tokenizer未下载，本轮不额外推断模板终止词或词表所有特殊串。

HF config记录BOS/EOS/PAD均为151643，MASK为151666；这是模型配置值，不等于已经审过完整chat template。`demo_token_control.py:23–27`通过每一步hook把末尾强制写成给定句子；该例证明有固定后缀的接口，不证明每次前文都自然、连贯、满足其他约束。正式Lab应分别测试固定位置保持、有效上下文可见、输出语义质量，不能拿接口成功代替质量证据。

### 4.4 CFG与KV

完整HF采样器里没有CFG分支，不能把LLaDA采样器的CFG参数直接介绍成Dream `diffusion_generate`支持。GitHub评测wrapper的 `get_logits:342–358`另有似然评分用的条件/无条件batch拼接分支，默认倍率1，不启用。该分支引用`self.cfg`而已读初始化保存名为`classifier_free_guidance`；属于需要另行核查后才可推荐的路径，本轮未运行、不据此扩写可用功能。

模型config虽为`use_cache:true`且底层有DynamicCache代码，但采样循环411行每次只传整段x/attention/positions，不接收或传递上一轮past；模型最终返回MaskedLMOutput，也不返回可供此循环复用的past。因此只能说**这个采样器未实现跨去噪步骤的KV复用**。每轮输入与双向隐藏状态在变化，把旧KV直接当AR前缀cache复用一般会失效。不能据一个config开关说Dream已具备AR相同的增量解码成本，也不能泛化说所有扩散模型绝不可能缓存。

## 5. 实验结果能支持到哪里

论文p7表1：Dream/LLaDA/Qwen2.5/Llama3带星号，作者说明使用同一评测协议；Mistral与DeepSeek列不是同一个星号组。括号为few-shot数量，具体任务要连同shot一起写。关键比较：

| Base指标 | Dream7B | LLaDA8B | Qwen2.5-7B | Llama3-8B |
|---|---:|---:|---:|---:|
| MMLU，5-shot | 69.5 | 65.9 | 71.9 | 63.5 |
| GSM8K，8-shot | 77.2 | 70.9 | 78.9 | 55.3 |
| HumanEval，0-shot | 57.9 | 32.9 | 56.7 | 35.4 |
| Countdown，8-shot | 16.0 | 13.2 | 6.2 | 3.7 |
| 4×4 Sudoku，8-shot | 81.0 | 46.0 | 21.0 | 0.0 |
| Trip planning，2-shot | 17.8 | 16.4 | 3.6 | 8.7 |

这是值得讲的规划任务观察，不能上升为扩散在所有规划问题上必然优于AR的定理。p9图5随着难度增加，所有模型都有失败；Dream超过DeepSeek-V3-671B(0324)是部分条件，例如Countdown3，不是总能力比较。图6是少量生成样例，没有随机采样误差条。

p7表2也保留明显能力缺口：Dream-Instruct vs Qwen2.5-Instruct，MMLU67.0/76.6、GSM8K81.0/91.6、MATH39.2/75.5、HumanEval55.5/84.8、IFEval62.5/74.7。不能只挑Dream较好的规划指标，写成它全面赶上同规模最好AR。

p8图4的控制实验是**Dream1B**从Llama3.2-1B初始化与随机初始化，在200B训练token下的validation loss。它支持初始化在这个设置下较快进入较低loss；没有给7B全规模同算力重跑、CART单独消融或参数效应完整分离。

p9—10的质量/速度图仅为Countdown，作者报告约5—20步区间同时改善相对Qwen2.5的速度与准确率。图7左轴是instances/second，右轴是accuracy；没有完整披露硬件、batch、长度、AR缓存实现与测量误差，不能读图后换算为“所有任务快N倍”。源码当前planning脚本Sudoku24步/24输出、cd4为32/32、Trip256/256，都是具体推理设置，不能自动认定就是图7全部测速配置。

当前MC评分wrapper先对回答采样mask、按每位置mask概率补偿CE并对MC样本平均（`eval.py:318–395`），不是用一次全mask CE充当精确似然。`_encode_pair:462`明确追加EOS，前向破坏保留首尾位置，末尾EOS不被破坏；这解释了该路径的边界处理。rollling likelihood未实现，greedy判定也不是完整检验。不同NLL估计器、shot/模板和生成超参必须写清。

## 6. 资源口径

HF config：28层、隐藏3584、FFN18944、28个Q头/4个KV头、每头128、词表152064、不绑输入输出权重、SwiGLU/RMSNorm/RoPE。按已读层定义算参数：

$$
P=2Vd+L\bigl(2d^2+2d d_{kv}+(d+2d_{kv})+3dm+2d\bigr)+d.
$$

这里$d_{kv}=512$；Q/K/V有bias，O和FFN无bias。得到`7,615,616,512`参数，BF16仅权重`15,231,233,024`字节，约14.185GiB。**这是配置与模块定义的算术账，不是实例化模型numel，也不是显存峰值。** 不包括激活、logits、临时KV、梯度、优化器和通信。

README说推理需至少20GB GPU，推荐测试过的Torch2.5.1/Transformers4.46.2；这是作者使用说明，不是本项目测量，也没有足够batch/长度条件供我们保证任意20GB卡都能运行。README的8GPU单机SFT命令同样不证明8张任意显存卡都可训练。

README明示当前输入加输出长度2048，HF `max_position_embeddings`却保留131072。配置能表示的位置上限不等于Dream已训练/验收128K上下文；教材按2048已说明口径介绍，并把更长上下文保留为需另证的能力。

CPU实验应采用原创微型网络或有限分布，不运行7B权重。固定全长$N$、步数$S$的朴素实现会做$S$次全序列前向；减少S会减少调用次数，但改变并行决策依赖与质量。真实时间还受矩阵大小、padding、词表logits、batch、kernel与硬件影响。

## 7. 给911与Lab52的具体设计

911可以先用“给一句话遮几格，再根据两边补回去”建立问题，再依次介绍AR分解、吸收mask前向、$1/t$损失与反向转移、迭代揭示、LLaDA从零训练与Dream从AR转换的对照。CART放在理解基础权重之后；长公式前先手算六位置例子。模型成绩最后用来评估方法，不替代方法解释。

未来Lab52建议至少保留以下对照，**目前只是设计，并未交付这些模型实验**：

1. **有限分布oracle。** 两个二元token只允许00和11，各概率1/2。全mask时两个边缘都正确为1/2，但一次独立并行采样得到01或10的总概率为1/2；一次揭示一个再重新条件化可以保持约束。用精确枚举展示“准确边缘不等于正确联合”，而不说扩散必然不可靠。
2. **同权重、不同可见域。** 微型Transformer共享所有参数，对因果mask与双向mask分别检查输入Jacobian；改变右侧可见token只应影响允许路径。再独立切换Dream shift，检查标签行映射；目标原词在mask输入中被替换，不能通过标签误拼回输入。
3. **噪声与分母。** 固定t和全部mask模式枚举，验证$1/t$固定token分母；记录空mask时的零贡献，不偷换成条件重采样。若研究“至少mask一个”的方案，写清其条件分布和重权。分别给“合法样本但本次零mask”和“数据本身没有回答目标”不同处理。
4. **CART。** 独立标量循环与向量化矩阵对照；测边界、全mask、只有一个可见邻居、padding/跨文档不可贡献。检查$p$域及$p=1$极限应由原创实现显式处理，避免从上游math.log(1-p)直接照搬。把CART目标与ELBO基础目标作为两种实验，不预设改权重改善质量。
5. **采样与边界。** 固定随机数流、逐行记录剩余mask与揭示位置；比较random/top1/margin/entropy，以及步数；测试非整除长度、不同mask数batch、固定后缀、特殊MASK候选、EOS后处理、空生成长度。默认不修改固定位置，位置选择只能从当行允许集合取；不要用平均k破坏不等长模板。
6. **反传与续算口径。** CE标量oracle与小网络有限差分；每样本/每token/每次mask分母分别保存。microbatch与完整batch使用同一个全局分母时才要求梯度一致；random-mask mean单独作为会改变目标的反例。
7. **资源与结果。** 保存真实参数、输入mask、每轮logits/决策、函数调用次数、时间测量环境（若测），明确计算账/实测/文献结果。不要将微型机制检查命名为Dream7B复现，不产生真实语言质量排行榜或虚假GPU速度曲线。

本轮已实际执行的仅是 `research/diffusion-language-dream-checks.py` 标准库算术：CART六位置/全mask、4种mask枚举分母、shift映射、时间步floor对照、不等mask数batch的索引反例、00/11联合分布反例和配置参数账。结果见 `diffusion-language-dream-checks.json`。没有执行上游代码、模型前向、训练、生成质量或设备性能实验。

## 交接边界

论文与所选原代码的阅读、身份台账、5个HF小文本补取和上述数学核对完成。没有修改原获取manifest、其他研究稿、labs、docs；`.references`补取资料属于不提交的上游快照。尚未完成911正文、Lab52、配图或网站验收。Dream-Coder、DreamOn仅作为本repo列出的后续入口，本轮未读其论文/代码，不将它们纳入本次已研究覆盖。
