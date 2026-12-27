---
{
  "id": "model-minimax-h3",
  "title": "MiniMax H3：画面和声音怎样共用一条生成序列",
  "description": "分开参考角色、潜在几何与双模态时钟，用固定源码和原创实验核对每一条路径。",
  "kind": "model",
  "part": "多模态生成模型",
  "order": 133,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "course-video-generation",
      "title": "怎样让生成的画面连续发生",
      "link": "/zh-cn/course/16-multimodal/video-generation"
    },
    {
      "id": "course-audio-inputs",
      "title": "声音怎样变成模型输入",
      "link": "/zh-cn/course/16-multimodal/audio-inputs"
    },
    {
      "id": "course-flow-matching",
      "title": "从噪声走向数据，速度该怎样学习",
      "link": "/zh-cn/course/16-multimodal/flow-matching"
    }
  ],
  "related": [
    "lab-av-layout",
    "paper-minimax-h3"
  ],
  "sources": [
    {
      "title": "Hailuo02原文",
      "url": "https://www.minimax.io/news/minimax-hailuo-02",
      "version": "NCR历史机制；作者效率数字按其比较条件解释"
    },
    {
      "title": "H3发布原文",
      "url": "https://www.minimax.io/blog/minimax-h3",
      "version": "Context-IR、Base与Regenerate-2K分开"
    },
    {
      "title": "H3固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-H3/tree/42ed227ee7df40d41602854ae760620d6eb651fe",
      "version": "FL2VA/Ref2VA与开放Base边界；语义、视频和音频编码配置"
    },
    {
      "title": "Diffusers0.40.0固定实现",
      "url": "https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3",
      "version": "采用几何、预处理、Ref2VA、编码与时间行段；不声称整库通读"
    },
    {
      "title": "固定双模态调度器",
      "url": "https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/schedulers/scheduling_minimax_h3.py",
      "version": "干净端t=1、shift12/3与网格点/主干调用计数"
    }
  ],
  "family": "MiniMax",
  "versions": [
    "Hailuo02",
    "Hailuo2.3",
    "MiniMax-H3"
  ],
  "navTitle": "MiniMax H3音画生成"
}
---

# MiniMax H3：画面和声音怎样共用一条生成序列

## 1. 同一张图，可以有两种完全不同的用法

桌上有一个红色小车。你可以要求“用这张图作为第一帧，让小车向右移动”，也可以要求“沿用小车的外观，换到另一张桌子上”。第一种规定起点，第二种提供参考。把图片交给模型还不够，必须说明图片约束了什么。

现在再加一句：“车经过蓝色标记时，左声道响一下。”生成器需要同时安排外观、运动、事件时间和声音位置。能够看懂图片并用文字回答的模型，与生成这段带声音视频的模型，处理的是不同输出问题。MiniMax的M系列与H系列因此需要分别研究。

H3把任务组织为多模态条件下的音视频生成。本文用红车、蓝标记和短促提示音追踪这条路径；先看输入如何进入系统，再计算序列长度和去噪步骤。先修可回到[视频生成](/zh-cn/course/16-multimodal/video-generation)、[音频表示](/zh-cn/course/16-multimodal/audio-inputs)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

## 2. 从Hailuo 02到H3，节省计算的方法变了

Hailuo 02的发布材料介绍了NCR：在噪声较强的早期阶段先处理较短的视频表示，再上采样、重新加入适量噪声，进入较长表示；两种尺度共享模型。它把一个问题摆在台面上：轮廓尚未确定时，是否需要每一步都处理全部细节？

原图给出的长、短序列分别是`F×H×W`与`f×h×w`。假如空间两个方向各缩小一半，时间不变，序列只剩四分之一。在假设全注意力占主导的算术模型里，对应的两两比较数变成十六分之一；这不意味着端到端运行就快十六倍，投影、前馈、编解码、尺度转换和各阶段步数仍有成本。发布稿中的效率数字属于作者的特定比较，不能直接填入自己的性能表。

