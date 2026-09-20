# SmolLM 官方博客、图表与配置阅读笔记

2026-09-19。博客固定于 huggingface/blog@e59fe9267cd24ecf0fe431eb7a38ec933789cc38，图片另固定于 HuggingFaceTB/images@89bf9f6b0671e7ded964b1f3a8471428d115816e。获取索引在未提交缓存 `.references/smollm-primary/source-index.json`。文字与图片版本分别记录，不能默认为同一次更新。

## SmolLM（2024-07-16）

正文和 17 张图均已查看。SmolLM-Corpus 的三项新公开材料是 Cosmopedia v2 28B、Python-Edu 4B、去重 FineWeb-Edu 220B。训练混合还包含 OpenWebMath、StackOverflow，不能把新发布语料集合误当完整训练数据。

Cosmopedia 的流程从 BISAC 的约 5000 个类别/51 个大类扩展至约 34k 主题，在网页中寻找种子材料，再改变受众和提示生成教材。39M 文档约 28B token。换更大教师在该提示设置下没有改善，不能推广为“大教师无用”。部分数据消融以 1.8B 模型、8B token、2 个随机种子进行；2B 新数据对应约 4 次遍历，需同时看重复。图中 middle-school 受众在聚合指标上好，college 在 MMLU 上好，不能把单一受众宣布为所有知识任务最优。其最终混合约 40% middle school、30% college、30% 其他，并有约 1B 代码教材。

Python-Edu 从约 40B Python 中筛到约 4B，质量阈值 4+。图 8 中约 12B token 的筛选数据达到原数据约 40B token 的 HumanEval 约 16%，支持该设置下的样本效率改善，不等于 GPU 吞吐提高三倍。

135M/360M 分别训练标称 600B token，1.7B 标称 1T。较小模型为深窄 GQA，1.7B 为 MHA，均共享输入与输出 embedding、2k 上下文。规模消融正文写 125M 而图标题 150M，不把它替换成发布版 135M。对比中 MobileLLM 数据从论文摘取，并非作者统一重跑；Winogrande 等也不是全部获胜。

后训练：WebInstructSub permissive + StarCoder2 self instruct 的 SFT 1 epoch；HelpSteer 用于 135M/1.7B 的 DPO，360M 用 Argilla DPO mix 7k，均 1 epoch；SFT 学习率 3e-4。第一代指令遵从仍有限，IFEval prompt strict 为 12.20/14.05/18.48，而表中的 Qwen2 1.5B 为 29.94。

待核差异：正文称 HumanEval 24 pass@1，而图片列 SmolLM-1.7B 20.76（Phi1.5 35.39、Qwen2 20.09）。不合并为同一条件结果。内存表图中数字 135M BF16/int8/int4 为 269.03/162.87/109.78，但没有单位、batch、context、引擎等；虽然量级近似权重 MB，也不能写成设备最低总 RAM。图注代码评测使用 top-p .95、temperature .2、20 samples。

## SmolLM3（2025-07-08）

全文和图 0、2–16 已读看；图 1 巨幅蓝图经 5000×3000 缩小后检查总览，各主体面板又在独立图中查看。底部 chat template 小字依正文代码核对，未宣称巨幅总览所有小字逐像素审查。

3B 主预训练 11.1T，再长上下文 100B，共约 11.2T。文字配方 0–8T 为 web/code/math 85/12/3，8–10T 为 75/15/10，10–11.1T 为 63/24/13。论文式介绍中的“12% multilingual”需核其分母；第一阶段 YAML 实际含英文之外 14 种语言（包括中文），不能把主打英/法/西/德/意/葡 6 种等同为只见过 6 种语言；也不能依据见过中文就保证中文任务能力。

36 层、宽 2048、FFN 11008、16 Q/4 KV 头、头维 128、词表 128256、共享 embedding。每第 4 层去掉 RoPE，其余保留；文档内部注意力 mask 阻止同一训练序列的不同文章互相注意；embedding 不施加 weight decay。GQA 节省 KV cache 不等于压缩所有模型权重四倍。

公开报告 384 H100，24 天，即 384×24×24=221184 GPU 小时；蓝图约 220k 是圆整。TP2/DP192，micro batch3、累积1、seq4096，全局 token batch 2359296。14k token/s/GPU 与 29.43% MFU 来自图示，需注意吞吐口径和真实有效训练时间，不据此编造完整账单。

上下文从 4k 延长到 32k（50B、theta1.5M）、再 64k（50B、theta5M）。128k 通过 YaRN 2 倍推理外推。原图一处标题写 128k 而正文写 256k，蓝图总览也写 256k；按正文和发布配置区分训练长度/外推，不引用 256k 与“页数”类比作为能力证据。

