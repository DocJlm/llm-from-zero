---
{
  "id": "lab-mhc-mixing",
  "title": "多路混合保留了什么",
  "description": "用精确矩阵、有限归一化与动态权重导数检验残差混合的理论边界。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 149,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "course-residual-normalization-ffn",
      "title": "残差、归一化与前馈网络",
      "link": "/zh-cn/course/06-transformer/residual-normalization-ffn"
    }
  ],
  "related": [
    "model-glm53",
    "paper-sao",
    "paper-mhc",
    "lab-index-pool",
    "lab-sao-credit"
  ],
  "sources": [
    {
      "title": "mHC原报告v2",
      "url": "https://arxiv.org/abs/2512.24880v2",
      "version": "19页文字、14页图像覆盖图表公式；arXiv非独占分发许可"
    },
    {
      "title": "固定Transformers模型实现",
      "url": "https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/src/transformers/models/glm5_next/modeling_glm5_next.py",
      "version": "360d22e2；模型文件累计全文、配置/处理器及选定框架代码；随机小模型检查"
    }
  ],
  "code": "labs/135-mhc-mixing/README.md",
  "hardware": "CPU；单GPU与多GPU扩展方案另列",
  "goals": [
    "用精确矩阵、有限归一化与动态权重导数检验残差混合的理论边界。"
  ]
}
---

# 多路混合保留了什么

两个人把各自的数互相平均，总和可以不变，但两人的差别会消失。本实验从这件事出发，检查双随机矩阵、有限轮行列归一化，以及输入相关权重的导数。先读[mHC带读](/zh-cn/papers/mhc)，再看这些数来自哪一步。

## 1. 运行一个不需要模型的实验

下载[Lab135完整练习包](/labs/135-mhc-mixing/mhc-mixing-v1.zip)，解压后进入lab135目录，再运行下面的命令。可单独查看[程序文本](/labs/135-mhc-mixing/run.py.txt)、[CPU结果](/labs/135-mhc-mixing/cpu-reference-v1.json)、[来源说明](/labs/135-mhc-mixing/source-notes-v1.txt)与[校验值](/labs/135-mhc-mixing/SHA256SUMS.txt)。

安装Python 3后，在本目录运行：

    python -B -X utf8 run.py --out my-run

输出目录必须尚不存在。程序使用标准库，不安装模型库、不下载权重。不要使用会禁用断言的-O选项。成功后产生results.json和provenance.json；前者是数学结果，后者记录程序版本、来源校验值和本次运行时间。

已有结果在[cpu-run-v1/results.json](/labs/135-mhc-mixing/cpu-reference-v1.json)。这里的计算耗时不是模型吞吐量。部分计算使用精确分数，浮点部分只对本实验列出的输入做检查。

## 2. 先看精确分数，再看浮点误差

程序构造14个4×4双随机矩阵：恒等、均匀平均、循环置换，以及11个由全部24种置换的正权重混合构成的矩阵。每个矩阵作用于81个取值为−1、0或1的向量，共1134次检查。检查总和保持、结果落在输入取值范围内，以及平方和不增加。

还检查14×14=196种矩阵乘积的双随机性。这些有限例子帮助理解定理，不是用抽样代替证明。结果中的分数保留分子分母，避免把浮点误差误认成理论不成立。

均匀矩阵把[1,−1,0,0]变成全0：总和保持，却不能恢复原向量。可以自行把输入改成[1,1,1,1]，观察公共分量为何保留。

## 3. 二十轮后检查两边的和

五个logits矩阵分别运行1、2、5、20、100轮，两种归一化顺序、两种epsilon，共100组浮点计算。

第一种先取指数，再反复先列后行，便于对照论文式9；第二种先逐行softmax，再按列归一化，后续先行后列，便于观察Flash参考实现的顺序。epsilon为0或0.000001，两组都是本实验设定，不冒充作者训练配置。

在结果中查找finite_20_iteration_counterexample：logits为[[0,0],[0,−20]]，先列后行、epsilon为0。它最后一步归一化了行，列和仍未完全收敛，谱范数也略大于1。观察轮数增加后的变化，但不要据此给任意输入承诺固定轮数误差。

## 4. 权重会随输入变化

input_dependent_example里有一个两路动态平均函数。指定输入处的固定混合矩阵范数是1，但完整函数的Jacobian范数为5。程序用中心差分计算四个导数，与手算[[3,−2],[−2,3]]比较。

这说明“每个输入处A双随机”不能替代对函数A(x)x求导。这里没有训练出的模型，也没有用这个例子证明真实mHC失败；带读给出了完整推导。

<MhcMixingLab />

## 5. 存储公式里的整数边界

memory_enumeration枚举4种流数、4种层数下的重算块长。计算的是n×ceil(L/k)+(n+2)×k，以每个特征宽度C的元素数为单位；不包含与k无关的F输出、参数、优化器、通信缓冲区和分配器开销。

另一个算例把60层隔成6段，每段10层，禁止重算块跨段，并假定同一时刻只有一个重算块的临时激活驻留。这个公式下最优块长为5；不限制分段时为6。它是串行重算的边界模型，不能视作六张GPU同时运行的峰值显存。真实流水线需要分别统计每个设备上的阶段、微批和并存缓存。

IO_example_n4_C2560只算残差维护的元素访问：普通形式7680，未融合HC为87088。unconstrained_gain则展示1.1倍线性增益的连乘；两项都不是训练日志或设备测量。

### 总和一样，还能找回原来的两个人吗？ {#same-total}

<details class="check-question"><summary>两个不同的输入，怎样得到相同的平均结果？</summary>

把两个人的值都换成两数的平均。输入 1、−1 或 0、0，输出都为 0、0。两次总和都保持了，但仅凭输出无法恢复两人原来的差值。四路均匀平均也有同样的例子。

</details>

<details class="check-question"><summary>最后一次按行归一化，为什么还要看列？</summary>

看 `finite_20_iteration_counterexample` 的第一列。上下两项约为 0.02439027 和 0.99999992，相加约 1.02439019。两行各自的和都是 1，列和却还差约 0.02439。只报告最后处理的那一边，会漏掉这项误差。

</details>

<details class="check-question"><summary>把权重固定时方向不放大，输入改变权重后呢？</summary>

在示例点，两行都取平均，差异方向 (1, −1) 会变成零。若权重也随输入变，局部导数矩阵的两行是 (3, −2) 和 (−2, 3)。乘同一方向得到 (5, −5)，长度放大到五倍。两次计算分别固定了不同的量。

</details>

## 6. 可以继续验证的内容

先尝试修改一个矩阵，让它“每行和为1、每列和不为1”，观察哪条性质首先失效。再把两个方向的归一化顺序互换，对照有限轮输出；不要只比较最终一侧的和。

进一步的网络训练、精度、单GPU和多GPU设计在[training-design.md](/labs/135-mhc-mixing/training-design-v1.txt)。当前脚本没有神经网络、自动求导、优化器或GPU路径。

配套[GLM专题](/zh-cn/models/glm53#streams)解释四路残差在模型中的位置；本脚本的矩阵计算与框架小模型检查分别记账。
