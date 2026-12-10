---
{
  "id": "model-minimax-m3",
  "title": "MiniMax M3到M3.1：长任务的成本花在哪里",
  "description": "拆开稀疏注意力、视觉token、混合量化和草稿解码，再核对版本与分数。",
  "kind": "model",
  "part": "开放权重模型的现代演进",
  "order": 132,
  "sourceChecked": "2026-12-11",
  "prerequisites": [
    {
      "id": "model-minimax-m2-followups",
      "title": "M2.1到M2.7：分数提高时，到底改了什么",
      "link": "/zh-cn/models/minimax-m2-followups"
    }
  ],
  "related": [
    "paper-minimax-msa",
    "lab-sparse-blocks"
  ],
  "sources": [
    {
      "title": "MSA原论文v2",
      "url": "https://arxiv.org/abs/2606.13392v2",
      "version": "30页文字与14图6表19式；109B/3T实验、128K质量与1M效率分开"
    },
    {
      "title": "M3固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/f0e1c1e04d40177e4673a22097036854f536e9c0",
      "version": "60层配置与处理器/模板；与发布图分数差异保留"
    },
    {
      "title": "M3.1固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/tree/ce7f4df87d2e05262f5775f373dac4772f134041",
      "version": "2026-12-11 对回混合量化、DSpark、effort 模板和许可；多芯片指南更名，正文相同"
    },
    {
      "title": "MSA固定代码",
      "url": "https://github.com/MiniMax-AI/MSA/tree/80434d7f67877c6570ca19cac444b84bc9855dac",
      "version": "采用README/adapter/index utils与接口范围；实际paged合同与旧README不同"
    },
    {
      "title": "M3发布稿",
      "url": "https://www.minimax.io/blog/minimax-m3",
      "version": "独立正文/评测说明与静态图；OSWorld概览75.2对详细表70.06差异保留"
    },
    {
      "title": "M3.1发布稿",
      "url": "https://www.minimax.io/blog/minimax-m31f",
      "version": "2026-10-19发布文；成本图按日期/每题或整套分母区分"
    }
  ],
  "family": "MiniMax",
  "versions": [
    "MiniMax-M3",
    "MiniMax-M3.1-Flash"
  ],
  "navTitle": "MiniMax M3/M3.1"
}
---

# MiniMax M3到M3.1：长任务的成本花在哪里

## 1. 修改一个按钮，为什么要读这么多东西

你让助手修改一套订单系统：看截图找到按钮，查代码确认事件绑定，修改权限逻辑，再用测试和截图核对结果。一次回答装不下全部工作。助手每走一步，都要参考需求、已有代码、前面的观察和工具返回。

上下文变长有两种成本。模型要把新材料读进去，还要在每次输出时重新访问相关的历史表示。增加窗口只说明能容纳更多材料，不说明读取和生成一定足够便宜。M3把图像、视频输入与稀疏注意力结合；M3.1进一步调整注意力、量化和草稿解码。理解它们，最好把这三笔账分别看。

前一阶段可对照[MiniMax M2后续版本](/zh-cn/models/minimax-m2-followups)。这里的版本比较以固定模型文件与作者原文为依据，不把产品套餐或第三方部署包视为同一个模型。

## 2. 一次激活23B参数，为什么还要存428B

M3与M3.1模型卡都写约428B总参数、每token约23B激活。可以把专家想成不同的工作小组：一次请求只叫其中几组参与，未被叫到的组仍属于整个模型。

固定配置的文本骨干有60层，前三层使用普通稠密前馈网络，其余层有128个路由专家和1个共享专家，每token选4个路由专家。注意力采用64个query头共享4组KV，即每组16个query头。激活参数少，主要减少部分计算，不意味着只需存23B参数。

粗算BF16权重，428B×2字节约856GB，这是十进制数量级估计，尚未计量化元数据、视觉部分归属差异、缓存、临时张量、并行冗余与运行库。实际部署要查看具体文件和框架，不能拿“激活23B”替代内存预算。

## 3. 从全书查找，变成先选几页 {#block-selection}

假设历史被分成每块128个token。MSA索引器先为每个KV组挑16块，主注意力再仔细处理这些块中的可见token。16×128=2048是一个组、一个query的名义上限；当前块还受因果遮罩，序列开头也可能没有16块。

索引器不是固定只看最近2048个token。它可以从远处选块，也会保留当前自块。两个KV组可能选不同的远处段落，同组的16个query头复用一份选择。这样既保留内容相关的访问，又让内存访问以连续块为单位。

这种方式有两项成本：给历史打索引分数，以及对选中块做主注意力。固定主分支预算并不使总计算严格线性；索引仍比较query与历史key。详细推导见[MSA带读](/zh-cn/papers/minimax-msa)。

M3的前三层仍是完整注意力，之后为稀疏注意力；M3.1将前三层也改为稀疏。注意这里说的是注意力子层，前三层前馈网络并未因此变成MoE。

<SparseBlocksLab />

## 4. 一张截图怎样变成token

“原生多模态”不能解释成图片不需要编码。公开配置有视觉编码器、投影和patch合并：先把像素切成小块，得到视觉特征，再转换到语言骨干使用的维度。

以672×672图像为例，patch边长14，因此未合并网格为48×48，共2304个patch。每2×2空间合并后是576个视觉token，再加边界标记。这两个数字回答不同问题：2304是原始patch位置数，576是合并后的文本占位数量。

视频还会沿时间合并。若采样得到5帧、时间patch大小为2，处理器复制最后一帧补到6，得到3个时间组。复制只是为了张量形状对齐，没有获得第6次真实观察。时间戳应来自原始采样帧索引，不能用补齐位置伪造观察时间。

