# GPT 2018 / GPT-2 原始代码核查

2026-09-19，root。固定仓库 `openai/finetune-transformer-lm@a69b5c43b0452462890bca8ff92fb75dee9290cf`、`openai/gpt-2@9b63575ef42771a015060c964af2c3da4cf7c8ab`。22个选定文件来源与SHA见 `research/manifests/gpt-original-code.json`；另6份官方release元数据见 `gpt2-release-metadata.json`。未下载权重/训练数据，没有安装或执行TensorFlow1。

## 阅读范围

- GPT2018：README、LICENSE、analysis.py、datasets.py、opt.py、text_utils.py、train.py全部443行、utils.py、params_shapes.json完整已读。encoder的40478条和40000行merges只解析统计及查取少量项目，不列人工逐条通读。
- GPT2：README、LICENSE、model_card.md、requirements.txt、DEVELOPERS.md、download_model.py、src下model/encoder/sample/interactive_conditional_samples/generate_unconditional_samples五个Python文件完整已读。四份release hparams.json全文已读；encoder50257条与50000行merges仅解析及用实际编码器执行7例，不列逐条阅读。
- 实际运行 `research/probe-gpt-original.py`：读取形状和配置，按独立矩阵计数；导入已读的官方GPT2 encoder并对原创7字符串编码/还原。只该分词模块实际执行，其他源文件静态分析；结果 `research/reading/gpt-original-probe.json`。

## 2018：预训练检查点与ROCStories微调实现

1. README明确只实现ROCStories Cloze Test；10次默认运行中位85.8%，论文单次86.5%。不能把这份源码说成所有论文任务完整训练发布，也不能说固定seed就保证GPU完全确定性。
2. 原BPE为字符端加`</w>`，先ftfy、标点/空白标准化、spaCy分词、再小写；未命中字典回退ID0，即`<unk>`。它不是GPT2的可逆byte BPE。原始表40478，40000是merge条数，不是词表行数。
3. train.py的`block`是`norm(x+attention)`再`norm(n+MLP)`，与2018图相符的post-norm。QKV一次投影再分头，缩放本实现按V头宽（此处与QK同宽），下三角有限负大数掩码；非方形KV缓存未实现。Conv1d名字下rf1实际是线性矩阵乘，不能仅从名称判断用了跨token卷积。
4. 每层12组参数（QKV/输出/FFN两个矩阵及偏置、两LayerNorm gain/bias），shape文件总146项：位置表、词表、12×12层参数。独立shape求和与公式 `(40478+512)*768 + 12*(12*768²+13*768)`一致，**116,534,784**个预训练参数；不含后来新加的三个任务符号和分类头，也不假定微调裁短n_ctx仍同总量。
5. 微调时将词表、新任务符号、截到n_ctx的位置表拼在同一`we`，输入末维2分别存token与位置ID，lookup后相加。这里位置表放在同矩阵的不同区间，不等于位置ID本身是文本token。
6. ROCStories每个样本两个结尾构成两条 `[start]+story+[delimiter]+candidate+[classify]`，收集classify位置隐藏向量，共享线性头各得一分，再对两个候选交叉熵。不是生成一个答案字符串再与候选比。
7. 辅助LM读取h[:-1]与X[1:,token]，按M[1:]筛选，每条序列分别归一化再平均。**这份微调实现的LM logits乘整个we转置，包含位置表的行**；教学不能默认为它只对原词表做输出。分类与辅助LM结合的默认系数.5。
8. n_batch8×n_gpu4=总32；3轮、lr6.25e-5、warmup.002、warmup_linear、梯度裁剪1。预训练配方不能由这些微调默认值推出。数据文件内部把官方val拆为训练/本地val374，seed3535999445；测试不用于挑最佳参数，但n_ctx根据三份输入长度确定。只说测试从未被读取也不准确。
9. best checkpoint按val accuracy选，最终加载best再写预测；未保存Adam/随机状态供精确续训，不能当本书可恢复全训练状态的模板。多GPU梯度dense求平均；当前embedding经Defun强制dense，稀疏分支拼接不平均不能无条件推广。
10. opt.py用moment一二阶、偏置校正进入有效学习率和与更新一起的weight decay。vector_l2默认false使一维gain/bias不衰减；这是原作者实现约定，不硬等同所有现代AdamW细节。

