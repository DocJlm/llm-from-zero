---
{
  "id": "model-minimax-music3",
  "title": "MiniMax Music3：先决定下一帧，再补齐这一帧",
  "description": "把时间帧、码本深度、连续隐藏态与分窗拼接分别算清，再用原创材料检查。",
  "kind": "model",
  "part": "多模态生成模型",
  "order": 134,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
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
    "lab-music-hierarchy",
    "paper-minimax-music3"
  ],
  "sources": [
    {
      "title": "Music3固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-Music3/tree/fbdf52fbaaca799592917417eb05f1899f1255ec",
      "version": "HF卡235行、配置与许可已读；能力说明/程序预算/输出格式分开"
    },
    {
      "title": "Music3发布稿",
      "url": "https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model",
      "version": "技术段落与所列案例行段选读；Qwen3.5与模型卡Qwen3差异保留；音频未作听评"
    },
    {
      "title": "固定Diffusers实现",
      "url": "https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3",
      "version": "七个Music3模块全读；574隔离检查明确替身，不称完整模型运行"
    },
    {
      "title": "固定端口文档",
      "url": "https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/docs/source/en/api/pipelines/minimax_music3.md",
      "version": "原生44.1kHz与服务32kHz重采样、实际部署方式和步数合同"
    },
    {
      "title": "Music3代码仓库固定说明",
      "url": "https://github.com/MiniMax-AI/MiniMax-Music3/tree/945655064d59b98004dd70002e7eb5c8c6e11373",
      "version": "GitREADME与HF逐段映射去重及差异阅读；两卡参考拓扑不等同所有后端"
    }
  ],
  "family": "MiniMax",
  "versions": [
    "MiniMax-Music3"
  ],
  "navTitle": "MiniMax Music3音乐生成"
}
---

# MiniMax Music3：先决定下一帧，再补齐这一帧

先读[音频输入](/zh-cn/course/16-multimodal/audio-inputs)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)，再沿下面的完整生成路径核对。

## 1. 写出歌词，还没有写出演奏方法

假设你写了两句原创歌词：“一盏灯在窗前亮起，脚步绕过安静街口。”你希望主歌只有钢琴，副歌加入轻鼓，最后收回钢琴。歌词回答唱什么，另一份描述回答怎样唱、怎样安排乐器；把两者混成一段，系统就很难分清哪些字需要发声。

Music3的输入因此分为lyrics和音乐描述。后者可以进一步写明全局风格与节奏、人声特点、分段配器。例如“每分钟96拍、主歌克制、副歌加入轻鼓”是条件，不是模型必须逐条执行的符号程序。歌曲是否遵守条件，还要实际听辨和测量，不能只检查请求中的字段存在。

在本节采用的固定实现中，结构标签应独占一行：

```text
[Verse]
一盏灯在窗前亮起
[Chorus]
脚步绕过安静街口
```

如果写成`[Verse] 一盏灯在窗前亮起`，预处理只保留开头标签，后面的歌词会被丢弃。这个问题发生在送入模型之前，换随机种子不会把丢失的句子找回来。先保存标准化后的实际输入，再讨论生成效果。[固定输入实现](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3/encoders.py)

## 2. 先把版本和输出路径对齐

