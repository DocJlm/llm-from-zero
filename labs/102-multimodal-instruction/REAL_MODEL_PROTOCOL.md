# Lab102模型实验：固定数据怎样进入一次可复查的更新

本协议连接已完成的数据审计、真实编码、随机tiny与生成输入/评分检查。固定预训练2B的SFT、LoRA、偏好更新、自由生成和多GPU均属于待执行实验；默认运行入口只做CPU审计，不下载权重。下面给定参数、采样、比较条件与验收要求，结果应由真正执行后填写。

## 1．固定什么，比较什么

模型为`Qwen/Qwen2-VL-2B-Instruct`，revision `895c3a49bc3fa70a340399125c650a463535e71c`；Transformers4.57.3、Torch2.9.1、tokenizers0.22.1。图像使用慢速Qwen2VLImageProcessor，min_pixels3136、max_pixels50176；总上下文2048。训练完整编码超限直接拒绝，不截断答案。基线FP32/eager，关闭cache和gradient checkpointing，不量化，不packing，不加外部OCR。

数据固定[inputs-v1/freeze.json](inputs-v1/freeze.json)。训练25条G01–G04/T01，开发7条G05/T02，测试7条G06/T03；不改变原件关联分量。图像副本、裁剪、历史图片和重复问法不能跨组。不同组共享模板，结果只能说明这批原创记录本上的表现，不能说明新模板、自然文档或通用视觉泛化。

| 条件 | 起点与更新对象 | 目标 | 预先固定的用途 |
| --- | --- | --- | --- |
| B0 | 原始固定检查点，不更新 | 最终答案的teacher forcing与自由生成 | 比较起点 |
| SFT-M | B0，只更新视觉merger | last_assistant的有效目标token均值 | 20步连接器练习 |
| SFT-L | B0，只更新语言层q/v LoRA | 与SFT-M相同 | 独立20步适配条件，不混称连接器更新 |
| SFT-M-ALL | B0，merger | all_assistant | 监督历史转录的对照；与末轮目标含义不同 |
| P-SUM | 选定SFT-M，merger | 标准序列求和的参考相对偏好损失 | 固定10步 |
| P-MEAN | 与P-SUM完全相同起点 | 目标均值评分 | 显式长度归约对照 |
| P-WEIGHT | 与P-SUM完全相同起点 | 明确修订token的加权均值 | 与论文式片段权重机制比较，不称原论文整套复现 |

超参数是教学实验的预先选择，不是经过搜索的最佳配方。每个条件独立输出目录，保留失败和未运行项。改变预算、采样、监督、precision或可训练参数时，建立新条件并重新编码；不要复用50176预算的缓存。

## 2．CPU入口和已经获得的证据

在本Lab目录、固定环境与模型小文件准备完成后：

```shell
python run.py --out results/my-data-audit --cases all
python audit_model_inputs.py --out results/my-encoding
python check_tiny_model.py --out results/my-tiny
```

tiny入口当前绑定已保存的`results/model-inputs-v3`及其报告/manifest SHA；不是自动使用上一行的新目录。若采用新编码版本，应先审阅差异，再建立新tiny规格。所有入口拒绝覆盖已有结果。

[真实编码](results/model-inputs-v3/report.json)有39条solo、8批/312次行对照；[随机tiny](results/tiny-model-v1/report.json)有22项检查。tiny为18,088随机参数，109个实际ID一一映到256词表，只有1,600个merger参数可训练。它保留图像几何、位置、角色和监督结构，不能转录图片或证明语言能力。

tiny实际SFT三记录T01-R1/G01-R3/G02-R4，目标数6/22/13，全窗41。模型loss与手工shift一致，左右padding最大logit差约1.19e−7，单样本/合batch最大差约2.98e−8；累积与两个顺序CPU副本的梯度平均最大差约7.45e−9。恢复step1的模型、SGD动量、RNG和数据游标后，下一步loss/全部可训练梯度/参数逐值相同。

tiny的四对偏好使用真正冻结随机参考模型的前向logp，和编码审计里的作者常数fixture分别保存。三种评分均验证参考相对margin、按pair归约、梯度与一步更新。没有DDP通信、预训练2B输出、LoRA执行或GPU实测。

## 3．准备预训练权重与可训练参数