Hailuo 2.3沿着动作、风格和表现力继续改进。H3的发布稿则明确说明没有沿用Hailuo 02的架构，而是把任务通用性放到更核心的位置。不能看见“NCR”和“2K”两个词，就把H3的2K再生成解释为Hailuo 02的同一条内部流程。[Hailuo 02原文](https://www.minimax.io/news/minimax-hailuo-02)、[2.3原文](https://www.minimax.io/news/minimax-hailuo-23)、[H3原文](https://www.minimax.io/blog/minimax-h3)

## 3. 开放的Base处在三段系统的中间

先把复杂指令整理成结构化条件，再生成基础音视频，最后可结合原条件做高分辨率再生成。这里有三份不同的产物：整理后的条件、Base输出、2K输出。记录实验时，要保存中间条件，才能判断变化来自指令整理还是生成器。

固定H3模型卡把Context-IR和Regenerate-2K列为托管流程，开放的Base有FL2VA与Ref2VA两类检查点。前者处理文字及首尾帧条件，后者处理多种参考材料。配置字段相同，只说明形状兼容，不证明两个检查点权重相同。根目录的Diffusers入口与`FL2VA/`、`Ref2VA/`旧格式入口也不能随意混搭。[固定模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/README.md)

对红车案例，可以做三个清楚的对照：只给短指令；给人工写定且不改变意图的结构化条件；给同样条件再添加首帧。所有对照都保存原指令和条件文本，不能让某个版本额外得到正确的事件时间，再把效果差异全归给模型。

## 4. 图片有两条编码路径，声音也有左右之分

一条视觉路径帮助理解内容，另一条保留生成所需的视觉潜在表示。固定配置的语义编码器是Qwen3-VL，H3采用`hidden_states[50]`，而不是词表输出或最后一层的任意替代品。所读实现特意拒绝把编码器截成恰好50层，因为那样取出的末层状态经过最终归一化，已不是原来训练时采用的中间状态。

### 只算一个位置的词表分数，为什么还能读整句？ {#logits-and-rows}

把一句话切成 6 个词元。先在草稿纸上画一张 6 行的表，每行有 5,120 个数，记录该位置读完第 50 层的状态。再画第二张表，每行给词表里的每个候选词打一个分。第二张表可以只算末行，第一张表依然有 6 行。

[较早的编码代码](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/encoders.py#L78-L99)直接调用内部模型，必要时手动触发把模块调到运算设备的操作。[后面的版本](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_h3/encoders.py#L79-L90)改从外层入口调用，让挂在入口上的设备调度逻辑正常执行。它设置 `logits_to_keep=1`，限制的是第二张表。H3 拿走的仍是第一张表，6 个位置共 30,720 个数。如果只保留最后 5,120 个数，条件序列就被错误地截短了。

### 画面和声音各要存多少个数

视觉VAE把空间压缩16倍，潜在通道数为24；随后把相邻`2×2`位置拼成一行，因此进入Transformer的空间步长为32像素，每行有`24×4=96`个原始潜在数值。音频VAE每声道把32kHz声音压到40Hz潜在序列，每行32维。左右声道共用编码器参数，随后作为两段序列保存；“共用参数”并不等于把立体声取平均。

语义视觉处理器与生成VAE的归一化也不同。读取某个`image_mean`后，不能把它无条件套到所有图像路径上。输入投影会把这些不同宽度映射到公共隐藏空间，后续共同处理。[编码配置](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/text_encoder/config.json)、[视觉VAE配置](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/vae/config.json)、[音频VAE配置](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/audio_vae/config.json)

## 5. 十秒视频为什么不一定直接对应240帧 {#frame-alignment}

帧率告诉我们如何把帧数换算为时长，但编码器还会限制合法帧数。以下采用固定Diffusers 0.40.0实现，不能直接推广到其他服务接口。它把请求帧数向上对齐到`17n+5`，得到`5n+2`个视频潜在帧。请求240帧时，对齐为243帧，播放时长为`243/24=10.125`秒，视频潜在帧为72。

模型卡的通用规格写4–15秒，而这个实现按**对齐后的时长**检查5–15秒。96帧对齐为107帧，仍不足5秒，因此拒绝；346帧会变成362帧，超过15秒，也被拒绝。教程应同时保存请求值和实际值。不能用“时间压缩4倍”这一概述代替分块边界的具体代码。[固定几何实现](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py)

想查 72 个位置是怎样得到的，去[H3 带读的帧数尺](../papers/minimax-h3#frame-rule)把 243 改成 244，再切到“切块与还原”，观察哪一步突然多出一整块。

采用768×1344画布、上述243帧，再假设文字条件占100行，没有参考图像：

$$
N_v=72\times(768/32)\times(1344/32)=72576,
\qquad N_a=2\times\operatorname{round}(243\times40/24)=810.
$$

总行数是73486。一份BF16、隐藏宽5376的状态张量需要790121472字节。若显式存单个注意力头的完整BF16分数表，则约需108亿字节；这个数字只是矩阵大小，不能当作实际峰值显存。FlashAttention等实现可以避免保存完整分数矩阵，模型权重、其他中间张量和编解码又会增加别的占用。

首尾帧还会增加条件行。参考图片的语义表示也可能改变“文字条件”这一段的长度。因此上述100行是假设值，不能给所有提示词套同一个显存数字。

<AvClockLab />

## 6. 排在一条序列里，不表示按一个时钟变化 {#reference-order}

在所读T2VA/FL2VA路径中，行顺序是条件编码、关键帧潜在行、目标音频、目标视频。每行有模态标签和三维位置。音频按左声道整段、右声道整段排列，两个声道共享时间坐标；视频时间坐标则跟随分块跨度，不是简单给每个潜在帧加1。

Ref2VA还要保持素材的原有顺序。视频自带音轨会先占一个`Audio`编号，再占一个`Video`编号；后面的独立音频随之顺延。图片参考采用自己的分辨率，不会把目标画布强行改成同尺寸。对同一批素材排序，会同时改编号与位置时钟，因此不是无害的列表整理。配套[Lab141](/zh-cn/labs/av-layout)用可核对的坐标和原创材料检查这些变化。

<AvReferenceLab />

还要分清**视频中的时间**和**去噪进度**。前者决定红车何时经过标记，后者决定当前潜在表示还含多少噪声。视频与音频可以在同一次Transformer调用中使用不同去噪进度。固定实现的全注意力是非因果的；视觉编码器的时间因果性，不会自动把整个音视频生成器变成只能看过去的实时流式模型。[序列与位置实现](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/before_denoise.py)

调制分支根据模态和去噪时刻选择缩放、偏移与门控。核心注意力和前馈层共享，并不需要每种模态另建一套主干。配置中隐藏宽度5376也不等于`56×128=7168`：Q、K、V投影可以改变宽度，输出投影再变回残差宽度。[注意力与调制实现](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/transformers/transformer_minimax_h3.py)

## 7. 采样步数和更新方向要按实现解释

固定调度器把`t=1`定义为干净端，令噪声比例为`σ=1−t`。模型预测朝向数据的速度`v`，所以干净端估计为`x_clean=x+σv`。这与一些框架使用的速度符号相反；直接换一个名字相似的调度器，可能沿错误方向移动。

设下一步噪声为`σ_next`，则：

$$
r=\frac{\sigma_{next}}{\sigma},\qquad
x_{next}=r x+(1-r)(x+\sigma v).
$$

视频和音频分别对基础噪声网格施加`φ_s(u)=su/[1+(s−1)u]`，固定参数为12和3。输入20表示20个包含终点0的网格点，通常只需19次模型调用；两个调度器分别更新两种模态，并不自动变成38次调用。浮点重复点被合并时，还应查看实际网格长度。

### 一次调用，分两路更新 {#joint-step-counts}

可以在[去噪循环](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_h3/denoise.py#L123-L134)旁画三列，分别记主干调用、视频更新、音频更新。一次调用返回两份预测，随后[各更新一次](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_h3/denoise.py#L228-L242)。跑完三轮，三列分别是 3、3、3。代码把预测放进了 `cache_context`。这行能告诉你去哪里查缓存，还不足以得出哪一层跳过计算或节省了多少时间。

首尾帧等条件行不随目标行一起更新。验证“条件没有改变”与验证“生成内容符合条件”是两件事：前者可以逐数核对，后者还需要观看、听辨和任务评价。[固定调度器](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/schedulers/scheduling_minimax_h3.py)

[独立算术参考](/labs/141-av-layout/interactive-arithmetic-reference-v1.json)和[交互计算源码](/labs/141-av-layout/interactive-arithmetic.mjs.txt)可核对；接着做[Lab141](/zh-cn/labs/av-layout)，从原创小车条件检查数据、梯度与恢复。

继续看[Music3](/zh-cn/models/minimax-music3)：联合音画与层次音乐生成采用不同序列组织，去噪步数和调用次数也要分别核对。

## 8. 用六个问题检查自己是否区分了这些层次

<details><summary>开放Base是否意味着能在本地完整复现官方2K系统？</summary>

不能据此推断。固定发布物将Context-IR与Regenerate-2K列为托管模块。应分别报告条件处理、Base生成、再生成及各自版本，不能把只运行Base写成完整系统复现。
</details>

<details><summary>请求240帧，按时间压缩4倍写60个潜在帧，错在哪里？</summary>

忽略了所选实现的分块边界。240先对齐243，243=17×14+5，潜在帧为5×14+2=72；实际时长10.125秒。其他实现应按自己的代码核对。
</details>

<details><summary>两个声道使用相同VAE参数，会不会只剩单声道？</summary>

参数共享不合并输入。左右分别编码，保留各自潜在行，再分别解码；若在输入时取平均才会丢失声道差异。
</details>

<details><summary>为什么5376维隐藏状态可以使用56个128维注意力头？</summary>

线性投影可以把5376维映射为7168维，再拆56头；输出投影把拼接结果送回5376维。不能把常见的“隐藏宽=头数×头维”当作所有实现的强制条件。
</details>

<details><summary>20个网格点、两个模态调度器，等于40次主干调用吗？</summary>

不是。终点不调用模型，通常19次；一次主干同时预测两种模态。真正调用数要从循环和去重后的网格读出，不能只乘参数名。
</details>

<details><summary>怎样证明修改提示词提高了生成质量？</summary>

固定任务、输入材料、候选预算与版本，预先规定空间、事件、声音同步和参考一致性指标，再对全部样本和失败报告配对结果。精选短片、张量形状或单独的编码重建都不足以证明生成质量提高。
</details>
