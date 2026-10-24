---
{
  "id": "model-hunyuan-ocr",
  "title": "混元文字视觉：看见一个字，还是猜出一个词",
  "description": "把通用视觉理解与OCR两版分开，沿像素、位置、结构和忠实转写理解混元文字视觉。",
  "kind": "model",
  "part": "多模态与推理模型",
  "order": 147,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-loss-input-contracts",
      "title": "损失函数：分数、标签与平均分母",
      "link": "/zh-cn/course/04-neural-networks/loss-input-contracts"
    },
    {
      "id": "course-image-inputs",
      "title": "一张图片进来，程序实际读到了什么",
      "link": "/zh-cn/course/16-multimodal/image-inputs"
    }
  ],
  "related": [
    "paper-hunyuan-ocr10",
    "paper-hunyuan-ocr15",
    "lab-faithful-cells",
    "model-hunyuan-hy4",
    "lab-rule-drafts"
  ],
  "sources": [
    {
      "title": "HunyuanVision固定发布说明",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanVision/tree/61895cecc18a2ede2c8f8c921b9bec26130625f8",
      "version": "README与作者图像示例；此快照未开放完整报告/权重"
    },
    {
      "title": "HunyuanOCR1.0 Technical Report v2",
      "url": "https://arxiv.org/abs/2511.19575v2",
      "version": "36物理页报告；作者训练与评测结果"
    },
    {
      "title": "HunyuanOCR1.5 Technical Report v3",
      "url": "https://arxiv.org/abs/2607.04884v3",
      "version": "41物理页报告；数据、忠实转写、奖励与DFlash"
    },
    {
      "title": "HunyuanOCR固定训练与推理源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanOCR/tree/1ef4179e53cf860f7e6fd8276a292e5d05b3e927",
      "version": "按采用范围核图像、位置、草稿、评分与后处理；未认证完整原生框架"
    },
    {
      "title": "HunyuanOCR固定模型配置",
      "url": "https://huggingface.co/tencent/HunyuanOCR/tree/47644ecc4fc854efa4f505155158831f36773ee4",
      "version": "根目录1.5、v1.0归档与DFlash配置分开；无权重下载"
    },
    {
      "title": "verl-HYOCR固定损失实现",
      "url": "https://github.com/pspdada/verl-HYOCR/tree/24a15dab4813ce4962b43144b20da2a0a54254f5",
      "version": "只核采用的IS权重、默认聚合与配置；CPU代数不是完整RL复现"
    }
  ],
  "family": "Hunyuan",
  "versions": [
    "Vision固定发布说明",
    "OCR1.0",
    "OCR1.5"
  ],
  "navTitle": "混元视觉与OCR"
}
---

# 混元文字视觉：看见一个字，还是猜出一个词

先从[图片输入](/zh-cn/course/16-multimodal/image-inputs)与[损失分母](/zh-cn/course/04-neural-networks/loss-input-contracts)进入本组：[混元文字视觉](/zh-cn/models/hunyuan-ocr)、[OCR1.0带读](/zh-cn/papers/hunyuan-ocr10)、[OCR1.5带读](/zh-cn/papers/hunyuan-ocr15)和[Lab150](/zh-cn/labs/faithful-cells)。



## 1. 一张卡片，三种正确答案

仓库卡片左上角写着`BETA 27`。如果任务是提字，答案应保留这七个字符；如果任务是恢复表格，还必须知道它属于第几行、第几列；如果问“数量是否超过20”，答案可以只写“是”。这三种输出都可能合理，但它们不能用同一种评分判断。

现在把图上的E改成X，变成`BXTA 27`。我们想转写图片，就应该照着写BXTA。把它“纠正”为更熟悉的BETA，句子可能更顺，证据却错了。文字视觉模型要在字形、位置和语言规律之间建立联系，也必须知道任务什么时候要求忠实抄写。

混元的通用视觉理解与OCR专用模型覆盖不同问题。先把它们的身份分清，再看同一套视觉与语言组件怎样完成多个文字任务。基础图像输入可以先读[图片为什么要变成一串表示](/zh-cn/course/16-multimodal/image-inputs)。

下面的小卡片把数量写成07，同时展示前导0和位置；它的回答来自手写规则，便于逐项检查。

<OcrFaithfulCellsLab />

## 2. Vision、OCR1.0与OCR1.5分别公开了什么