文字后训练：35B 独立 reasoning token 的 4 epoch 中间训练约 140B；SFT 1.8B 独立 token（1B 非思考/.8B 思考）、22 数据集、4 epoch 约 8B；ChatML 包装，best-fit packing，对 user/tool 返回结果遮罩损失。后续 APO 24k 偏好对，含 Tulu3 非思考和 Qwen3-32B chosen / .6B rejected 的思考数据。强教师输出不代表每个 chosen 都正确。

图示给出的版本却为 reasoning 5 epoch/175B、SFT 25 数据集/2.5B unique/4 epoch/10B。不能将两套来源悄悄拼接，待 Playbook 和公开后训练配置交叉核验。后训练后长上下文退化，通过多个 APO 检查点 soup，再与长上下文 checkpoint 90:10 线性合并缓解；这不是保证任意权重可直接相加。

APO 图已实际查看：r=beta log(pi_theta/pi_ref)，DPO 为 -log sigmoid(r_chosen-r_rejected)，图中 APO 为 -sigmoid(r_chosen)+sigmoid(r_rejected)。如果在正文推导该目标，须再读 APO 原始资料明确是哪一变体与采样假设。

评测图：Base 的 HellaSwag/ARC/BoolQ/Flores 在展示四模型中领先，MMLU-Pro/MATH/HumanEval+/Global MMLU 更低于 Qwen3-4B，RULER64k 67.9 低于 Llama3.2-3B 的 72.9。多语图只涵盖法/西/德/意/葡的 Flores、Global MMLU、Belebele、MHellaSwag 聚合，不含中文。开启思考后 AIME2025 9.3→36.7、GSM-Plus72.8→83.4、LiveCodeBench v4 15.2→30.5、GPQA35.7→41.7，但 IFEval76.7→71.2、BFCLsimple92.3→88.8，表明并非所有任务都因长输出而提高。额外生成成本必须同时考虑。胜率散点图纵轴标 (%) 却约 2–5，未明确归一化定义；不将其转写为准确率。

## 已阅读全文的训练 YAML

代码固定于 huggingface/smollm@2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7。现已读三份 SmolLM1、三份 SmolLM2、SmolLM3 stage1 及 pretraining/README，其他另记。

- SmolLM1 的 135M/360M 混合为 70% FineWeb-Edu、15% Cosmopedia2、8% Python-Edu、6% OWM、1% StackOverflow。1.7B 开始用 raw StarCoder Python，step300000 后才换 Python-Edu，并把 OWM .06 改 .055、加 DeepMind mathematics .005。博客配比图是后者，不适用于所有规模全程。
- SmolLM1 两个小模型 YAML 最后 100k/600k 衰减，约 16.7%；博客统一写 20%。token batch1048576×600k≈629.15B，600B 是标称，不把公开示例配方视为精确完整运行日志。
- SmolLM2 YAML 使用2048/theta10000，发布 config 为8192/theta100000或130000，说明最终权重包含后续上下文阶段。SmolLM2 数据只给 `datasets/smollm2-corpus`，没有论文完整阶段数据比例；360M run 名称误写1700M，按结构认模型。
- SmolLM3 stage1：Adam beta1 .9，支持正文，蓝图 .8 不作为配置值。数据含 14 种非英语；`fw2-fra` 注释误链接 `hun_Latn`；部分路径名称写 stack-edu 但注释明确实际为原始 stack-v2，必须读注释。文件名8T而 train_steps4720000 是跨全部计划，不能简单认为此文件所有步都为第一阶段。

## 发布模型 config 的资源线索

14 份 config 完整读取，具体固定版本见逐条台账。SmolLM1/2 各规模核心结构相同：135M 为 L30/d576/FF1536/Q9/KV3，360M 为 L32/d960/FF2560/Q15/KV5，1.7B 为 L24/d2048/FF8192/Q32/KV32；词表49152且 tied。SmolLM3 L36/d2048/FF11008/Q16/KV4/V128256，context65536/theta5M。SmolLM3 Instruct config `use_cache=false`，示例若估算 KV cache 须明确是在启用缓存条件下；不能从该字段推断所有推理框架行为。某 SmolLM1 base 的 `torch_dtype=float32` 也不能当 BF16 加载必需存储量。

下一轮：模型卡/tokenizer全文、剩余 YAML、Playbook 主体及相关图；尚未完成时不计入“家族资料全部通读”。
