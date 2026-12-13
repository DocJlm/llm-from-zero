# 训练表里的 38.83 亿和模型名字里的 7B

2026-12-14。回看 self-llm 固定版 [DeepSeek](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/DeepSeek) 和 [ERNIE-4.5](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/ERNIE-4.5)。早先文字阅读记录见 [7B 部署与 LoRA](systems-batch24-self04.jsonl)、[QLoRA 和 MoE](systems-batch25-self01.jsonl)、[其他两个笔记](systems-batch25-self05.jsonl)及 [ERNIE](systems-batch34-self04.jsonl)。本轮按原始图和笔记保留的输出核数。单元编号从 0 开始。

## 先查打印的分母

第 05 课 Notebook 的单元 16 显示 7,864,320 个可训练参数，占 3,882,602,496 的约 0.20255%。可以把这两个整数都算回来。

按 [DeepSeek LLM 7B Chat 配置](https://huggingface.co/deepseek-ai/deepseek-llm-7b-chat/blob/afbda8b347ec881666061fa67447046fc5164ec8/config.json)与单元 10 保存的层形状，30 层，每层四张 4096 × 4096 的注意力投影表，前馈层还有三张 4096 × 11008 或其转置。合起来是 6,071,255,040 个权重。输入嵌入和输出头各有 102400 × 4096 个，61 组归一化各有 4096 个。把后两项加进去，基座共有 **6,910,365,696** 个逻辑参数。

[bitsandbytes 0.41.1 发布包](https://pypi.org/project/bitsandbytes/0.41.1/#files)中 functional.py 的 quantize_4bit 在第 816 行按每两项一个 uint8 元素向上取整。本例各张矩阵都是偶数个权重。按[教程指定的 PEFT 0.4.0 打印方法](https://github.com/huggingface/peft/blob/v0.4.0/src/peft/peft_model.py#L386-L404)直接数包装后的元素，可复原笔记输出。

| 部分 | 计算 | 计数 |
| --- | --- | ---: |
| 七张线性表，30 层 | 6,071,255,040 ÷ 2 | 3,035,627,520 |
| 两张词表 | 2 × 102400 × 4096 | 838,860,800 |
| 归一化 | 61 × 4096 | 249,856 |
| 四张注意力投影的适配器 | 30 × 4 × 8 × (4096 + 4096) | 7,864,320 |
| 加总 | 打印方法下的分母 | 3,882,602,496 |

若问可训练参数占全部逻辑参数的比例，则用 7,864,320 ÷ 6,918,230,016，约 **0.11368%**。这些数字都不能直接填入显存预算，还缺量化尺度、数据类型、梯度、优化器和激活等信息。[PEFT 0.19.1](https://github.com/huggingface/peft/blob/v0.19.1/src/peft/peft_model.py#L870-L899)对 Params4bit 会按存储元素宽度换算。没有保留当时完整运行环境，能确认的是算术与该组输出符合。

同目录第 05 课 Markdown 第 126 行列了七个投影，Notebook 单元 14 只选四个。若加上三张前馈表，按同样秩 8 计算，会多出 30 × 3 × 8 × (4096 + 11008) = 10,874,880 个，合计 18,739,200。第 04 课笔记也选七个，但没有保存执行输出。第 05 课的训练单元 20 没有输出，另一个单元打印回答不足以补证训练完成。可对读[低秩更新](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md)与[量化基座](../../docs/zh-cn/course/10-finetuning/qlora-quantized-base.md)。

### 用 ERNIE 再算一次

[配置](https://huggingface.co/baidu/ERNIE-4.5-0.3B-PT/blob/b565cf6caebdb7a1eadf00100857b1ed5e044f12/config.json)给出的 head_dim 是 128。结合[投影构造代码](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/ernie4_5/modeling_ernie4_5.py#L177-L202)，16 个查询头的总宽度为 2048，2 个键值头的总宽度为 256。不能直接用隐藏宽度 1024 代替这两个数。

七个投影都加秩 8 的适配器，18 × 8 × [2 × (1024 + 2048) + 2 × (1024 + 256) + 3 × (1024 + 3072)] = 3,022,848。输入和输出共用一张词表，基座为 360,748,032，加适配器得 363,770,880，与第 17 格两项都相符。这里用 4.57.3 交叉检查形状，下面的分词复核另用课程所写的 4.53.0。

## 两个标记怎样进入标签

用[固定的 3,729 条数据](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/dataset/huanhuan.json)在 CPU 上分别编码题面、回答，再按笔记追加一项。对照组把同一份文字先拼起来再编码，比较时双方都去掉最后人工追加的那项，保持输入一致。

| 处理方式 | 最长题面段 | 最长整条 | 截断上限 | 末两个监督编号 | 分段与整句编号不同 |
| --- | ---: | ---: | ---: | --- | ---: |
| 7B 第 04、05 课共用代码 | 222 | 240 | 384 | 100001，100001 | 0 / 3729 |
| ERNIE 笔记 | 228 | 243 | 1024 | 100272，2 | 1433 / 3729 |

[DeepSeek 分词器配置](https://huggingface.co/deepseek-ai/deepseek-llm-7b-chat/blob/afbda8b347ec881666061fa67447046fc5164ec8/tokenizer_config.json)把填充和结束设为同一编号。回答字面串里已加一次句尾，追加填充编号时又加了一次。角色名也在监督段里。ERNIE 的[配置](https://huggingface.co/baidu/ERNIE-4.5-0.3B-PT/blob/b565cf6caebdb7a1eadf00100857b1ed5e044f12/tokenizer_config.json)将 100272 用作分隔符。第 5 格又把填充符指定为句尾 2。两份笔记的末项都留在 labels，注意力掩码也为 1。

ERNIE 另有一个可复核的差别。Markdown 第 190 行选择慢分词器，未见笔记中的填充符改写。单独按这个设置读固定文件，3,729 条在追加末项前与快速版逐项相同，但原填充编号是 0，末尾就变为 100272、0。这里分别测试设置，没有运行整篇教程。

用自写的“首都？”和“北京”看分段边界。ERNIE 把提示中角色名后面的空格单独编码为 93919，回答开头的“北京”为 3991。整串编码后，空格和“北京”合成 42854。用旧提示长度去遮新序列就会遮掉答案的开头。这个反例针对混用两种处理路径，教程本身走分段拼接。实际检查中这批数据没有触发上限，也没有出现监督标签全部丢失的样本。

两套笔记都用第 0 条显示完整输入、用第 1 条显示部分标签。两个例子在[旧数据](https://github.com/datawhalechina/self-llm/blob/84c3486aeee22cd6585c21771924cd538a081295/dataset/huanhuan.json)中的位置分别是 0 和 1，在本次固定 JSON 中是 1234 和 2426。DeepSeek 两段解码与保存文字完全一致。ERNIE 快速版的完整输入少两个空格，标签少一个空格，去除普通空格后才吻合。没有把这个比较当成历史编号逐项相同。

## 曲线能认出哪份保存表

图 278 对应 ERNIE 的课文，笔记单元 22 则包含两张不同的表和两次汇总。以原图左上角为原点，横向第 0 步约在 x=109，第 700 步约在 x=1379。纵向损失 3.0 在 y=521 附近，向上约 152.5 像素增加 0.75。按相同刻度读取每十步绿色线条的纵坐标中位数，比较两张表共同的前 69 个点。

| 保存表 | 首条损失 | 末条损失 | 共同点上的平均绝对误差 | 同组汇总步数 |
| --- | ---: | ---: | ---: | ---: |
| 第一张，70 行 | 4.3324 | 2.9267 | 约 0.0052 | 702 |
| 第二张，69 行 | 4.2872 | 2.1721 | 约 0.5990 | 699 |

第一张表全部 70 点的最大绝对误差约 0.0292。横轴只标了部分步数，这里还用了末点位置作近似校准。误差是像素读图与保存数值之间的偏差。曲线与第一张表相容，截图本身不能证明实验身份。末条损失也有别于 TrainOutput 汇总的 3.241 和 2.643 左右。

## 图文之间还要追问什么

图 273 的对话里，助手声称看不到历史。网页代码却把会话列表交给了模板，要定位问题还得查实际编码和截断。图 276、277 对应的 MoE FastAPI 课第 79 行切的是批次轴。假设输出为一行五列、输入占三列，直接从第 3 行开始取会得到空批次。隔壁 Transformers 课第 74 行先取第 0 行再去前三列，此时能拿到后两列。用列表复核了这两个操作。无法用截图证明展示的客户端文字来自前一份代码。

## 复查入口

- [15 个路径的记录](self-deepseek-ernie-20261214.jsonl)中有 10 个独立对象，另有 5 个同图路径。核 24 处引用，连同目录正文和数据身份共绑定 26 份文件。十份补表累计 361 个路径，原 2,106 个未登记路径还剩 1,745 个在补表之外，其中 self-llm 为 614 个。没有改写原始台账。
- [离线分词检查](self-deepseek-ernie-20261214-tokens.py)在项目根分别加参数 `deepseek` 和 `ernie`。均用 Python 3.12.10、SentencePiece 0.2.1 和 protobuf 5.29.5，前者 Transformers 4.35.2 与 tokenizers 0.15.2，后者 4.53.0 与 0.21.2。最初用其他环境试载 ERNIE 缺 protobuf，改在独立目录补齐后复跑。模型配置与分词资料位于 .references/self-chat-pairs-20261214 的 0、1 子目录，固定摘要写入脚本。没有打开远程代码。
- [PaddlePaddle 版本](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-0.3B-PT/tree/3e4238c937f6650f8db135aa01796ac08df69f26)的文件清单与上面百度固定版的 tokenizer.json、tokenizer.model、tokenizer_config.json、chat_template.jinja 摘要逐一相符。[配置](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-0.3B-PT/resolve/84be6251ecd2d3287b982ae9f1accec42408dcd4/config.json)解析为字典后相同。下载列表中各文件修订另存于清单。
- 主环境运行[索引及像素核对](self-deepseek-ernie-20261214.py)重建[结果清单](../manifests/self-deepseek-ernie-20261214.json)。依赖 Pillow、上述本地输入、历史 JSON、当前阅读快照和三份框架代码、bitsandbytes 发布包中对应的 functional.py。两份分词结果复跑后摘要一致。

self-llm 标注 Apache-2.0，外部模型和框架另循各来源。框架只核指定配置与源码定位，未运行上游 Notebook、服务、模型训练或推理。没有把快照、原数据或截图随教材分发。
