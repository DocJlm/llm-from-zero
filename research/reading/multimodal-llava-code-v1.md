# 1604：早期LLaVA代码与固定依赖阅读

2026-10-13。主仓库固定为 [`haotian-liu/LLaVA@4b29306ba46e9be8d281e6a7cfb668544a033ce8`](https://github.com/haotian-liu/LLaVA/tree/4b29306ba46e9be8d281e6a7cfb668544a033ce8)，提交时间2023-04-19 16:47:46 UTC。这是2023-04-20之前最后一个公开提交，接近首次发布；不是已证明对应NeurIPS正式版所有实验的精确训练提交。

主仓库的README第62行与pyproject第19行都钉住 [`haotian-liu/transformers_llava@26356f0d07bacfb3857dafc7f8a519304b4c0572`](https://github.com/haotian-liu/transformers_llava/tree/26356f0d07bacfb3857dafc7f8a519304b4c0572)。这里的`transformers.LlamaForCausalLM`包含作者修改，不能用当前安装的Transformers类替代后声称读到了原实现。

## 实际范围和版本证据

主仓库9个文件全文已读：README279行、LICENSE201、pyproject30、conversation263、train502、constants4、extract_mm_projector33、eval_gpt_review_visual116、summarize_gpt_review26。工具块 `801fbd`、`e163fa`、`0316c7`。目录74个文件的列举不等于其余65个文件通读。

依赖分支：configuration_llama112行和LICENSE203行全文读（`b302b1`）；modeling_llama共1030行，仅读1–69、443–928（`941245`、`ddec91`），另做符号定位搜索，**不标成整文件或整个Transformers通读**。这覆盖本次采用的因果/填充掩码、图像特征注入、语言模型前向、shift与生成输入；未读的注意力内部、分类器等不纳入接收。

三个代码清单在 `research/manifests/multimodal-llava-{code-intake,code,transformers}-v1.json`。12个所采源文件的长度和Git blob SHA-1均与固定树核对，同时保存SHA-256；它们位于忽略的`.references/`。台账 `multimodal-llava-code-v1-ledger.json`逐文件区分全文/限定段与具体观察。没有安装旧分支、导入/执行上游代码、调用API、下载权重或跑训练；以下涉及缺陷的是静态观察，不伪装已运行失败。

## 视觉序列怎样进入语言模型

- `train.py:182–200`把文本中的`<image>`展开成若干`<im_patch>`占位符，可在前后加入`<im_start>`/`<im_end>`。这里先占据序列位置；不是把连续图像表示量化成词表中的普通词。
- `train.py:279–295`先用图像处理器得到像素张量，再以实际高宽除以硬编码patch14计算占位数。默认走处理器预处理；keep分支有另一套尺寸路径。`train.py:418–433`又从视觉配置推导patch数/视觉宽度，并创建`nn.Linear(vision_hidden, language_hidden)`。这两个长度来源不能仅凭变量名认为永远一致，原创实验要检查真实展开长度与特征序列长度。
- README两阶段命令显式选择`mm_vision_select_layer=-2`，而参数缺省值是−1。依赖`modeling_llama.py:590–604`选择对应hidden_states并去掉第0个CLS位置。作者公开命令采用倒数第二层patch序列，不能拿参数默认值解释那条命令。
- 视觉编码在`no_grad`中，线性投影在其外（590–608）；输出仍保留patch序列长度，再映射到语言宽度。线性层缺省含bias，不能把论文简写`WZ`无说明当成代码没有bias的证明。
- `modeling_llama.py:612–645`以连续视觉特征替换占位符的嵌入，序列总长度不因这次等长替换再增加。有起止标记时保留标记自身的文本嵌入；不带标记时检查patch占位数量与连续性。后者不是任意位置散布的token替换。
- 替换后仍经过普通decoder掩码与层（647–708）。`_make_causal_mask`实际保留下三角含对角，即使其docstring误写bi-directional，也不能据注释把语言侧变成双向注意力。标签忽略和注意力可见性是不同掩码。
- `prepare_inputs_for_generation`在已有缓存后取末token；图像编码路径在单token推理时跳过（587、884–904）。这解释了为何不必每生成一个词重新编码图片，但未实测该旧分支缓存的运行行为或速度。
- `configuration_llama`缺省类似7B、hidden_size4096；这不是13B checkpoint的配置。分支中的dummy256×1024只说明实现写死了该占位形状，不能把它当成对所有视觉塔、分辨率或语言模型宽度的合同。真实模型采用前仍需固定checkpoint和processor配置。

## 阶段一并非只有一个布尔开关

`train.py:423`冻结视觉塔；442–446在适配器模式先冻结模型，再开启投影参数。可是启用图像起止标记时，469–474还开启整个输入嵌入参数，并冻结输出头。依赖分支576–581在每次前向前恢复输入嵌入除最后两行外的旧值，以保留两个新增起止标记的学习。

因此必须分清：论文以“只训投影”概括阶段一；所读公开实现还有标记嵌入处理；参数张量的`requires_grad`范围、优化器看到的参数以及跨前向实际保留变化的行又不相同。不能把“每次恢复旧行”写成“从不为旧行产生梯度或优化器状态”。这个版本不是现代实现常见的逐段detach写法。

语言decoder前向不在视觉塔的`no_grad`块内。即使语言权重冻结，计算图仍可把损失对视觉输入的导数传回投影。拟议CPU实验应该分别检查权重更新、梯度是否存在和输入梯度，不能以loss能计算就判定学习路径成立。

第二阶段不启用`tune_mm_mlp_adapter`时，视觉塔保持冻结，语言部分和投影正常训练；仍需按实际CLI和checkpoint核最终参数。README给出的历史命令写`fastchat/train/train_mem.py`，但固定树实际路径在`llava/train/`。本记录不把这份README当成今天复制即可运行的协议。

## 标签、边界和损失的实际写法

`train.py:150–158`先屏蔽header，再对human段从`cur_idx+2`屏蔽到该段末尾：保留了段首的两个token位置。`_add_speaker_and_signal`使用`### `、角色名、冒号、换行，并在整串结尾追加`### `。assistant段没有用相同方式屏蔽。

这能关闭“原实现严格只监督助手正文”这个错误概括，但还不能仅凭字符认定保留下来的两个token正好是什么。代码单独分词header/各段来累计长度，与整体分词结果的边界可能有关；需要原tokenizer及精确样本才能逐位置对齐Table2的绿色STOP。**当前没有运行tokenizer，不宣称论文表格每个着色单元与此实现完全一致。**

`DataCollator`以pad ID补input_ids、以−100补labels，attention_mask由非pad位置生成。语言模型损失明确使用`logits[..., :-1, :]`对`labels[..., 1:]`，展平后调用默认`CrossEntropyLoss`（862–870）。本书原创合同要写清有效label位置与分母，并另行核所用运行库的归约；不能把batch平均、token平均和全部输入长度混在一起。图片/问题位置不直接受监督，并不意味着它们对回答没有影响。

## 数据装载与裁判聚合

- `LazySupervisedDataset`从一个JSON列表按索引取记录，没有三类数据的显式分类重采样器。所读主程序把数据集交给外部Trainer；没有读Trainer采样实现或实际训练数据组成，因此只记录“本文件没有实现逐类均衡”，不从这里证明全部论文实验的采样比例。
- `eval_gpt_review_visual.py`把captions、框、问题和两个回答按纯文本送给GPT-4；没有上传图片。第一行解析成两个浮点数，解析失败写`[-1,-1]`，所读汇总脚本没有过滤这类值。不能假设评分失败自动排除或分数一定在1–10范围内。
- 评审输入按三文件`zip`配对，没有在所读段核同一question_id；因此原创评测设计必须用稳定ID连接并拒绝缺失/重复，不能复制成仅依赖行顺序的协议。
- `summarize_gpt_review.py:19–24`既按类别收集，也将所有pair放入all。先对两位助手分别算平均、各四舍五入三位，再算第二位/第一位×100并保留一位。是**均值之比**，不是逐题比值的平均，也不是三个类别百分数直接平均。这解释了为什么仅拿论文三个分类百分数不能重建All；本次没有论文原始评分文件，未复算85.1。
- 静态风险还包括两位答案ID的fallback写法、未作空集合/零分母防护；这里只服务本章采用口径，不扩张成对旧项目全部服务端的审计。

## 与本书实现有关的静态限制

保留以下观察用于设计拒绝用例，尚无运行复现：

1. 不带起止标记的分支没有递增`cur_image_idx`；带标记分支在一个样本含多个图片段时反复从原`cur_input_embeds`构造，最后只append最后一次结果。不能据此早期代码宣称任意batch、多图或混合纯文本都已验证正确；本章第一版原创实验应显式限定单图，并用ID检查配对。
2. 无图片占位样本的dummy路径不增加图像索引；而数据集会给纯文本样本生成零图片。混合样本时图像批与索引策略需单独核，不能把有dummy当成完整正确性证明。
3. `extract_mm_projector.py`实际抽出包含`mm_projector`或`embed_tokens`的权重，文件名不代表只存线性层。训练器438–440先把所有键按最后一段改名传给投影，未过滤`embed_tokens`；这与提取器输出有静态键覆盖/shape不兼容风险。没有运行此恢复流程，所以不称为已复现报错。
4. 非lazy数据集构造函数不接受调用方传的multimodal_cfg；公开命令都开启lazy。它不是不加说明即可走默认值的完整现代运行入口。

LICENSE文件为Apache2.0；README另列数据/模型的历史研究用途和外部条件。记录两者分别适用的材料，不把代码许可推广为权重/数据许可。本次只提交原创阅读笔记、清单与采集工具，不提交上游源码或派生模型。

## 接续决定

原论文阅读疑点已有部分闭合：公开命令使用−2且去CLS；视觉塔无梯度、投影/语言输入保留梯度路径；线性层带bias；起止嵌入有额外学习；STOP不能概括成助手正文专属监督；裁判汇总是均值之比。

保留未知：原tokenizer精确边界、论文精确训练提交与后续修订、checkpoint实际宽度/处理器、三类数据真实比例、原评审分数重算、所有静态风险的运行表现。当前不安装旧分支去追求无关产品全面复现。下一步读取BLIP-2和Flamingo采用的一手材料，再设计1604的完整原创输入、形状、因果掩码与CPU至多GPU实验；未开始Lab100或正式正文。
