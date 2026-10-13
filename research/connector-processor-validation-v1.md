# 1604固定处理器与真实分词标签检查

2026-10-13。检查点固定`llava-hf/llava-1.5-7b-hf@b234b804b114d9e37bb655e11cbbb5f5e971b7a9`；只下载13份配置、模板、tokenizer资产及权重索引。三份约14.13GB权重只登记远端身份，未下载；没有构造预训练VLM、生成模型回答、训练或运行GPU/API。

环境起点`7d65f0`：Python3.13.7、Torch2.9.1+cpu、Transformers4.57.3、NumPy2.3.5、tokenizers0.22.1、huggingface_hub0.36.0、safetensors0.7.0、Jinja2 3.1.6。现有环境缺Pillow，`8515fe`→76106→`3184f4`只加Pillow12.3.0，`--no-deps`，既有包版本未改，pip check通过。前后包清单和真实安装日志保存在`connector-processor-environment-v1/`。SentencePiece/protobuf仍未安装；本批显式使用现成tokenizer.json的LlamaTokenizerFast路径，不能声称跑过作者旧慢分词器。

## 实际预处理

`b052d3`→60859→`47c9d1`正常exit0。离线只调用LlamaTokenizerFast、CLIPImageProcessor、LlavaProcessor和无权重Config。原输入为Lab99原创红圆居中、红圆左侧横图、蓝方形，复制原件并登记身份。保存归一化像素的压缩NumPy文件、提示原文、全部ID/attention_mask与JSON报告，不用模型卡图片或伪造特征。

9项基础检查通过：单图576个32000位置、双图1152、pixel_values为`[1,3,336,336]`float32、pad为32001、纯文字无视觉位置、截断图像位置会报错、原生中心裁剪与作者填方形像素不同，以及三份模板输入的真实ID与独立展开文本编码一致。基础词表32000、加特殊token后的长度32002、模型行数32064；读取Config补全得到语言宽4096、32层、32Q/KV头、4096位置。

作者式填充背景实为RGB(122,116,104)，横图384×256先补成384平方；转换版原生流程短边336再中心裁剪。两者不是等价输入。图片数量还需自有协议约束：缺图片却带`<image>`时processor仍返回1个占位token且没有pixels；两个像素输入却只有一个标记时返回576位置和2张图。不要把“processor返回了”解释为图像/标记配对已通过。截到max_length32则实际报27个图token对576个原文标记的ValueError，原错误保留。

完整探测报告6055B，SHA `cf34c6955fe523f8bbd5e10401016af2d4a33d62d3511d787f41c73f05b32efd`，路径[report](./connector-processor-probe-v1/report.json)。这是processor返回/拒绝行为，尚无真实模型前向或回答质量结论。

## 内置助手掩码的实际失败与定位

同一模板分别输入纯文字、单图、双图问答，答案明确写为`A red circle.`。固定4.57.3的`return_assistant_tokens_mask=True`在三例中均返回全0；ID本身与展开后的文本编码一致。这不是模型没有学会回答，而是监督目标标记的边界问题。

追读固定`processing_utils.py`和`chat_template_utils.py`后，实际记录了两类坐标问题：

- 纯文字答案从字符43开始，但第一个答案token覆盖[42,44)，其中前一字符是模板空格。源码bisect_left选择下一个[44,48)区间，再检查它是否包含43，失败后跳过整个生成区间。即使没有图片，也会出现全0掩码。
- 单图原始生成区间[51,65)，576位置展开后变[4076,4090)；双图[59,73)变[8109,8123)。原始字符范围没有随展开更新。即使只修坐标，首token跨空格边界仍须处理，不能把问题只归结为图像展开。

这些为固定快照和具体输入上的实际证据，不声称所有版本/模板均失败；上游库未修改，也未发外部issue或PR。

## 原创标签策略的v1失败与v2修订

第一版策略映射生成区间到展开文本，再按token区间相交选择目标。`6a6c4b`的73项检查虽通过，逐项读出选中token时（`522b4d`）发现多轮样本包含`US`，来自下一轮`USER`：模板追加的末尾空格与后续角色文字合成一个token。**这证明原先检查不足，v1不可作为最终训练标签策略。** 原脚本、报告与所有产物字节保留，不将它改成“本来就通过”。

v2对这个固定模板明确去掉每个generation段末尾由模板添加的一个空格，再映射内容区间；选择与答案内容相交的token，允许跨边界的相邻空白，但若选中token还含答案/EOS之外的非空白字符则拒绝。image/pad/BOS均忽略；EOS只有明确要求时添加单独监督区间；labels不预先shift，交给模型因果loss执行一次。

`bcb8fe`实际8例90项通过：0/1/2图分别不带/带EOS、中文、两轮对话。独立按已知答案原文定位区间交叉核对，逐段解码必须只含对应答案；每个选中token不能带角色文字。8×1178的右padding训练batch已保存，pad和视觉位置均−100，目标数保持一致。

单轮英文目标数4（带EOS为5），中文带EOS为8，多轮为10；两轮选中全文是`A red circle. It has a circular outline.`，不再含USER前缀。单图输入长599，带EOS600，双图1177/1178；它们是实际token计数，不是字符数。右padding是此训练合同，推理仍单独按固定tokenizer的left padding处理。

修订报告12849B，SHA `29fb0dc6f8e92694afcd458a943b6d3f5f76288611ace6d4deabb87a56f00884`，路径[v2 report](./connector-assistant-labels-v2/report.json)。v1报告10859B/SHA `3e54a6bc8dfd89d9a9a775f5246e4d14b799d7e3ea2f5cc2c121cf09784abc2b`仅为保留的失败对照，不计最终策略通过。

## 后续采用条件

完整协议需将图片身份/顺序、每例图片与占位数量、展开后上下文上限、答案区间、EOS、padding和有效目标分母一起固定。不得无条件照抄内置assistant_masks，也不得把这个有范围的v2策略当作支持任意工具调用/音视频/任意模板的通用collator。新模板或含保留标记的文本应重新定义并检查，不能默默沿用字符映射。

本批为真实本地tokenizer/processor执行及原创标签检查；此前Lab100纯数学冻结78文件未改，没有为迁就实现改旧期望。正式CPU至多GPU协议、完整1604正文/交互和站点验收仍待完成。所有upstream读取范围见对应ledger，Datawhale全文新增0；整书Goal active，持续私有备份。