分辨率、采样帧数、合并比例和服务预算共同决定占用。配置中出现“最大帧数”或某个token预算注释，不代表每条调用路径已经自动截断到该值。

## 5. 量化不是把所有数字统一改成8位

M3提供BF16与MXFP8打包版本；M3.1使用量化感知训练，固定配置同时出现MXFP8、路由专家NVFP4、组大小16以及不参与相同量化的层。

可以把量化理解为给不同部件选不同精度的尺子：更短的刻度编码节省存储和带宽，但需要尺度信息，也可能引入误差。QAT让训练时考虑量化影响，不等于任意第三方重新量化都保持同样质量。

打包的4位数可以两个放进一个8位存储单元。因此HF元数据里的U8元素数，不能直接加总后当成逻辑模型参数量。存储类型、实际计算类型、逻辑参数量和激活参数量应分别列出。

## 6. 草稿先写七个，不等于每次省七倍

M3.1模型卡说DSpark取代早期类EAGLE的MTP方案。随模型提供的draft配置有5层、4096滑窗、block_size7，并引用目标模型的若干中间层信息。

草稿可以一次提出多个token，目标模型仍须验证。接受多少取决于草稿质量、采样规则和当前输入；提出7个不保证接受7个，也不保证端到端快7倍。应同时记录草稿耗时、验证耗时、接受长度和最终输出质量，参见[投机解码](/zh-cn/course/13-inference-deployment/speculative-decoding)。

调用格式也变了。M3模板用enabled/disabled/adaptive三种thinking_mode；固定M3.1模板固定adaptive，通过reasoning_effort指定low/medium/high/xhigh/max。旧参数名仍能作为模板输入传入，不代表它会改变输出。可查看[固定模板离线检查](/labs/140-sparse-blocks/primary-contract-checks-v1.json)。接口迁移时应先渲染一个短样例，检查实际序列化结果，再启动昂贵推理。

## 7. 看到分数，先看题目版本与成本单位

M3报告Terminal Bench 2.1，M3.1报告4.0；M3的OSWorld-Verified与M3.1的OSWorld2.0也不是同一版本。不能把两个数字直接相减后宣布进步或退步。

同一发布物也可能留有不一致。M3概览图的OSWorld写75.2，详细表写70.06，后者与评测说明中的200步结果对应；固定HF卡又写75.2。缺少解释时，应保留来源差异，而非自动取最大值。

成本图同样要读单位。M3.1的Automation与DeepSWE图横轴是每任务平均成本，ALE图横轴是152题整套估算总成本，且采用各模型最佳框架与effort。对数轴上的等距离表示相同比例，不是相同美元差；阴影区域也不是误差区间。

截至2026-10-23，官方M3.1公开HF仓库已有模型文件索引和权重分片目录；10月19日发布稿中“稍后开放”的文字属于当时叙述。仓库创建时间、当前公开状态与首次公开时间是三个不同事实。

配套[Lab140](/zh-cn/labs/sparse-blocks)把相同事实移动到不同块边界，展示为什么“命中含键名的块”仍可能漏掉值；它另用一个97280参数decoder检查KL梯度和跨warmup恢复。程序检索成绩、模型梯度诊断与作者成品基准各有不同证据范围。

接着读[H3音画生成](/zh-cn/models/minimax-h3)，区分理解多模态输入与联合生成视频、声音的不同路径。

[MaxProof带读](/zh-cn/papers/maxproof)继续拆开M3证明能力训练与推理时搜索；[Lab144](/zh-cn/labs/proof-population)把作者分数、规则算例和短模型诊断分开核对。

M4 延续了先选块、再做主注意力的思路，又改变了选块发生的时间。第 6 层可以利用第 4 层的中间状态，把读取缺块的机会提前。沿着[两层前瞻与共享 KV](./minimax-m4#two-layer-selection)可以对回输入来自哪一层、主路最终用了哪一组块。

## 8. 自己核对一次

<details><summary>为什么428B总参数与23B激活参数不矛盾？</summary>MoE每token只调用部分专家，但所有专家仍须存储或在需要时加载。激活计算量与总权重容量不同。</details>

<details><summary>M3.1全层稀疏，是否说明前三层也变成MoE？</summary>不是。稀疏注意力控制访问哪些历史KV，MoE控制前馈专家选择，两者属于不同子层。</details>

<details><summary>672×672图像的2304与576各是什么？</summary>14像素patch得到48×48=2304个未合并位置；2×2空间合并后为576个视觉token，边界符另计。</details>

<details><summary>配置写block_size7，可以承诺7倍推理速度吗？</summary>不可以。要计草稿和验证成本、接受率以及系统开销；提出数量不等于接受数量。</details>

<details><summary>输入thinking_mode=disabled，M3.1模板一定关闭思考吗？</summary>固定版本没有这个控制分支，仍输出adaptive说明；需按该版本的reasoning_effort接口使用，不能由参数存在推断生效。</details>

<details><summary>为什么不把ALE图中的111美元当成单题成本？</summary>图中标的是152题完整套件估算总成本，且是特定框架、effort和当时计价条件下的作者结果。</details>

主要来源：[M3发布稿](https://www.minimax.io/blog/minimax-m3)、[M3.1发布稿](https://www.minimax.io/blog/minimax-m31f)、[固定M3文件](https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/f0e1c1e04d40177e4673a22097036854f536e9c0)、[固定M3.1文件](https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/tree/ce7f4df87d2e05262f5775f373dac4772f134041)。权重采用MiniMax Community License，MSA自有内核另有MIT许可，不能混为一个许可。
