# Cola：公开实现、配置与评测输出核查

2026-10-26，父提交 `5a8f19f4`。本批接 [全文阅读](cola-primary-v1.md)，不新增论文或Datawhale全文信用。正式内容仍为381正文+7导航，Goal active。

## 阅读和执行范围

固定 [源码提交](https://github.com/ByteDance-Seed/Cola-DLM/tree/7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c)，25个取得的仓库文件中24个全文已读；`cola_dlm/optim.py`仅缓存，未采用其Muon内部实现，也不记已读。中英架构、模型卡和推理说明分别读后映射去重。核心VAE、DiT、注意力、生成、评分以及必要训练入口均有逐项观察。

固定 [HF revision](https://huggingface.co/ByteDance-Seed/Cola-DLM/tree/c1eafdd9cfd8064aeb917d569ef70a075b353eed)，只读两份config和极简params；模型metadata只读身份、日期和文件清单。没有下载权重。详 [39条台账](cola-code-v1.jsonl)及 [manifest](../manifests/cola-code-v1.json)。

执行范围分开记：真实注意力函数；原函数体加固定drift/logits/cache替身；两种配置的9,800参数随机小VAE；对公开既有生成文件的结构解析和复算。没有预训练Cola推理、训练、GPU或新性能实测。

## 实际配置解决了什么

| 对象 | 类默认值 | 发布权重的config | 采用说明 |
| --- | --- | --- | --- |
| DiT块长 | 4 | 16 | 以固定权重配置为准 |
| VAE块长 | 4 | 1 | `block_causal=True`且块长1实现逐位置因果 |
| VAE/DiT patch | 1 / 1 | 1 / 1 | 两处patch不是同一层级的压缩开关 |
| VAE缩放/平移 | 1 / 0 | 1 / 0 | 不能把非默认缩放的行为也视为已核 |
| DiT主层 | 源码LayerNorm、GELU(tanh) | 同一公开实现加载config | 文档写RMSNorm、SwiGLU，与源码不同 |

VAE `encode()`返回后验均值，分布对象另有`sample()`；生成入口没有抽取该后验样本。decoder输入是latent，给出整块token logits，当前块已采出的token不逐个反馈给decoder。因此“causal attention”和“逐token自回归采样”必须区分。

实际`vae.decode`返回Tensor，不支持文档示例中的`use_kv_cache`参数或`.logits`访问；DiT输出字段为`.txt_sample`。缓存存的是K/V，文档的“Q投影追加到缓存”不可照抄。代码在读取缓存后对拼接后的K应用RoPE，不能把缓存当已经旋转过的K再讲一次旋转。

## 可见性与小VAE检查

NA推理的Q是每个样本K的后缀，跨样本不能相互看到。dense训练采用`clean|noisy`；noisy query只看更早clean块与自己的noisy块。flex版本换为`noisy|clean`，相应位置、时间和输出切片也要换，不能仅把同一mask交给另一个布局。

[掩码及小VAE结果](../cola-code-v1/attention-vae-v2.json)包括48个NA条件/1596格、24个dense 2L条件/5040格，以及2520个flex原闭包判定。全部与按样本、位置、copy语义构造的独立oracle一致。flex检查没有执行GPU kernel。

小VAE用同一组随机权重比较两个配置，进行了6次encode、4次decode，共20次Transformer block前向。正常block1配置的批量/单样本差最大约`1.79e-7`，全量/缓存解码差最大约`1.04e-7`，未来位置及其他样本扰动不改变已知前缀。若关闭block mask、仅设`causal=True`，跨样本扰动可造成约0.01619差异；这是另一个配置的边界，不是发布权重已发生泄漏。

非法`Q>K`可产生全部被禁止的行；有限dtype最小值的softmax仍会归一化，不能拿它当非法形状的安全屏障。正常推理须先满足长度合同。

## 生成入口的边界

[27条控制流程](../cola-code-v1/control-score-v2/results.json)执行未改函数体，模型由固定值替身代替。下面是程序行为，不是语言模型能力或速度：

- 块长4、前缀3、预算4，返回1个新token；前缀4、预算1，返回4个。停止按整个生成块计数，之后只裁首块的prompt部分，未最终裁到预算。预算0或负数也会走一块。
- 遇EOS会设置停止标志，但保留EOS和块内后续token；某行先结束时仍随其他行继续生成。被裁掉的prompt片段中出现EOS也可能使循环提前停。
- 正常结束会清缓存，注入异常的路径没有`finally`清理；另一个聊天engine有`finally`，不能把它的保证套到批量评测入口。
- 每个去噪步仍做条件和无条件两次调用，即使首块CFG回退为1；每个生成块还有一次commit，prefill另计。调用数不等于实测速率。
- 每样本种子使用加法组合：id=10000的step0与id=0的step1得到相同噪声。稳定id有助于重排复现，但这个组合不是无碰撞的元组编码。
- patch=2时，一个含部分prompt的patch整体被视为已知；整patch冻结与裁token之间的边界须分别说明。当前发布配置patch1，不能据替身结果推断论文奇偶子集的全部性能原因。

共享`force_complete_prefix_only`标志也检查了：有效正patch情况下，它触发时原整块预算条件本就会在第一块停，因此不另列为已证实的批间提前终止缺陷。`T<1`的示例则揭示了`int(T)`时间网格与归一化分母的不同处理。本书伴随材料会明确定义合法参数，不替上游快照偷偷修复行为。

## 评测协议与已保存输出

8个模板实际检查得到：LAMBADA零示例，RACE和SQuAD各1示例，其余五任务各2示例。RACE保留独立context字段，SIQA也保留情境。模型卡称“零样本8任务”不能代表当前模板；PDF表7的RACE 2shot与公开模板也不同。

MMLU/OBQA/RACE/SIQA的评分接受选项字母、关键词、选项包含及至少0.9的近似文字匹配；HellaSwag/Story Cloze/SQuAD在默认阈值1下采用标准化整段匹配，LAMBADA只比第一词。这不是所有任务统一严格字符串匹配。

64条原创有效fixture和8条非法JSON验证了评分边界：否定句包含正确选项也可能被算对，空预测和空GT可被算对；非法JSON被丢弃，预处理会覆盖输入。只在原创副本上执行这些负例，没有让上游预处理改来源文件。若缺任务，汇总器仍平均已有任务，须同时报告覆盖范围。

对固定提交中保存的6968条响应另作全量结构解析与复算，结果如下；它们没有逐条人工阅读，也没有重跑生成模型。

| 任务 | 正确 / 保存行数 | 当前评分器准确率 | 源CSV |
| --- | --- | --- | --- |
| LAMBADA | 508 / 1000 | 50.80% | 50.80% |
| MMLU | 193 / 1000 | 19.30% | 19.30% |
| OBQA | 115 / 500 | 23.00% | 23.00% |
| HellaSwag | 107 / 1000 | 10.70% | 10.70% |
| RACE | 193 / 1000 | 19.30% | 19.30% |
| SIQA | 284 / 1000 | 28.40% | 28.40% |
| SQuAD | 309 / 1000 | 30.90% | 30.90% |
| Story Cloze | 144 / 468 | 30.76923% | 30.77% |

宏平均26.646153846%，四舍五入26.65%。OBQA与Story的分母解决了“每项1000”的模型卡疑点。此批保存文件无非法JSON、空生成/GT、缺id或重复id；原创负例暴露的风险不能说成这些实际响应已经遭到污染。详 [复算记录](../cola-code-v1/reference-rescore-v1.json)。

## 训练入口与保留未知

固定提交有训练入口，故“只发布推理代码”已不完整。`cola_pretrain.py`冻结已训练VAE，随机初始化DiT，在ClimbMix路径上用2L flow matching训练；默认AdamW的beta2为0.999而论文写0.95，warmup起点也不同。它包含逐块随机split的clean/noisy混合条件，当前实现确有对应训练路径。

这不是论文主线联合VAE、参考encoder KL与BERT损失的完整复现。特殊token微调仅解冻decoder最终层，也不是完整stage1。预训练保存发生在该step更新之前，且未存optimizer/RNG/精确数据buffer；不能称为精确恢复合同。内部VAE预训成本是否纳入原曲线、patch2段scale=0及内部评分协议仍保留未知。

## 依赖与失败记录

首次HF路径按说明假设少了`cola_dlm/`，取得metadata后断言失败，按真实清单修复v2；未碰权重。首次整模块检查缺`einops`，未开始测试。随后缓存官方PyPI `einops==0.8.1`纯Python wheel，校验SHA256后从ignored目录读取，现有虚拟环境未安装或修改。只选读其实际采用函数、PyTorch后端、许可和wheel元数据，不称整库审读。

`rotary-embedding-torch`仍未安装。本批真实小模型只验证VAE，DiT生成用替身；这不妨碍已读源码的结构核查，但不能声称全包import、真实DiT前向或所有注意力后端通过。所有失败日志和原脚本版本保留。

最后审阅修正了本书检查脚本的一处辅助标记：`torch.equal`会把位置相同的NaN也判为不相等，导致“输入是否被改写”误报。改用`allclose(equal_nan=True)`后v2通过，并逐字段确认只有该标记改变，27条生成、模板与评分输出完全一致。v1源码/产物及 [更正记录](../cola-code-v1/harness-correction.json)均保留。

下一步按 [制作接续](../cola-code-v1/adoption-next.md)进入完整教学候选、原创伴随包和正式整合；不再扩成上游聊天/服务/优化器的全面审计。