主动选择预训练层时，按[Lab101下载与校验步骤](https://github.com/DocJlm/llm-from-zero/blob/main/labs/101-image-resolution/REAL_MODEL_PROTOCOL.md)获取同一revision；沿用[分片LFS身份清单](../../research/manifests/multimodal-resolution-model-helper-v1.json)，逐文件核字节数和SHA，再以local_files_only、trust_remote_code=False加载。权重与Apache2.0许可保留在独立本地缓存，不提交本书仓库。

加载后核总参数2,208,985,600，embedding与lm_head仍共享。SFT-M冻结全部参数，再只开启`model.model.visual.merger`的LayerNorm及两层MLP，共34,087,936参数。模型eval控制随机层，merger可设train；eval不关闭自动微分。不要把冻结语言模型整个包入no_grad，它仍要把输入梯度传回merger。每步保存可训练名称/shape/dtype，冻结权重无grad、字节不变。

SFT-L固定PEFT0.18.0，源码revision `77daa8d3b7decf2b40238ab47e2c1bd0f26c7749`。本批只做[选段核查](../../research/manifests/multimodal-instruction-peft-v1.json)，未安装/执行PEFT；依赖下界不能代替与本环境的运行兼容性检查。另建环境时保持Torch/Transformers版本不被解析器顺便升级，保存完整pip freeze与安装来源。配置如下：

```python
from peft import LoraConfig, get_peft_model

targets = [f"model.language_model.layers.{i}.self_attn.{name}"
           for i in range(28) for name in ("q_proj", "v_proj")]
for name in targets:
    assert name in dict(model.named_modules())
adapter = LoraConfig(
    task_type="CAUSAL_LM", target_modules=targets,
    r=8, lora_alpha=16, lora_dropout=0.0,
    bias="none", lora_bias=False, modules_to_save=None,
    init_lora_weights=True, use_rslora=False, use_dora=False,
)
model = get_peft_model(model, adapter)
```

这里列完整语言层名称，避免把视觉塔或其他同名线性层一起选入。q为1536→1536，v为1536→256；每层LoRA参数`8×(1536+1536)+8×(1536+256)=38,912`，28层共1,089,536。仅A/B可训练，原bias、merger、视觉塔、embedding/head均冻结。A按默认初始化、B为零，缩放alpha/r=2；应先在同构tiny中验证初始logit不变、模块恰56个、参数数目、梯度/保存恢复，再用完整2B。默认B为零时第一步A梯度可能为零，不能要求每个可训练张量第一步都有非零梯度。

不自动将merger同时解冻，也不在未核查时调用merge_and_unload改变导出含义。导出adapter保存PEFT配置、基座修订/分片SHA、数据/模板身份、训练与评分条件。完整模型、adapter、来源许可和本项目原创数据的许可分开记录。

## 4．按记录采样，按目标归约

[training-plan-v1.json](training-plan-v1.json)保存seed20261016的完整计划：训练25条每个epoch各出现一次，打乱后连接，取160次抽取，分20个更新窗，每窗8条记录。每条被抽取6或7次，跨epoch的重复也保留记录；不把160次抽取写成160条独立数据。计划保存全部ID顺序、每窗last/all有效目标数和FSDP分组，未来loss列为空。

SFT-M/L基线last_assistant；第一个窗的目标分母58，全20窗分母在58–103之间，并非固定`batch8×某个常数`。ALL对照每窗分母74–120。每个微batch从实际`labels[:,1:]!=-100`计数，必须与计划相符；分辨率或模板变化后旧计划不再适用。

单设备microbatch1、累积8，AdamW：lr1e−4、betas(0.9,0.999)、eps1e−8、weight_decay0；无scheduler、无warmup，clip_grad_norm1.0，每窗只clip和step一次，20次更新。数学目标和反传应为：

```python
optimizer.zero_grad(set_to_none=True)
N = sum(item.effective_targets for item in update_window)
assert N > 0
for item in update_window:
    logits = model(**item.inputs, use_cache=False).logits
    S = cross_entropy(logits[:, :-1], item.labels[:, 1:],
                      ignore_index=-100, reduction="sum")
    objective = attach_zero(S / N, trainable_parameters)
    objective.backward()
clip_grad_norm_(trainable_parameters, 1.0)
optimizer.step()
```

上述为轴关系伪代码；实际cross_entropy先将logits展平为`[-1,vocab]`、labels展平为`[-1]`，见`check_tiny_model.py`；attach_zero来自`training_math.py`，处理下述纯文本无梯度通路。不要再除8，也不要把输入attention位置数作答案分母。`model(..., labels=labels).loss`通常已是该微batch目标均值，使用时应乘本批目标数再除整个窗N。

只训练merger时，T01纯文本loss没有参数梯度通路。其6个目标仍计入本条件的N，因而会缩放同窗图文贡献；不能把它称为连接器正在学习文本格式。若想让文本记录实际更新参数，采用SFT-L等语言层可训练条件并记录方法变化。单设备可对无梯度微批仅计账；需要统一反传形状时，在模型包装器forward内部给loss加所有可训练张量的零值依赖，保持数值与数学梯度不变。tiny已验证局部零桥，DDP版本仍须独立通信验收。

保存step0/5/10/15/20；在固定7条dev上用last_assistant有效token均值NLL选最低者，完全相等取更早一步。即使训练使用ALL，选择规则仍固定为末轮NLL，另外报告ALL训练目标。训练集回放只叫拟合诊断；test不参与选择、调lr或重新设计输出格式。

## 5．自由生成不带最终答案

对每条record，删除最后一个assistant消息，将此前消息按原顺序交给模板，add_generation_prompt=True；根据剩余图片项重建有序图像清单，用同一真实processor重新编码。生成函数只接收这些消息和图片，不接收最终答案、evidence、原件见证、路径文字或group。不能将训练NPZ连答案一起传给generate，再称它答对。

历史助手消息是作者给定的固定转录，两种模型都见到同样历史，因此本协议测的是给定历史下的最终回答。若要测模型自己产生的多轮轨迹，另建条件，逐轮保存输出并真实回放，不能把作者历史与模型历史混算。

生成固定batch1、贪心、beam1、do_sample=False、max_new_tokens64、repetition_penalty1，pad151643，EOS列表151645/151643。完整prompt长度+64≤2048才执行。显式创建GenerationConfig，避免继承保存配置中的采样默认值。提取新ID从**输入张量宽度**之后开始；若以后批量左pad，也按统一填充宽度截前缀。

保存原始new_ids、含特殊token的decode、清理后的text、首个EOS/生成长度、停止原因。达到64而没有EOS记length，不能因残片含正确数字就算成功。加载失败/OOM/异常保留对应record行，不从分母中删除。

B0和各SFT选定checkpoint用相同39条最终问题比较；31/8/8是全助手轮数，不是本自由生成评测分母。这里train/dev/test分母明确25/7/7。先固定7条test的全部请求，再运行并保存所有结果，不为单题挑最佳checkpoint、预算或提示。

评分输出分栏：

- `raw_exact`：清理特殊token后的字符串与冻结最后答案逐码点相等；不自动修正空白、同义词或标点。
- `format_valid`：field/比较/图序按完整句式匹配；JSON严格解析拒重复键、NaN和多余文本，字段集合与整数类型准确，bool不算整数。
- `supported_fields`：只从完整匹配的句式或合法JSON取字段，再与当前末轮evidence所支持的列、页、行、数字、次序/差值对照。仅数字相等不能掩盖错页或错列。解析失败记不可判，不能从长回答随便抽一个正确数。
- unknown任务：基线成功答案固定为`无法确定，VALUE列未显示。`；别的弃答用语保留为人工复核候选，不自动叫事实错误，也不事后扩充成功集合。同时统计可回答题的误弃答。
- 每个task和每个原件组分别列分子/分母。总体同时给正确数/全部注册数、正常结束率及正常结束条件下的正确率；无正常结束时为NA。

region JSON可能数字对、页/行/列错；ordered_images可能两个数都出现但交换次序；P04所代表的格式偏好可能事实正确而格式错。以上都应分别呈现。[生成准备/评分程序](EVALUATION.md)已实现，39条真实prompt与55项机制/作者反例通过；没有调用预训练模型生成。辅助程序另拒绝正文控制token、非法EOS尾部和未知token ID，避免清理特殊token后伪装成正确文本。

## 6．四对偏好怎样形成一次更新

P01–P04各一对组成一个窗口；P05只记录开发诊断，P06needs_review排除。P01/02用原始审核的字符修订映射，P03/04完整回答全部目标权重1。当前编码政策包含答案im_end，不包含尾随换行；两侧目标数可不同，分别计算，不能用chosen长度裁rejected。

三种条件分别从相同选定SFT-M参数开始；冻结参考就是这个**完整起点**，包括适配过的merger，不能偷偷退回B0。参考可先逐分支真实前向并缓存，核对完成后释放参考实例；不能把`results/model-inputs-v3`里的-2/-3作者fixture当参考概率，也不能把随机tiny的缓存用于2B。

真实缓存保存参考权重/adapter文件SHA与revision、完整tokenizer/processor/template身份、两侧完整IDs/labels/masks/三轴位置、原始及实际处理像素身份、有序grid、监督/shift约定、实际logp的dtype/shape/文件SHA。长度一样但ID/像素/参考checkpoint不同也拒绝。这里保存逐token值，评分模式与gamma另记录；若只保存聚合分数，则模式/gamma/修订权重也必须进入键。读取后核有效logp有限、目标非零、权重分母正，禁止补0或nan_to_num。

每侧评分依次为sum(logp)、sum(logp)/目标数、sum(w·logp)/sum(w)。片段权重gamma5；目标token与修订有非空交集时整token加权，其他目标1，非目标0。使用`training_math.py`的同一shift与评分函数，再计算beta0.5的参考相对margin和softplus(-margin)。参考无梯度，策略可反传。

三条件各10步AdamW，lr1e−5、betas(0.9,0.999)、eps1e−8、weight_decay0、clip1.0，无scheduler。每步四pair各一次，microbatch1pair累积4，以pair损失和/4反传；不除SFT目标token数，不把每侧长度或修订token数当pair权重。chosen/rejected的前向放在同一次pair包装器forward内，返回该pair损失和计数。

保存step0/5/10，预先固定用step10与起点比较，不按仅一条P05择最佳超参数。P05报告两侧分数/margin、SFT dev报告NLL和生成；最终三条件在同一7条test记录上作预登记比较。四对训练偏好分数提升仍不证明视觉事实更可靠。tiny的P-WEIGHT一步中P01 margin略降，正好说明平均目标更新不保证每对改善。

## 7．断点不仅是能加载

每次checkpoint包含：可训练权重、基座/输入/源码/模板身份、优化器状态、全局step、下一个抽取位置/epoch、整个固定采样计划、CPU/CUDA各设备RNG、precision与scaler状态（若使用）、监督/评分/beta/gamma、冻结参数表。无scheduler时也明确记录none。普通模型导出、继续训练checkpoint和参考缓存分别保存。

恢复后先核相同可训练集合、tie、shape/dtype和数据身份，再加载状态。重放同一下一窗，比较loss分子、有效分母、全部可训练梯度、更新后参数及优化器矩，不只看最终loss近似。FP32同路径预登记logit/gradient `atol=2e−6,rtol=2e−5`；同时报告最大误差和梯度norm。tiny本次下一步得到逐值相等，不能据此保证其他硬件也位相等。

非有限loss/梯度、零窗分母、错误参数状态或数据游标均停止该条件并保留原始失败。OOM后改变microbatch/预算/precision是新条件，不能覆盖失败日志。冻结参数允许无grad；可训练参数不要求每个元素非零，但必须核预期通路和实际更新。

## 8．从单设备到多GPU

**独立样本推理**：每rank一份完整模型，按record_id分发39条注册请求，合并时核不重不漏。它提高并行处理量，不降低单卡权重。**模型切分推理**：固定层级device_map，明确视觉塔、merger、语言层和共享embedding/head放置；先核tiny的相同输入/输出，再核2B。默认无CPU/disk offload，跨卡传输与加载峰值单独记录；device_map不是训练并行。

**DDP SFT**：world_size2/4，global records仍8，microbatch1，分别累积4/2次；每rank领取固定窗的明确索引。先冻结、包装、再建optimizer，不新增/删除参数。用普通DDP默认归约，不注册改变缩放的通信hook。[固定2.9文档](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)的rank平均意味着每微步反传`world_size*S_local/N_global`；N从整个窗实际labels计数并跨rank求和。no_sync覆盖前几微步的forward和backward，末微步同步；不再除累积次数。

纯文本rank与视觉rank可能不同。merger-only包装器应在forward内部返回含零值参数依赖的loss，使同一组可训练张量参与反传；不能只在DDP之外补零，或让纯文本rank跳过整个同步步骤。先运行真实两rank tiny，对照本次顺序副本梯度和一步SGD，再允许完整2B。记录rank样本/目标数/缩放/同步次数，设置启动器超时和协调退出，任一rank失败时终止作业。

**DDP偏好**：global4pair，world_size2/4，每rank2/1pair，微批1pair。全局分母4，每pair反传`world_size*loss_pair/4`。参考先离线缓存，所有rank校验同一参考身份；pair包装器内部完成chosen/rejected计算。保留各rank完整pair归属和本地分子，不能复用SFT的N。

**FSDP1 FULL_SHARD**：固定Torch2.9，先用tiny实际通信检查。按完整视觉block、语言decoder layer包装，merger独立包装，共享embedding/head留同一根管理范围；LoRA先注入再包装。采用use_orig_params=True以允许语言层冻结基座与可训练LoRA共存，仍需测梯度内存；不用CPU offload，不旁路调用分片内部子模块。[官方冻结、共享和forward限制](https://docs.pytorch.org/docs/2.9/fsdp.html)是验收条件，不能把包装方案当已运行事实。

混合模态还有调用顺序问题：若某rank纯文本而另一个有图，前者可能跳过视觉FSDP实例的collective。故本协议FSDP SFT用每微批2条、至少1条真实视觉记录。训练计划已将每窗8条重新排为4对，每对先放一个视觉记录，再放剩余记录，保持原抽取多重集合和全窗目标分母。world_size2累积2次、world_size4累积1次；所有rank每微步都进入视觉和语言包装器，不用伪图片或复制样本凑数。执行前逐窗核条件，不满足则拒绝该调度。

FSDP偏好四对均有真实图片；每rank使用相同chosen/rejected调用次序。先在tiny检查两个分支的前向、联合偏好反传、共享权重和更新是否受该包装支持，再运行2B。若不支持，保留失败并另设计分支重算方案，不在未核时绕过FSDP或改为无参考损失。根FSDP的clip由所有rank参与；状态与优化器state API也要求各rank同序参与。保存分片布局/RNG/游标，恢复后重放下一窗；生成使用恢复出的普通完整模型，禁止未经验证地绕过生命周期调用内部generate。

## 9．资源算术与实测表

[资源与采样计划](training-plan-v1.json)中的数字是配置算术，不是显存保证：

| FP32状态项 | 字节 | 已包含与未包含 |
| --- | ---: | --- |
| 固定全模型权重 | 8,835,942,400 | 共享embedding/head只计一次 |
| merger梯度及Adam两矩额外状态 | 409,055,232 | merger权重已包含于全模型 |
| SFT-M状态下界 | 9,244,997,632 | 不含激活/logits/临时张量/加载峰值 |
| LoRA权重+梯度+两矩额外状态 | 17,432,576 | 1,089,536参数×16字节 |
| SFT-L状态下界 | 8,853,374,976 | 同样不是总训练内存 |
| 第二份FP32完整参考权重 | 8,835,942,400 | 仅同时驻留时增加；预计算缓存可以避免两份同时占设备 |

FP32完整logits还要`batch×序列长×151936×4`字节，不能只盯LoRA参数。BF16权重算术为4,417,971,200字节，但autocast并不自动把FP32主权重/Adam状态变成两字节。若采用混合存储，逐模块记录权重、梯度、optimizer和边界转换dtype，另做相对FP32检查，不篡改基线。

推理标准KV每位置batch1两字节时`2×28×2×128×2=28,672`字节，2048位置为58,720,256字节。视觉位置也进入实际序列；M-RoPE数值较小不减少KV占位。训练cache关闭，不能把推理KV公式当训练激活公式。

每个实际性能条件新进程，记录环境/设备/驱动/precision/attention/图像预算/实际grid/输入与目标长度/padding浪费。预热5次、正式20次，逐次原始时间、生成token、CPU峰值RAM、每卡peak allocated/reserved保留；GPU边界同步所有参与设备。报告中位数、nearest-rank p95，端到端与processor/prefill/decode/反向/step分开。不同时间出现的每卡峰值之和不叫同时峰值，总吞吐用同一作业完成时长作分母。

DDP每卡仍放完整模型；FSDP峰值受最大all-gather单元、激活和通信buffer影响，不简单等于状态除卡数。OOM保存发生阶段、请求shape和已完成范围。没有实际运行时性能表留空，不画预期loss曲线或填假成本。

## 10．交付范围

已运行的是数据36项、真实编码矩阵、本章随机tiny22项以及生成输入/输出截取/评分55项；本协议规定了SFT/LoRA/偏好、采样/分母、恢复、多GPU与资源的执行要求。预训练质量、PEFT注入兼容性和真实分布式通信尚未运行。[正式1606](https://github.com/DocJlm/llm-from-zero/blob/main/docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md)的九节正文、六组完整练习和七组交互已通过限定作者核对及本地网页验收；[接入记录](../../research/reading/multimodal-instruction-course-browser-review-v1.md)独立说明检查范围，不能用训练协议替代网页证据。
