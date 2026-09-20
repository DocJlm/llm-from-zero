# OLMo固定模型卡与小配置：第一批

2026-09-20，root全文读七张官方卡和七份config.json，共14文件。包括表格逐行和代码；仅链接的logo/图片和外部资料未读。固定revision/SHA见`research/manifests/olmo-model-cards.json`，实际阅读见`olmo-cards-reading.jsonl`。未运行卡片下载权重、量化、集群微调或生成示例；示例回答只属于卡片展示，不能当本书实测。

## OLMo2的四个尺寸

1B/7B/13B/32B配置分别是(层数,宽度,FFN,Q,KV)：(16,2048,8192,16,16)、(32,4096,11008,32,32)、(40,5120,13824,40,40)、(64,5120,27648,40,8)。全部ctx4096、eps1e-6、theta500000、无bias、不绑embedding、存储词表100352、EOS100257/PAD100277；配置写torch_dtype=float32，不能据此当全部训练计算/权重实际dtype的独立证据。32B另有bos=eos，其他三份未写bos。

四卡阶段表明确13B/32B各3×100B+300B，支持报告600B分支总支出，仍与CORE README32B仅三分支500B不一致。1B卡说选ingredient3，无参数平均；1/2是探索支路，读者的开发总预算不能从最终单条谱系倒推。训练表1B用GRPO、7/13用PPO、32用GRPO，不能按家族名字统一后训练算法。

1B卡的评测表标Instruct，不应抄作base效果；把1B对照写作Llama3.1是原卡命名疑点，Meta小模型属于3.2，正式稿不沿用该行错误标签。7/13/32卡base均值覆盖指定英文任务，别当中文学习助手能力结论。32B卡把AGIEval到TriviaQA整段叫unseen；OLMo2报告明确GSM8K中200题用于开发而最终测试全集，卡片这一粗分类不能取消选择集重叠的事实。

7/13卡“下版Transformers支持、先装main”和1/32卡vLLM.7.4未发布是历史安装文字，非本书当前环境要求。`inputs.input_ids.to('cuda')`不赋回也不自动迁移整份输入；示例Python代码有bash围栏，复制步骤需要重写。32B微调例路径也与当前固定tree层级不同；本书将提供经过核查的小实验命令，而不是直接复制这些旧命令。

## OLMo3 Base：同一格式下再算参数

7B/32B HF配置分别32/64层，宽4096/5120、Q32/40、KV32/8；3层local4096接1层global，全部64k上限、YaRN8/old8192/beta32和1、attention_factor1.2079441541679836、theta500000、BF16声明、untied。HF vocab_size是100278，CORE训练模型用100352对齐，转换前后参数行数不能混算。配置每项layer_types已逐项读，不能只按标题猜模式。

Base卡说明7B pre5.93T+mid.1T+long.05T=6.08T；32B pre5.5T+两份mid.1T+long.1T=5.8T全部分支账。32B卡pre占94.83%=5.5/5.8，同报告表13所写6.2T仍未统一。7B卡特别说明早期领域取舍三份mid研究从2T pre checkpoint出发，不能拿它们当最终5.93T模型的同点消融。

两张Base卡均写32B最终平均**四个**long checkpoint，CORE README写三个；报告附录待另一代理读完再交叉，现保留原文差异。不把同一long轨迹几个checkpoint平均说成几个完整独立long训练。32B卡末尾仍写manuscript forthcoming，但正文论文实际已取得，卡片维护状态不代表当前没有报告。

两个长表同时含Gen2MC、真实生成、RC、子组均值和单任务；汇总不能把所有列一视同仁重复平均。7B代码指标明显改进时HellaSwag/常识/某些知识仍可退步；32B也不能按Code均值40.0对比20.5就说所有能力翻倍。表中分数是该资料评测，代码运行范围另见维护记录。

## Think卡：建议设置、模板、配置分别核

Olmo-3-32B-Think固定`f2edda15216e738ef2bb73771e11890e152b2112`，明确前身Think-DPO，new_version指向3.1-32B-Think，后者尚待独立获取。架构与32B Base同主参数，但config的use_cache=false；若正文给缓存推理命令，必须明确覆盖/调用约定，不能只按通用经验默认已开。

卡片建议T0.6/top_p.95/max32768，输入文本例却不应用所列chat_template；一个generate例未写do_sample，仍需generation_config确认，现不直接判其必然贪心。所列chat格式有system/user/assistant、im_start/im_end、think边界，纯字符串例与实际分词器模板不能混为一体。

SFT→DPO→RL各列不是全数上升：IFEval83.9→80.6→89.0，PopQA33.1→37.0→31.9，AE2LC69.1→78.6→74.2，HumanEvalPlus90.0→91.6→91.4。公开阶段权重的价值是允许检查取舍，不是为固定单调进步故事作注脚。卡的32B阶段文字却多次写7B数据集名字，正文应回报告和实际配置确认，不能自认全家族数据完全相同。

所有卡均标英语，中文课堂使用应单列自己的任务评测。Apache标识来自各模型卡，不代替数据集各自许可说明；此处不展开法律适用建议。

## 补读：3.1与实际输入模板

同日补读6文件全文：3 Think的generation_config9行、tokenizer_config189行、chat_template16行，以及3.1 Think卡237行/config100行/generation_config10行。SHA/revision在`olmo-model-cards-supplement.json`；来源状态在`olmo-cards-supplement-reading.jsonl`。logo/远端tokenizer.json/3.1自身模板仍未读，不能因家族相近补成一样。

3.1固定revision832c3f543499af8fe68b88359501de9cb7840544；其模型配置仍64层40Q8KV、100278词表、YaRN8、use_cache=false，主要结构没有据此变成新一代架构。卡的3/3.1 Think共用SFT和DPO入口，3.1的RL演进由报告给出更完整证据。表中3→3.1：IFBench47.6→68.1、Safety68.8→83.6，但BBH89.8→88.6、GPQA58.1→57.5、AE2LC74.2→69.1。版本号不意味着每个任务都变好。

3 Think generation_config未设do_sample，3.1新增true。使用已安装Transformers4.57.6的GenerationConfig.from_dict实际检查：前者do_sample=false且发出T/top_p可能忽略提示，后者true；两份GenerationConfig实例的use_cache默认true，与model-config false不同。只验证配置实例，不声称已经核实整个模型加载时的合并优先级。正式命令显式指定采样与缓存可避免让读者依赖隐含优先级。

Think实际模板先检查消息中是否存在system，若无则补简短默认system；若有，缺functions字段会追加“当前不能调用函数”及空functions标签。不是卡里两者完全相同的简图。中间assistant加im_end，最后assistant直接加EOS，不额外im_end；请求add_generation_prompt时追加assistant与`<think>`。functions/function_calls值按字符串拼接，返回角色叫environment，不能直接塞现代通用tools对象就说协议兼容。added_tokens_decoder全部22项已读，im_start/end是100264/100265；其中没有独立think条目，完整tokenizer正文未读，不能由此断言任意字串的最终分词结果。

`research/olmo-template-evidence.py`在本地Jinja对4个原创输入实际渲染，核默认/显式system、最终EOS、environment与generation prefix；结果`olmo-template-evidence.json`。只处理模板文字和配置，没有执行函数、分词、权重推理或生成所谓真实回答。模型卡范例只展示说法，本书输入例应明确调用实际chat template。
