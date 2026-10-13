# 1604：LLaVA-1.5作者实现与固定转换版输入路径

2026-10-13。作者实现固定`db93a98096e5d3df5851e63bd06a978f49b038c1`（2023-10-12），选择依据为2023-10-13前最后提交，**不声称等于camera-ready论文精确实验提交**。HF转换检查点固定`llava-hf/llava-1.5-7b-hf@b234b804b114d9e37bb655e11cbbb5f5e971b7a9`。Transformers固定4.57.3、源码commit`47b0e478f324b54f177ea7998a0791870fdd0324`，23个采用源码文件的采集在`manifests/multimodal-connector-source-v1.json`，本地安装文件与对应8个HF源码字节一致。

作者13文件全文新读，train.py只读740/950行：1–120、177–321、406–485、554–751、754–950。Apache LICENSE201行与此前原始LLaVA已读版本字节一致，按`93c352/08a7d8`映射复用，不计新全文。HF七文件全文，processing_utils.py只读499–535、1205–1333、1528–1740、1760–1775，共395/1782行；追加chat_template_utils.py只读374–565，共192/565行。未覆盖的范围保持未读，导入或调用不自动增加阅读计数。

作者阅读工具`c8984e`（配置/编码器/投影/训练脚本/ZeRO）、`875d49`（mm_utils/arch/Llama包装）、`b3acd9/3db0ad`（train选段）、`49aaac`（conversation381行）。HF工具`4962de`（Llava配置/processor）、`02657d`（Llava模型）、`efadb4`（Llama配置/fast tokenizer/loss）、`094a93`（Llama模型）、`6188d2`（processing helpers选段）、`006f92`（模板跟踪选段）。

## 作者标准1.5路径

`mlp2x_gelu`构造Linear(D_v,D_l)→GELU→Linear(D_l,D_l)，两层都有bias。CLIP输出取`hidden_states[-2]`且去CLS，336/14=24，每图576个patch。投影只改变宽度，不把576压成32/64。CLIP tower既requires_grad_(False)，forward又有no_grad；projector在其外执行，保留可训练连接器梯度。

pretrain脚本是13B、plain模板、558K数据、tune_mm_mlp_adapter=true；train先冻结全模型再仅打开projector。脚本关闭im_start/end和im_patch新token，所以不能套原始LLaVA曾学习边界embedding的那一支。阶段二v1模板、665K数据，未打开adapter-only，视觉塔仍冻结，LM和projector训练。checkpointing用输入requires-grad hook不等于解冻embedding权重。旧torch2.0.1/Transformers4.31等依赖只作为历史来源，本批未安装或执行作者训练栈。

作者输入先将图像标记编码成词表外`-200`哨兵，模型在embedding前删去哨兵并插入视觉向量，相应labels插入−100。没有图片的文字样本会有零图像dummy及零长视觉切片，不能说这些样本在语义上都有一张黑图。该处理器与HF转换版的32000词表内占位符不是同一种input_ids合同。

作者的v1训练模板有固定system、USER/ASSISTANT角色、空格与`</s>`交替分隔。preprocess_v1按分轮token长度/指令长度减2做mask，长度不匹配时整条labels设−100；不能保证适用于任意分词器版本。fallback的human前缀保留2位置不等于这个v1分支。plain预训练只保留图像标记加caption/换行，不保留原人类问句。collator先右padding并截原始token序列，再做视觉展开；原文本token长度不等于展开后的模型长度。

finetune脚本显式`image_aspect_ratio=pad`，RGB图先按CLIP均值乘255取整填方形；pretrain未设，默认square分支直接用CLIP预处理。mm_utils推理也根据配置选择pad。按此区别不能把“LLaVA始终中心裁剪”或“始终填充”写成通用规则。

历史arch的变长embedding分支在attention_mask路径使用`_new_labels`，但它仅在labels非None时赋值；这是静态可达性疑点，不是本批运行报错。作者模型/依赖没有执行，不为无关分支做全面修复。

## 转换版文件与张量路径

模型卡和9个配置/模板共10文件、338行全文读过（`044082`）。tokenizer.json只结构化检查normalizer/decoder/postprocessor、32000 BPE基础词表、61249 merges及5个added-token记录；未逐条通读词表。tokenizer.model是已校验二进制，未读正文。weight index只核686键的结构、三个分片映射与4个projector键，未逐tensor载入或逐行阅读完整索引（`97ba38`）。

转换版config为336/14、视觉宽1024、层24/头16、取−2去CLS、GELU两层投影。Llama缺省值由固定4.57.3配置补全并由无权重Config实例核实：宽4096、层32、头32/KV头32、位置上限4096。tokenizer基础32000，加image/pad后32002，而模型embedding/head行数32064，不能擅自resize成32002。巨大tokenizer.model_max_length占位数不是实际支持1e30上下文。

processor先读取像素尺寸，把每个`<image>`替换成576个连续占位字符串，再分词；input_ids中的32000位置在模型中被576×4096视觉特征替换。模型使用image-token-id别名、去CLS、GELU双层、masked_scatter；当前版本会按兼容映射将旧checkpoint键搬到model.*结构，不能手动改名又重复映射。返回的image_hidden_states实际经拼接为二维张量，不能只据旧docstring的四维描述编造trace。

HF实现没有照搬作者CLIPVisionTower的no_grad装饰与冻结设置；实验必须自己声明冻结表。仅eval不够。ForCausalLMLoss将labels右补−100并取后一位，与作者去掉末logit/首label的监督关系相同；不要预先shift再交模型shift一次。num_items_in_batch非None时用sum再除给定分母，不能忽略多rank/累积全局目标数量。

转换版CLIPImageProcessor默认短边336后中心裁剪336。与作者pad前处理的区别已经在相同原创横图上实际观察，不凭模型输出猜。模板逐message先列所有图再列文字，未保持同一message里任意图文交错顺序；assistant分支未自动加EOS。模板.json与.jinja解析后字符串相同。当前模型卡混有原论文arXiv号/150K标签及复制自13B卡片的说明，不能把这些字段当本检查点完整数据谱系。

模型卡代码示例存在缺逗号、`return_tensors`缺等号以及用固定`[2:]`裁生成输出的写法。本协议另写已检查的输入路径；后续生成应按完整input_ids前缀长度切分，不把示例当已运行证据。当前采用类是明确的LlavaForConditionalGeneration，不跟随网页自动生成的最新Auto类名称。

## 权重身份只做远端登记

三份safetensors分片的文件大小/SHA来自固定revision的公开LFS元数据，合计14,126,946,048B；index声明张量payload14,126,854,144B。**没有下载权重、验证本地权重或构造7B模型**。下载字节、参数存储、激活、KV和训练优化器不能混为显存预算。代码Apache与模型卡声明的Llama2许可分开记，不把代码许可泛化到权重/数据。

固定小文件下载、作者tree列举和文件校验不计全文；逐文件已读范围独立写ledger。原作者实现未运行；本批实际调用的是固定HF tokenizer/CLIP图像processor/模板与Config，运行证据见[输入和监督检查](../connector-processor-validation-v1.md)。这不是预训练模型推理或质量评测。