## GPT2：发布参数、缓存与采样

1. README直接更正论文和早期博客参数计数有误；model card明确124M、355M、774M与约1.5B，DEVELOPERS给1558M下载名。不能把117M→124M当作一次新架构版本。README底部仍有“考虑发布更大模型”的旧段落，应以模型卡/实际发布元数据辨别更新时间，不能逐段都当当前状态。
2. 四份官方hparams均V50257、context1024，层/宽/头分别12/768/12、24/1024/16、36/1280/20、48/1600/25。头宽各64。按 `P=(V+T)d+L(12d²+13d)+2d`，把共享输入/输出只计一次，得 **124,439,808；354,823,168；774,030,080；1,557,611,200**。probe同时逐张矩阵求和复核公式。
3. BF16仅权重的理论GiB依次.231787/.660910/1.441743/2.901277；B1/context1024/全部MHA层BF16 KV理论GiB .03515625/.09375/.17578125/.29296875。这只是指定dtype算术，不是原始TF脚本实际BF16执行或完整内存峰值。
4. `model.py` pre-norm、两个残差、末ln_f，词表输出共享wte，wpe单独学习。发布的是推理定义，初始化默认std不完全体现论文训练时残差缩放；恢复权重覆盖初始化，不能说源码里的默认初始化就是完整预训练实现。
5. `past`形状B,L,2,H,T,D；每层先保留新k/v为present，合并past后算注意力；调用方再把present追加至past。返回的是本次新块，不是已合并全部缓存。位置ID从past_length开始。
6. `attention_mask(nd,ns)`按**右下角对齐**：i>=j−ns+nd；缓存下Q长1、K长N时当前查询可以读取所有N项。方形教材下三角直接扩展成“第0行只能读第0列”会错，这一处可接未来缓存实验。
7. 官方encoder对UTF8字节做256项可逆Unicode映射；regex预分段涵盖前空格、字母、数字、标点/空白，小写英文缩写分支未IGNORECASE（源码注释承认）。50000次merge+256基础+endoftext=50257。decode遇不完整UTF8默认replace，token边界可以落在一个汉字的字节内部。
8. 实际7例全量roundtrip通过：`Hello`1token、前空格版1但ID不同，`HELLO`3；“你好，世界！”18字节14token；中英代码混排20字节11token。这些具体数字限固定GPT2 tokenizer，不推广为中文永远按字或三token。
9. 文本字面量endoftext经原始`encode`得到7个普通token，而词表专用ID为50256；无条件入口直接查该ID作为起始，不能说把字符串喂给任意tokenizer都等价于插入特殊标记。
10. 采样循环依次温度→top-k→top-p→multinomial，首轮吃整个prompt后缓存，后续每步只吃新token。`cond`恒真直到length，没有生成EOS自动停止；交互入口只校验length≤n_ctx，未校验prompt+生成长度，不能照抄为健壮应用。
11. top-k用第k大阈值、小于才剔除，因此平分边界可能多于k。此与本书采样章约定一致。**旧top_p实现不同于最小累计质量达到p的前缀**：代码统计cumulative<=p，再减1取阈值。在概率[.5,.3,.15,.05]、p=.9时保留前2项质量.8；标准跨阈值前缀应含第3项质量.95。probe是独立标量翻译静态索引，不虚报运行原始TF。这一实现差异适合说明“函数名相同还需看边界规则”。
12. unconditional样本计数在batch循环内每个样本又加batch_size；这里只静态注明不拿它当实验重复数的可靠记录。未展开维护旧项目的修复工作。

## 许可与使用边界

2018仓库MIT，GPT2是Modified MIT并另说明生成内容归属/标识。原始文件都在不提交的.references，仅用于核查；如后续复制实质实现或发布配置/分词文件，需保留对应来源与许可。论文许可不能从代码LICENSE推断。model card的检测95%是指定历史研究结果，不说明当前可普遍鉴别AI文本；此批未读取其检测器研究或WebText域名完整表。
