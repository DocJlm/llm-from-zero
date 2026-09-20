# LoRA / QLoRA 固定源码：实际阅读范围与实现区别

2026-09-20，读者 `/root/read_foundations`。这是必要实现范围的研究，不是四个仓库的全库通读。没有安装依赖、导入上游包、执行上游训练脚本或下载权重。

## 固定版本

| 仓库 | 版本 | 选择依据 |
|---|---|---|
| microsoft/LoRA | `c4593f060e6a368d7bb5af5273b8e42810cdef90` | 当日HEAD固定；不冒充2021论文原始发布提交 |
| artidoro/qlora | `7f4e95a68dc076bea9b3a413d2b512eca6d004e5` | 当日HEAD固定；包含后续维护，独立于2023v1论文 |
| huggingface/peft | `0769587a3cd80ad2ae508cc06efbf54ddca821b3` | QLoRA requirements明确固定0.4.0；v0.4.0注解tag解引用提交 |
| bitsandbytes-foundation/bitsandbytes | `817bdf632529329bb5ba73260e8bdbe22bb9e9d2` | requirements明确固定0.40.0；0.40.0注解tag解引用提交 |

获取manifest为 `research/manifests/adaptation-primary-<owner>--<repo>.json`，每个文件有URL/字节/SHA。PEFT tag对象 `315531…` 与bnb tag对象 `8d3604…` 不是源码commit；初次误用tag对象请求raw得到404，无文件内容。随后 `git ls-remote refs/tags/<tag>*` 查到解引用commit并成功固定，未覆盖有效快照。网页工具不能打开两个tag页，raw固定commit获取成功。这不影响版本可追溯性。

## 微软实现：不要只读注释

已全文读README、LICENSE.md、setup.py、loralib/__init__.py、layers.py、utils.py、examples/NLG/src/model.py，共7个文件。其余NLU/NLG训练器、数据与检查点未读。

`loralib/layers.py` 90–153：Linear的A为[r,in]、B为[out,r]、scaling=alpha/r；A实际调用kaiming_uniform(a=sqrt5)，B zeros。119–125注释把A/B写反，但执行语句清楚。论文§4.1说A Gaussian，不能自动当这个版本的分布。32–88的Embedding实际A零、B normal，注释同样与执行细节不一致，嵌入表增量形状是(BA)^T。二者都满足初始增量零，最先有梯度的因子却不同。

Linear仅冻结weight，普通bias仍按nn.Linear初始化requires_grad；要遵从“只训练LoRA”还需utils里的mark_only_lora_as_trainable。它按参数名是否含`lora_`筛选，不是自动识别任意自定义adapter；bias=none/all/lora_only选择和保存lora_state_dict时必须一致。adapter state只含小矩阵与选择bias，仍需原基座及正确配置，不包含完整续训状态。

Dropout在adapter输入x上，base分支不drop。eval且merge_weights=True时把sBA加入weight，train时减回，merged防止重复相加。浮点加减不承诺重复往返位级恒等；直接完整state_dict在merged状态里存的weight已含delta，若另带adapter加载时必须避免二次加。utils的adapter-only导出则只取小矩阵，不取merged weight。

155–244 MergedLinear：输出按enable_lora等宽分组，A为[r×启用组数,in]，B为[out/总组数×启用组数,r]，grouped conv把每组BA组合后补零到未适配组；这不等于整个fused QKV只共用一组rank-r矩阵。使用者应核r>0且至少一组启用，固定代码forward在r>0时调用merge_AB，不是全False的通用安全退化路径。此处只做静态读取，不把未运行分支当已验证故障。

GPT2例 `examples/NLG/src/model.py` 94–102明确c_attn使用[True,False,True]、fan_in_fan_out=True、**merge_weights=False**。因此README默认eval自动merge不适用于这份例子的配置。Q/V各rank=r，K增量0，原始Conv1D存[in,out]，线性解释需转置。普通MLP没加LoRA。文件后半还读到tied embedding、label mask和cache，复用时不得拿它老版`reduce=False`等调用替代本书既有已验证主线。

## QLoRA调度脚本：target、dtype、mask、保存

已全文读6个文件：README.md、LICENSE、requirements.txt、qlora.py、scripts/finetune_guanaco_7b.sh、scripts/finetune_guanaco_65b.sh。数据、eval脚本、外部notebook和模型卡未读。

`qlora.py` 248–259按实际module类（Linear4bit/Linear8bitLt/nn.Linear）收集末尾名称，并去掉lm_head。385–394把列表传给LoraConfig，bias=none、task_type=CAUSAL_LM。这份代码的“all”是所找线性模块，不能理解为embedding、norm、lm_head全部适配。脚本包含`--lora_modules all`，但dataclass没有该字段；692–693用return_remaining_strings=True捕获extra_args后不使用，实际target来自扫描函数。后续课程自己配置模块时必须打印精确全名/形状/参数数，而不是照抄这个无效开关来宣称已选择模块。

289–405将量化存储和compute_dtype分开：bits4选量化加载，nf4/double_quant进BitsAndBytesConfig；bf16时适配LoRALayer转BF16、norm转FP32，embedding/lm_head也可转BF16。PEFT prepare函数先冻结base并把非量化浮点参数转FP32，再有这里的后续cast；实际dtype必须逐参数与调用路径看，不能用一句“全模型BF16”。

