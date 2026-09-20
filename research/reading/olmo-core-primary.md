# OLMo-core：发布脚本与实际模块之间的边界

2026-09-20，root 实际静态阅读。固定提交 `0589a034f721f13383d4c1a519df9e6880691212`。获取清单 `research/manifests/olmo-core.json`；本轮19份文件全文、3份模块选定范围，逐文件范围与 SHA 见 `olmo-core-reading.jsonl`。没有安装上游包、运行发布脚本、下载权重、启动集群或调用在线服务。后续依赖核查另记，不把依赖名称当全文阅读。

## 模型公式要沿着构造函数走

OLMo2 7B/13B继承本仓库的 llama2_7B/13B 构造器，宽度4096/5120、32/40层、32/40查询头；`n_kv_heads=None`意味着同数量KV头。32B显式64层、5120宽、40Q/8KV、128维头、FFN27648。1B有两个构造器：原名字18层，v2显式16层；不能只查到 olmo2_1B 就称它等于旧训练器发布的1B。仓库的 llama2_1B 注释也明确是自建尺寸，不是 Meta 发布的 Llama2 1B。

共同的 llama_like 配置开启 RMSNorm、无bias、eps1e-6（OLMo构造器覆盖）、RoPE theta500000、reordered_norm。`use_head_qk_norm=False`一直传到 Attention，Q在`Hq*Dh`轴、K在`Hkv*Dh`轴归一化，然后拆头。对于32B，这分别是5120和1024维，不是给每个128维头单独归一化。归一化的可学习向量也是这两个长度，影响参数账。

ReorderedNorm 的计算是 `h=x+Norm(Attention(x))`，接着 `h+Norm(FFN(h))`，ResidualStream的具体alpha/dropout算子待补读。它不是将标准Post-Norm的整个残差和再做norm；FFN吃的是已经经过第一条残差更新的h。与OLMo2报告公式2所印旧x不一致时，讲解以明确计算图说明，不照着有歧义公式抄。

RMSNorm内部默认FP32计算统计量、做仿射，再转回输入dtype。QwenRMSNorm/NemotronRMSNorm改了转回dtype与仿射的先后；相同纸面公式并不意味着低精度逐位相同。可选Quack/FlashAttention实现只是已读封装，不代表依赖kernel读完或实测。

OLMo3这些构造器沿用OLMo2骨架，加 `[4096,4096,4096,-1]` 滑窗图案；首层不强制global，最后一层强制global。窗口4096包含当前位置，传给后端是`(4095,0)`。全局层仍有RoPE，默认`no_global_rope=False`。本轮未读实际attention backend和KV管理器，不把屏蔽范围当成实际缓存节省。后续GDN/MoE等构造器与模块仍未通读。

## OLMo2：三个预算口径别合成一个

32B pretrain脚本全局batch是 `2048*4096` **token**，不是这么多序列；LR6e-4、warmup2000步、z-loss1e-5、调度时域6.5T。官方README选择721901步附近、约6056B token的检查点，所以“代码计划最多训多久”与“后训练从哪个检查点出发”不同。HSDP的副本组按world_size//64构造，大集群还改变microbatch/重计算策略，不能省去world-size条件。

README列32B退火三份：seed1110/100B、seed2662/100B、seed2662/300B，共500B；已全文读的OLMo2 v3报告p7/p20/p26明确四份（3×100B+300B），共600B。当前不能确定少列的一份具体seed或路径，保留差异。参数平均不是输出集成；读者的资源账需分别列最长单分支、全部分支支出、合成后参数量。

退火脚本默认seed34521、100B、线性降到0、起始LR从checkpoint读取；正式发布种子应来自启动覆盖而非这个默认值。其自定义DataMix打开相对路径`src/scripts/train/anneal/{mix}.txt`，初步固定树索引另有OLMo2层级；需核目录，不能把未经验证的命令直接交给读者执行。pretrain DataMix名字与README所写1124名称也待枚举/文件映射核对，不仅根据名字断定数据不同。

## OLMo3：阶段谱系需要同时检查恢复入口

README给7B pre5.93T→mid100B→long50B；32B pre5.5T→两份100B mid参数平均→long100B，再平均long末尾三个检查点。后者不是三个独立100B长文训练。表中5.93T/5.5T指预训练阶段，不能作为整个项目总消耗。

7B第一脚本ctx8192、全局batch2^22 token、5T cosine时域、hardstop597046；第二脚本从596047恢复，差999步，延伸到7T调度但hardstop一轮数据。这个不一致只能说公开脚本衔接有缺口，不能据此改写已发布模型训练史。mid从step1413814继续，100B预算、batch2^21、seed1337、保留优化器但清空trainer计步，LR约2.071235285e-4。

