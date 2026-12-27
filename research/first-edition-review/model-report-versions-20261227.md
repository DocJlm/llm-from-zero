# 同一论文的两个版本，哪些数字需要重算

2026-12-27。底稿 `0c3f713b8`，对应更新之前的目录。按模型专题的来源栏逐项取链接，103 篇专题共 455 处，按完整 URL 去重为 440 条。其中 arXiv 的 126 个位置带有版本号，涉及 116 个编号。我逐个查了不带版本号的摘要页提交栏。存档的 [116 条版本日期和引用分组](model-report-versions-20261227.json)只记录查询时看到的结果。它们不能证明此后没有新版本，也不代表已经读完 116 篇论文。

同一个编号只出现一版且与本次入口相同的、已经并列新旧稿的、只标早期稿的，分别有 105、4 和 7 个。四个并列项是 Hunyuan World 的两份材料和 Seed 的空间与连续表示两条线。对剩余七个编号另取 14 份对应 PDF，核对教材具体引用的位置。以下页码均从 PDF 文件第一页数起。

| 资料 | 对照的版本和范围 | 对这本书的影响 |
| --- | --- | --- |
| Voxtral Realtime | [v1](https://arxiv.org/pdf/2602.11298v1#page=3) 与 [v3](https://arxiv.org/pdf/2602.11298v3#page=3)，第 3–4 页 | 第 3 页的规范化文字一致，第 4 页有一个拼写修正。仍为每秒 50 个编码位置、12.5 个语言位置。750 除以 50 得 15，8192 除以 12.5 得 655.36。两者都是窗口位置换算。 |
| Voxtral TTS | [v1](https://arxiv.org/pdf/2603.25551v1#page=6) 与 [v2](https://arxiv.org/pdf/2603.25551v2#page=6)，第 6 页 | 式（5）的时间下标和坐标更新都改变了符号。结合本页给出的噪声端与数据端，例题采用修订稿向前的写法。式（4）、八步和 1.2 仍在原处。 |
| Shieldstral | [v2](https://arxiv.org/pdf/2607.25857v2#page=9) 与 [v3](https://arxiv.org/pdf/2607.25857v3#page=9)，第 9–10 页 | 这两页规范化文字相同。看第 9 页第 6.2 节，P、PG 和 Instruct 是参与球面插值的三份检查点。把权重看成预测概率或样本分配比例会误读。 |
| GPT-4 | [v1](https://arxiv.org/pdf/2303.08774v1#page=2) 与 [v6](https://arxiv.org/pdf/2303.08774v6#page=2)，第 1–3 页 | 对回摘要里的图文输入、第 2 页的预训练与人类反馈训练和列明的未披露项。人类反馈训练句末的文献编号由 34 改为 40。第 3 页规范化文字相同。 |
| GPT-5 系统卡 | [v1](https://arxiv.org/pdf/2601.03267v1#page=5) 与 [v2](https://arxiv.org/pdf/2601.03267v2#page=5)，第 5 页 | 文件由 61 页变成 63 页。两版表 1 的六组名称逐行相同，所在页规范化文字相同。表前关于并行计算的说明没有列出每题并行份数。 |
| 初代 Tülu | [v1](https://arxiv.org/pdf/2306.04751v1#page=4) 与 [v2](https://arxiv.org/pdf/2306.04751v2#page=4)，第 4 页第 3.3 节 | 两组示范的构成相符，修订版多写明以 Llama 2 作底座时的 Tülu 1.1 名称。仅凭底座版本不能辨认后训练配方。 |
| Tülu 2 | [v1](https://arxiv.org/pdf/2311.10702v1#page=1) 与 [v2](https://arxiv.org/pdf/2311.10702v2#page=1)，第 1 页 | 扣除版本与提交日期后首页规范化文字相同。分别定位混合示范、微调后的模型和在此基础上继续偏好优化的分支。 |

用 Poppler 读取文本并渲染局部页面。重点目视比对两版 TTS 第 6 页的公式、初代 Tülu 两版第 4 页的混合数据段，另看 Realtime 修订版的时序图和 GPT-5 修订版表 1。初代 Tülu 两版第 4 页各有 378 个解码替换字符，故以渲染的第 3.3 节复核数据名称和新增句，未按提取文字判断整页一致。提取过程中收到字体类型警告。规范化比较只做 Unicode NFKC 与空白归并，不代表图像、布局、全文或版本字节相同。

[复查程序](model-report-versions-20261227.py)不带参数时从固定作者提交读取目录并复算例题。提供存有 14 份原件的目录时，文件按编号加版本号命名，例如 `2603.25551v2.pdf`，另核原始摘要、总页数、选页文字及各项断言。完整复现需使用回执记录的文本提取工具版本。原件与渲染截图只使用临时目录。未执行模型，也未合成声音。

## 两个提交不同，配置一定不同吗

另外对照了六篇 9 月 19 日标记的旧专题。以下只核验所述文件和当前入口，保留早期教学所选版本。回执里 `github` 使用文件的 Git 对象号，`hub` 则按下载字节数和 SHA-256 记录，不能横跨两栏直接比摘要。

- [DeepSeek-V3 的推理目录](https://github.com/deepseek-ai/DeepSeek-V3/tree/9b4e9788e4a3a731f7567338ed15d3ec549ce03b/inference)的固定提交与本次默认提交相同。查了生成程序、模型程序和 671B 配置。gpt-oss 的仓库从[固定提交](https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/torch/model.py)推进到[本次入口](https://github.com/openai/gpt-oss/blob/277020131d524f06bed5f66b694a92ed7f6e5224/gpt_oss/torch/model.py)，所用的 Torch 模型文件仍是同一 Git 对象。
- [MiMo 仓库说明](https://github.com/XiaomiMiMo/MiMo/blob/9b04d355b39567c9e2db42ec8b6e3a74c853cc8d/README.md)和两份模型卡均需另查。[MiMo-7B-Base](https://huggingface.co/XiaomiMiMo/MiMo-7B-Base/blob/c47ff18753ada0c9e0c8c0dfe73233d75c4f77aa/README.md)与 [MiMo-V2-Flash](https://huggingface.co/XiaomiMiMo/MiMo-V2-Flash/blob/7bcd25152243a37043045e8196144c8b65e11494/README.md)均有新提交，所查配置仍与各自固定版本逐字节相同。7B 的模型封装文件也相同。两份模型卡按行对比，均在末尾增加使用提醒和联系信息，提示本身说明不修改适用的模型许可。7B 仓库根路径的独立 LICENSE 请求在两个指定版本都返回 404。没有据此推断许可缺失或扩张权利。
- [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)、[Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B/blob/ad44e777bcd18fa416d9da3bd8f70d33ebb85d39/config.json)和 [gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b/blob/6cee5e81ee83917806bbde320786a8fb61efebee/original/config.json)本次查询的模型仓库版本与既定版本相符。没有下载权重。
- [Constitutional AI 论文](https://arxiv.org/abs/2212.08073)仍为 v1。[2023 年说明](https://www.anthropic.com/news/claudes-constitution)保留指向 2026 年 1 月修订的提示。[系统卡列表](https://www.anthropic.com/system-cards)中的产品分组另行更新。这里只查到入口，没有由此推断新产品复用了论文中全部训练细节。