448–498 collator：source加BOS、target加EOS，二者分别截断后拼接；source标签可置-100，padding标签-100，attention_mask由pad id构造。标签由下游CausalLM处理shift，collator这里不再手动shift。target截断可去掉末尾EOS，不承诺每个训练样本都学到EOS。OASST/HHRLHF格式化input为空、output为完整会话，因此即使train_on_source=False也在监督output中的用户轮次，不等于逐助手消息mask。

7B/65B脚本：都r64/alpha16/NF4/DQ/BF16，microbatch1×accum16，1875步、seed0、data_seed42；lr2e-4/1e-4，dropout .1/.05，clip.3，WD0，constant scheduler。虽然传warmup_ratio .03，不能不查调度器就推断constant会执行warmup。requirements仅固定bnb/transformers/peft等，未提供完整CUDA/Torch锁定环境。

需要避免照抄的具体边界：

- 418行在bits4时把trainable_params除2；对浮点LoRA numel而言这不是正确参数个数，也不是正确字节数。本书应独立累计逻辑元素/存储byte，而不是引用打印结果。
- 704行创建/加载模型后708行才set_seed；这里不能单凭CLI seed就声称adapter初始化已按该seed固定。本书自己的实验在对象创建前固定RNG。
- 801–803显式不支持恢复optimizer/scheduler，调用trainer.train()不传resume，先前找到的adapter仅恢复权重。它不是连续训练的完整恢复证明。README该已知限制与源码一致，不能推为当前所有PEFT版本永远不支持恢复。
- get_accelerate_model的n_gpus仅CUDA/XPU分支赋值，这份历史脚本不是现成CPU入口；本次只读，不安装运行。CPU机制实验应原创实现，不下载7B权重。
- 默认generation参数do_sample=False，与论文聊天评测p=.9/t=.7不是一回事；不能用默认脚本重现正文评测声称。

## 依赖的实际局部阅读

| 文件 | 实际已读行（含端点） | 所确认的机制 |
|---|---|---|
| PEFT src/peft/tuners/lora.py | 46–117、183–318、639–834、1092–1146 | target regex或后缀；Linear初始化/merge/dropout；4bit adapter分支 |
| PEFT src/peft/utils/other.py | 62–108 | 冻结base、FP32转换、checkpointing时要求输入embedding输出梯度 |
| PEFT LICENSE | 全201行 | Apache2，缓存原许可；未复制实现进实验 |
| bnb functional.py | 169–188、236–353、570–924、1454–1514 | 分页API/码本/块量化与DQ/反量化/单向量推理分支 |
| bnb nn/modules.py | 141–233 | Params4bit打包初始化及Linear4bit compute_dtype |
| bnb autograd/_functions.py | 494–579 | 解量化浮点线性前向与输入反传；base梯度None |
| bnb optim/optimizer.py | 242–324、373–445 | 状态prefetch、按参数元素数选择分页、32位双状态 |
| bnb optim/adamw.py | 全39行 | paged与32bit/8bit是两个独立选项 |
| bnb csrc/kernels.cu | 223–337、727–900 | NF4二分阈值/解码、相邻两值高低半字节顺序、块scale |
| bnb LICENSE | 全21行 | MIT，缓存原许可 |

首次较长输出在PEFT merge附近截去少量行，已再次单独读779–806补齐；不把截断输出当完整范围。以上之外的代码未读；特别没有审阅全部CUDA kernel/编译/多卡后端。

PEFT0.4.0的target list用`key.endswith(target_key)`，字符串用re.fullmatch。现代版本可能改变，课程采用该版本时要写版本。普通Linear提供显式merge/unmerge；本次所读Linear4bit类只有额外adapter分支，不能把微软loralib的eval自动merge规则直接套到PEFT4bit层。准备kbit时的输出requires_grad为反传/重计算服务，不是把embedding权重解冻。

bnb0.40.0的NF4码本与论文附录E一致。量化输出是uint8[(N+1)//2,1]，每个字节高半存先到数、低半存后到数。NF4是码本索引，不是有符号4bit整数值；精确0的索引7，即0111。quantize_4bit要求CUDA，故本次不会调用其CPU路径冒称原版运行成功。

双量化在functional.py 831–837减去absmax均值，用blocksize256的quantize_blockwise；该函数默认create_dynamic_map，**不是直接调用create_fp8_map(E4M3/E5M2)**。论文笼统说FP8，教学要说8bit量化scale并注明本实现动态码本；不擅自替换成现今硬件FP8格式。原始NF4和scale量化误差应分别计算。

MatMul4Bit backward只返回grad_A（输入）、可选bias，量化base grad_B为None；dequantize后转grad_output.dtype再matmul。这是冻结参数仍传输入梯度的明确代码证据。单向量无梯度且维度整除blocksize时另用gemv4bit，这条推理分支不能证明训练也是原生4bit乘法。

分页选择条件是参数p.numel()<100000时不分页，大参数才get_paged；不能用旁边“>1MB”注释替代实际阈值。32bit Adam双状态各4byte/adapter参数，paged改变驻留位置而非变成8bit。没有测CPU/GPU迁移、峰值或速度，也没有声称这份历史实现可在当前环境直接运行。

后续写作以机制推导为主；这些代码差异进入必要版本说明与排错，不把正文写成上游bug清单。