7B long脚本ctx65536、YaRN factor8（old8192，beta_fast32/beta_slow1）、CP8/head_stride4、文档长度生成/文档内mask、FP8=true、无激活重计算；从midstep47684恢复。但max_duration仍5T、hardstop597046、注释仍“延伸到7T”，与README50B明显不一致。不能将它标为“完整复现50B”的最终命令。还需已保存的实际运行配置或启动覆盖证据。

32B pretrain是8k、batch2^23、LR6e-4、warmup2000、一轮数据、HSDP shard64、重计算budget.5、FP8=false；mid两份均seed42069、各100B、batch2^22、不同mix、从step656000恢复优化器而清空trainer。它们是两条分支，不是顺序200B。

32B long脚本的100B/64k/YaRN8/CP8与README一致，shard8、重计算budget.3、FP8=false；可是有效load_path仍是pretrainstep656000，mid-soup路径仅在注释。这与“先mid soup再long”的文字流程不一致。实际训练命令可能覆盖它，但本轮没有看到，不能代填。7B与32B long的FP8和并行不同，也说明不能把某个长上下文配置推广到全家族。

训练中读到的gold-BPB任务是在参考答案上计语言模型概率，不等于模型生成并通过测试。日志回调默认禁用、checkpoint同步保存、源码save_overwrite=true均只是上游配置观察；本书实验继续使用独立输出和拒覆盖约定。

## 损失函数与旧训练器有何区别

core普通CE实现先将logits转FP32。z-loss均值分支乘有效mask后除有效目标数；旧OLMo固定实现除总行数。因此有padding时同一个lambda的含义可能不同。core的`reduction=none`仍没有给z-loss乘有效mask，调用方必须明确处理。这里的CE模块要求labels形状等于logits去掉词表轴，不负责把标签右移；不能把输入/标签对齐逻辑想当然塞进这个函数。

core包装器确实把z_loss_multiplier传入，但采用 `self.z_loss_multiplier or 1e-4`：设0会回落到1e-4，而None才关闭计算。这不是旧训练器“没有传配置”的同一个行为。分布式mean归约和Liger fused依赖本轮未完整核查，不能在不了解调用mask/分母的前提下作整体训练正确性结论。

这些差异主要用于教读者核对“表格配置→启动覆盖→运行保存配置→实际模块”的过程。正式教程不做错误清单，也不拿静态疑点解释未经实测的模型质量。后续原创实验可用小张量清楚演示full-projection norm、z-loss与参数平均，再链接已有packing、恢复和长文实验。

## 补读四份依赖与固定目录元数据

同日另完整读 DataMix包143行、TokenizerConfig159行、ResidualStream19行、FeedForward283行，来源在 `olmo-core-stage2.json`，实际记录在 `olmo-core-supplement-reading.jsonl`。初次误用mixes.py路径404，按实际树改成mixes/__init__.py；不把错误下载算来源。完整固定树840项、truncated=false只是目录元数据。

目录确认有`src/scripts/train/OLMo2/anneal/dolmino100.txt`和300文件，没有脚本硬编码的`src/scripts/train/anneal/`路径。标准仓库布局下该相对文件打开不能直接成功；本轮没执行训练，也不知道历史运行cwd/外部挂载，不扩大结论。DataMix.OLMoE_mix_0824确实取同名txt，枚举没有1124别名；具体数据文件尚未逐行读，不能据此说语料内容必不同。OLMo3 official预训/mid/long的路径占位符替换成`allenai/dolma3-tokenizer`，源码注释称与dolma2完全一样，但实际tokenizer文件版本仍待独立核验。

TokenizerConfig.dolma2是100278词表、EOS100257、PAD100277，128对齐给100352行；pad不是为词表添加可解码新词。sig-dig版本是独立identifier，不能只对ID数量认定相同。from_hf读取模型/分词器配置字段不比较完整分词规则，也没有显式revision参数。ResidualStream明确返回`residual+alpha*dropout(branch)`，默认alpha1/dropout0，补齐了上节计算图的最后依赖。FeedForward无bias SwiGLU为`w2(SiLU(w1(x))*w3(x))`，参数3dm；num_flops_per_token用6倍参数估计训练量，不含激活逐元素运算等全部成本。nGPT子类虽完整读了，不称OLMo默认使用它。


## YaRN范围补核

root补读CORE TransformerConfig.with_rope_scaling完整helper（1974–2018行），默认full_attn_layers_only=True，跳过滑窗层，仅给全局层新增独立配置。又读本地Transformers4.57.6 OLMo3模块147–185、338–360、401–425行：滑窗rotary显式default，全局rotary读取缩放配置，forward按层选对应position embeddings。因此不能把HF顶层rope_scaling字段理解为所有层都使用YaRN。这项与OLMo3报告仅全局层缩放一致。只登记这几个范围，不称整个HF模块全文已读或真实模型推理已执行；逐项SHA见olmo-rope-scope-reading.jsonl。