本节固定模型仓库`fbdf52f`与Diffusers 0.40.0的`d035dcd7`。同一个公开仓库里既有旧格式组件，也有ModularPipeline目录，不能把两种目录中的配置随意拼接。[固定模型文件](https://huggingface.co/MiniMaxAI/MiniMax-Music3/tree/fbdf52fbaaca799592917417eb05f1899f1255ec)

| 看见的说明 | 应当怎样理解 |
|---|---|
| 发布稿写Qwen3.5-8B，模型卡和许可写Qwen3-8B | 公开描述存在差异；所选端口实际使用Qwen3ForCausalLM，不能据此补写未公开的训练迁移过程。 |
| 发布物介绍完整歌曲最长五分钟；代码最多9000帧 | 25帧/秒下9000对应六分钟的程序上限。能力描述、运行上限与提前停止是三个问题。 |
| 模型卡介绍32kHz、16位立体声 | 固定Diffusers返回44.1kHz原生数组，参考服务另外重采样到32kHz；数组本身也不等于已经写成16位PCM文件。 |
| 仓库说明两卡，其他示例介绍单卡/offload | 它们描述不同的运行安排。后端、驻留组件、CPU搬运和实际内存记录必须一起报告。 |

上述基座名称的差异可直接对照[发布原文](https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model)与固定模型卡。两份公开材料没有提供足够信息来还原差异产生的过程。

Diffusers文档明确说明了最后的采样率转换。声音数组以44.1kHz产生，却直接把文件头写成32kHz，并不是重采样：播放会变慢，音高也会改变。应该真正转换采样点，再写入相应采样率。[固定端口文档](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/docs/source/en/api/pipelines/minimax_music3.md)

模型卡仍保留“等待PR合并”的安装描述，而该PR已合并。复现实验应锁实际采用的提交，不照旧文字临时安装浮动分支。模型权重使用Music3社区许可；来源代码和其他组件各有自己的许可，不能统一称为MIT或Apache授权。

## 3. 时间向前走，码本向深处补 {#time-and-depth}

先把一小段声音表示为八个编号：第一个来自16384项的语义码本，另外七个各来自1024项的残差码本。残差量化的意思是先选择一份粗表示，再对尚未表示好的差值继续编码。第七层的编号不表示第七个时刻；同一时刻可以同时拥有八层编号。

Music3把两个方向分给不同模型。全局语言模型沿时间预测下一帧的第一个编号；局部模型拿到全局隐藏状态和这个编号，再依次补齐本帧另外七个编号。补好的整帧会反馈给全局模型，继续下一时刻。

反馈不是把八个编号直接拼进文字序列。所选实现查出八份4096维嵌入，相加后除以√8；残差码本使用不同偏移访问自己的嵌入区，避免把“第一个码本的编号3”和“第二个码本的编号3”误当成同一个向量。[局部模型](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/transformers/minimax_music3_rvq_depth_decoder.py)

全局阶段还保留两行输入：有条件行和CFG对照行。对照行不是空字符串，而是把已组装提示中除首项和最后两项之外的位置换成专用标记。两行沿相同的已采样声音编号继续前进，再比较它们的预测。全局CFG系数为1.5，不能混用后面Flow阶段的1.7。

计数也要沿循环看。所选实现先做一次不输出音频帧的预备迭代。若最终恰好输出N帧且没有提前结束，全局主干包含预填充在内调用N+1次，局部深度模型调用7(N+1)次。局部每次处理长度2至8的短前缀，不能把一次局部调用当作处理整首歌。停止标记若来得过早，可能连一帧都没有，程序会明确报错。

<MusicHierarchyLab />

## 4. 合成器拿到的并不只是八个整数

可以把编号理解为一次离散选择，把隐藏状态理解为模型做选择时保留的连续表示。Music3的合成路径接收一份全局隐藏状态和七份局部隐藏状态，每份4096维；每帧合计32768个连续数值，而非仅八个整数。

条件编码器学习八个权重，再融合这些状态：

$$
w_j=\frac{e^{a_j}}{\sum_{k=0}^{7}e^{a_k}},\qquad
z_t=s\sum_{j=0}^{7}w_jh_{t,j}.
$$

随后用卷积把4096维投影到2048维，再以最近邻插值对齐Flow-VAE时间轴。这里的权重是模型参数；初始化相等不表示训练后仍简单平均。[条件编码器](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/condition_embedders/condition_embedder_minimax_music3.py)

离散帧率为24000/960=25Hz，潜在帧率为44100/512≈86.133Hz。它们的比值是441/128≈3.4453，并不是整数。因此200个离散帧转成689个潜在位置；不能给每个离散帧机械重复三次就称完成对齐。卷积和插值改变的是表示长度，没有凭空生成一份真实音频质量证明。

最后的声码器把128个潜在通道分成左右各64通道，两路共用解码参数。四级上采样倍率8×8×4×2=512，得到立体声波形。共享参数不会把左右声道平均成单声道。[声码器](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/minimax_music3_vocoder.py)

## 5. 长歌分块以后，交界处不能随手拼接 {#overlap-crops}

若将每段独立生成后直接首尾相连，边界处容易断开。固定端口使用200帧窗口、100帧步长：第一段读0至199，第二段从100开始，相邻段重复读取一部分上下文。300帧需要两个窗口；301帧则需要三个，最后一个窗口较短。[分块入口](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3/before_denoise.py)

### 交接窗口，先看左右端点 {#handoff-interval}

上一窗有 689 个潜在位置，编号从 0 开始。先从末尾跳过 172 个，右端点落在 517。再往前数 172 个，左端点落在 345。传给下一窗的是编号 345 到 516，写成左闭右开的区间 `[345, 517)`。相应的条件特征也要一起交接。

如果把一段很短的数组送到同一段代码里呢？[保存交接片段的函数](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_music3/denoise.py#L260-L267)会把左端点限制在零及其右侧，右端点最远只能退到左端点。用整数就能检查这个边界。

```python
for length in (172, 300, 344, 689):
    left = max(0, length - 344)
    right = max(left, length - 172)
    print(length, left, right, right - left)
```

四行最后一列依次是 0、128、172、172。长度 300 是故意构造的短数组。下一窗可能还装不下这些位置。实际交接量取保存长度和下一窗条件长度的较小者。去噪期间，把这段旧状态按当前时间混入，结束后再精确恢复这段旧潜在值。

波形裁切又使用另一组数字：第一段之外的窗口丢弃开头86个潜在位置对应的采样；最后一段之外的窗口丢弃末尾258个。86+258=344，目的是避免重叠声音被保留两遍。这与传递172个位置不是同一操作。[拼接实现](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3/decoders.py)

窗口内长度取整与固定344重叠会积累小的时长差。按上述代码做几何计算，7500帧分74窗，最终保留25874个潜在位置，即每声道13247488个采样；以44.1kHz解释约300.397秒。这个数是代码长度的算术结果，不是听到一首五分钟生成歌曲的实测。实际运行应保存输出采样数，不能只记请求的300秒。

<MusicWindowLab />

## 6. 三十步，为什么可能需要六十次预测

Flow模型把带噪潜在表示、同形零数组和条件特征沿通道拼起来，另加一个时间token。Transformer只对每头前32维做旋转位置编码，主干注意力没有采用局部解码器的因果限制；这是一段音频的联合去噪，而不是逐采样点实时播出。[Flow主干](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/transformers/transformer_minimax_music3.py)

这里t=0是噪声，t=1是数据。固定调度配置使用`invert_sigmas=true`与`num_train_timesteps=1`，使程序中名为sigmas的数组实际按0、1/30、…、1递增。前30项需要速度预测，最后的1仅作为更新终点。因而`num_inference_steps=30`表示30次更新，不能套用另一模型“20网格点只有19次调用”的解释。

默认Flow CFG每步分别计算有条件速度和零条件速度，再组合：

$$
\widehat v=v_{\varnothing}+1.7(v_c-v_{\varnothing}),\qquad
x_{i+1}=x_i+(t_{i+1}-t_i)\widehat v.
$$

所选guider会分别返回两份输入，因此每窗30步对应60次Flow主干调用；74窗则为4440次。改变CFG设置或实现批处理方式后应重新计数。不要把它与前面全局模型一次调用中处理两行CFG输入混为一谈。[去噪执行路径](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3/denoise.py)

可以把每步看成填两张表，一张保留条件特征，另一张在相同位置填零。[内层循环](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_music3/denoise.py#L210-L240)逐份把表交给主干，合并两份预测后才推进一次调度器。只试三步、一个窗口，就会记下 6 次预测和 3 次更新。对比 [H3 的三列记录](/zh-cn/models/minimax-h3#joint-step-counts)，两份输入分两次调用，和一次调用给出两份输出，会得到不同的计数。

## 7. 小整数很省空间，整条系统未必小

要查磁盘里分别存了多少数，可以在[原文带读的组件选择器](../papers/minimax-music3#component-ledger)里切换全局语言模型和连续表示主干。先看清各自的存储类型，再比较下面这些运行时还要保留的量。

八层码本的索引理论上需要14+7×10=84位/帧，25Hz下为2100位/秒；这只是固定码本索引的信息量，不是实际WAV码率，也未计文件头、码本或模型。若直接把八个编号各存成uint16，则是400字节/秒。

连续条件的量级完全不同：7500帧×8份×4096维×2字节=491520000字节，约0.492GB。这只是BF16隐藏状态，不含模型权重、KV缓存、临时激活或输出波形。两行CFG、36层、8个KV头和128头维下，BF16的KV缓存每增加一个位置约增加294912字节；预填充文字和生成帧都占位置。

这些公式解释为什么“小码率”不能推导出“低内存”。完整实验应把全局自回归、局部深度预测、分窗Flow、波形解码和重采样分别计数。可从[完整实验设计](/zh-cn/labs/music-hierarchy#full-design)的CPU算术与原创短动机起步，再按资源条件运行真实检查点。

配套[Lab142](/zh-cn/labs/music-hierarchy)给出原创码本、层次模型和数值检查。

公开精选歌曲可以展示可能的输出，却不能证明全部请求的成功率。完整评价要保存全部任务、种子、失败和采样预算，分别核歌词、节奏、段落配器与听感；没有实际试听的音频不能写成质量验收通过。

交互的[独立算术参考](/labs/142-music-hierarchy/interactive-arithmetic-reference-v1.json)与[计算源码](/labs/142-music-hierarchy/interactive-arithmetic.mjs.txt)可逐项核对。

继续比较[Speech声音条件](/zh-cn/models/minimax-speech)：参考编码器与配对提示是不同输入路径，后续可逆密度也要与Flow生成分开。

## 8. 六个自查问题

<details><summary>给第一行加上[Verse]，为什么模型少唱了一句？</summary>

先看送入模型的实际字符串。所选预处理会丢弃前导标签同一行后面的歌词；将标签和歌词分行，才能让句子进入输入。不是所有漏唱都来自模型能力。
</details>

<details><summary>八层码本是否表示每秒只有八个时间点？</summary>

不是。码本层数沿同一帧的表示深度展开；时间轴按25帧/秒前进，每帧都有一个语义编号和七个残差编号。
</details>

<details><summary>只保存八个离散编号，是否足够复现本节的波形合成路径？</summary>

不足以据此断言。所选合成器使用全局和局部模型的连续隐藏状态，而不是只把这些编号送进一个离散token解码器。复现须保存对应条件或重新执行产生它们的过程。
</details>

<details><summary>把44100Hz文件头改成32000Hz，算完成重采样吗？</summary>

不算。采样值没有变，只改变播放时间标尺，时长和音高都会变化。真正重采样要根据原时间轴产生新的采样序列，并正确处理滤波和声道。
</details>

<details><summary>跨块应复制最后172个潜在位置吗？</summary>

当上一窗至少有 344 个潜在位置时，保存的是 `[L−344, L−172)`。更短的数组按上面的端点规则截取。后面还要执行 86 和 258 两侧裁切。传递、去噪混合、最终恢复和波形裁切各有用途。
</details>

<details><summary>9000帧上限能够证明模型稳定生成六分钟好歌吗？</summary>

不能。它只给出所选程序的停止预算，模型还可能提前结束；公开能力介绍、代码上限、实际采样数和主观质量需要分别提供证据。
</details>