[HunyuanVision固定仓库](https://github.com/Tencent-Hunyuan/HunyuanVision/tree/61895cecc18a2ede2c8f8c921b9bec26130625f8)介绍通用看图问答、图像辅助推理与工具使用，披露混合架构路线，但这个版本的文件树只有README和图像资产，技术报告、检查点等开放计划尚未勾选。不能把其他混元模型的层数、专家数或参数量填进它的空白。

[HunyuanOCR](https://github.com/Tencent-Hunyuan/HunyuanOCR/tree/1ef4179e53cf860f7e6fd8276a292e5d05b3e927)有不同证据：1.0、1.5报告，模型配置和训练/推理代码。该固定HF快照根目录是1.5，1.0在v1.0子目录。讨论某个数字时，应同时带上版本和任务条件。

| 分支 | 主要教学问题 | 本节可依据的材料 |
|---|---|---|
| HunyuanVision | 一般图像问答、裁剪与工具辅助观察 | 固定README、作者演示与历史榜单图 |
| OCR1.0 | 如何把文字定位、识别、结构化解析交给一个模型 | 报告v2、归档配置、任务提示 |
| OCR1.5 | 怎样补长尾数据、减少改写可见文字、加速长输出 | 报告v3、当前配置和限定采用源码 |

这些材料的代码、模型与文档许可需要按实际文件保留，OCR采用Tencent Hunyuan Community许可身份；“能下载”并不自动等于与任意宽松代码许可相同。本书的卡片、程序字形和小模型由本书独立设计。

## 3. 像素怎样进入语言模型

OCR1.0报告由原生分辨率视觉编码器、压缩连接器和约0.5B语言解码器组成，视觉分支以SigLIP2-400M初始化，整体称约1B。这个量级不是精确参数清点。1.5保留基本骨干，重点扩展输入与训练配方；不能把“骨干不变”理解成所有配置、数据和服务路径都没有变化。

把页面切成16×16小块，每块先映射成一个向量。视觉Transformer可以让不同块交换信息：某条短横究竟是数字的一部分，还是表格边框，需要结合附近像素判断。它先在图像内部处理空间关系，再把结果交给语言解码器。

连接器要减少位置数。固定采用源码中的操作是局部2×2步长卷积、非线性变换、1×1卷积与线性投影，前后配归一化；它不是把整页简单取一个平均。细小字符若在压缩前已经看不清，语言解码器再强也无法凭空恢复证据。

每合并行末还有一个分隔向量，整图首尾也有向量。若合并网格是h行w列，实际视觉占位是：

$$
N_{\mathrm{image}}=h(w+1)+2.
$$

2048×2048图像先有128×128个小块，合并后64×64，得到4,162个占位；4096×4096对应16,514。它们还不是完整对话长度，文字指令和外层标记另计。更多像素、更多视觉块、更多语言位置是相关但不同的预算，详[分辨率与文档](/zh-cn/course/16-multimodal/image-resolution-and-documents)。

## 4. 同一行和同一列，怎样区分位置

同一行的字与同一列的字有不同关系。卡片中标签在左、数量在右；把第二行第一个数量误接到第一行标签上，每个数字可能都抄对，整张表却错了。

XD-RoPE把一个注意力头的旋转维度分给多种坐标。四轴可以记录序列、宽、高和图序号；同一图像中的位置有共同图序号，行末分隔也占一个宽坐标。普通文本位置则让这些轴跟随同一条文字序列。

这仍然需要精确的实现约定：一对旋转坐标必须按约定取角度，图序号从哪个请求开始、padding如何跳过，都影响数值。我们核对的两份固定代码在空间轴的拼接上存在差异，所以本书实验明确给出自己采用的成对旋转式与测试，不把同名方法自动当逐位等价。

位置信息也不是OCR的答案文件。它告诉模型“这个向量在图中的哪里”，不会告诉它那里写的是B还是X。语言分支必须通过图像表示获得字符证据，不能把生成器的标准文字当作额外输入。

## 5. 一个骨干怎样回答不同任务

给同一张图加不同提示，就能要求输出不同结构：提字写普通文本，表格写HTML，公式写LaTeX，文字检测同时给坐标，字段抽取返回指定键值。训练时，图像和指令提供条件，只有目标回答进入监督。

固定文档解析提示要求忽略页眉页脚；“提取所有文字”则没有这个省略约定。若拿前者的输出去评价后者，页眉被省略可能来自任务定义，而非模型漏看。坐标任务也有自己的协议：两角点框不是四个顶点，多出来的合法JSON包装也不能代替内容正确。

OCR1.0使用分阶段预训练和任务相关的强化学习。1.5补充低资源语言、古字、多页问答与难例；数据生产流程包含工具检查和工程师反馈。字体能否显示目标字符、问题是否真的需要多页、答案是否有文本依据，都属于数据质量，而不是仅靠多生成一些样本解决。

训练奖励是推动模型更新的信号，最终评价是检验任务是否完成的规则。奖励可能容忍空格或格式变化，严格转写却可能必须保留小数点、前导0与单位。阅读训练代码时，要沿着归一化、匹配、分数映射和外层适配器看完整路径；两篇带读会用小例子展开。

## 6. 为什么OCR适合研究并行草稿

一张表输出HTML时，会反复出现相似的标签和行结构。逐词元等待目标模型处理，可能花很多时间在可预测的局部片段上。OCR1.5引入DFlash：较小草稿模型并行提出一块候选，目标模型一次检查，确认的连续前缀才进入输出。

block16不表示每次一定前进16个候选：其中有已知锚点，通常是15个候选；接受长度是否含目标额外词元，还要看统计定义。猜得多、接受得多、运行得快也不是同一件事。草稿自己的计算、预填充和请求并发都可能改变最终收益。

报告给出的Transformers与vLLM加速倍数来自不同基线，不能直接移到任意设备。微调草稿使用较少领域数据，仍继承先前大数据训练；这不能被改写为“只用小数据从头训练就更好”。普通AR与草稿的质量比较还应使用相同后处理，保存原始输出，避免清理规则掩盖差异。

## 7. 从一张图开始检查证据

作者演示可以说明功能，但不等于正确性证明。Vision的一个柱状图示例把女性最低13%误读成10%，随后得到17个百分点；按图上的男性最高27%计算，应为14个百分点。这提醒我们把读数与算术分开：后一步计算完全正确，也可能建立在错误读数上。

OCR1.5的CHAOS评测则故意改图中单词的一部分，观察模型是否保留异常拼写。它对“是否照着看见的内容写”很有针对性，但整词出现仍不保证位置、顺序和其他内容完整。最高分也不能代表所有幻觉已经消失。

[Lab150](/zh-cn/labs/faithful-cells#full-design)把这些问题缩到可核的原创卡片：同一世界成对改字、改数量、复制格、擦空和遮挡，模型只看像素。逐字、单元格、结构、无字与遮挡分别计分，再在目标冻结后研究并行草稿。继续阅读[OCR1.0原文](/zh-cn/papers/hunyuan-ocr10)、[OCR1.5原文](/zh-cn/papers/hunyuan-ocr15)和主线[视觉证据评价](/zh-cn/course/16-multimodal/visual-evidence-evaluation)。


继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

## 8. 用问题检查理解

<details><summary>1. 图片上写BXTA，输出更熟悉的BETA，算识别正确吗？</summary>

若任务要求逐字转写，就是错误。语言上的合理性不能替代图像证据；翻译或语义问答需要另定标准。
</details>

<details><summary>2. 一个64×64合并网格为什么需要4,162个占位？</summary>

每行多一个分隔，共64×65，再加整图首尾两个，合计4,162。外层文字与标记仍另计。
</details>

<details><summary>3. 把二维坐标给模型，是否等于把标准答案给了它？</summary>

不是。坐标只说明表示的位置；字符必须从像素得到。若直接输入生成器的标准文字，才绕过了需要检验的视觉读取。
</details>

<details><summary>4. 六格文字都出现了，为什么表格仍可能错误？</summary>

文字可能放错行列，重复一个格而遗漏另一个格，或者数量与标签错配。需检查位置绑定和完整结构。
</details>

<details><summary>5. block16、接受8个词元和加速2倍之间是什么关系？</summary>

前者是候选块设置，第二项依赖是否含锚点/额外词元的统计口径，第三项是实际时间比。还需计算草稿、目标验证、预填充和并发开销，不能互相代替。
</details>

<details><summary>6. 固定仓库没有报告，能否用同家族另一模型的参数补齐？</summary>

不能。只陈述该版本已公开的机制与演示，保留未知；OCR、Vision和其他混元分支的结构不能仅凭名称互换。
</details>
