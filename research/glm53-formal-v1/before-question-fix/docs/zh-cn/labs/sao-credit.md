---
{
  "id": "lab-sao-credit",
  "title": "观察不是动作：把优势沿正确的链传回去",
  "description": "用精确分数比较动作链GAE、错误loss mask、终止bootstrap及虚拟组等待。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 148,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "course-ppo-clipping",
      "title": "PPO究竟截断了什么",
      "link": "/zh-cn/course/11-reinforcement/ppo-clipping"
    }
  ],
  "related": [
    "model-glm53",
    "paper-sao",
    "paper-mhc",
    "lab-index-pool",
    "lab-mhc-mixing"
  ],
  "sources": [
    {
      "title": "SAO原报告v1",
      "url": "https://arxiv.org/abs/2607.07508v1",
      "version": "14页全文和14页图像，CC BY 4.0"
    }
  ],
  "code": "labs/134-sao-credit/README.md",
  "hardware": "CPU；单GPU与多GPU扩展方案另列",
  "goals": [
    "用精确分数比较动作链GAE、错误loss mask、终止bootstrap及虚拟组等待。"
  ]
}
---

# 观察不是动作：把优势沿正确的链传回去

模型说“查第2个柜子”，工具返回一段文字，模型再决定“打开它”。工具返回的词不是模型采样的动作。若先对整段文本算优势，再把工具词的loss清零，模型动作的优势仍可能已经被这些词影响。

本实验用Python标准库的有理数计算，不加载模型。配套[SAO带读](/zh-cn/papers/sao)；论文为Hou、Li、Tang、Dong的[SAO v1](https://arxiv.org/abs/2607.07508v1)，CC BY 4.0。本项目原创例子和程序不复制作者训练实现，也不复现论文模型分数。

## 1. 运行与输出

下载[Lab134完整练习包](/labs/134-sao-credit/sao-credit-v1.zip)，解压后进入lab134目录，再运行下面的命令。可单独查看[程序文本](/labs/134-sao-credit/run.py.txt)、[CPU结果](/labs/134-sao-credit/cpu-reference-v1.json)、[来源说明](/labs/134-sao-credit/source-notes-v1.txt)与[校验值](/labs/134-sao-credit/SHA256SUMS.txt)。

在仓库根目录，用Python 3运行：

    python -B -X utf8 labs/134-sao-credit/run.py --out labs/runs/my-sao-credit

输出目录必须尚不存在。程序只依赖标准库；run.py也可以单独复制到其他目录运行。不要使用-O，它会关闭断言，程序会主动拒绝。

results.json是确定性的计算结果；provenance.json保存环境、脚本/结果SHA和实际程序耗时。虚拟调度里的tick不是秒，也不是设备性能日志。cpu-run-v1保存实际首轮输出；仓库外中文空格路径复跑同SHA。

## 2. 先算两个动作

动作前价值分别为0.2、0.4，最后奖励1，gamma=1、lambda=0.9，真正终止后的bootstrap=0。

最后动作的优势是1−0.4=0.6；前一动作先算0.4−0.2=0.2，再加0.9×0.6，得到0.74。

现在在两个动作之间插一个“观察词”，故意给它的伪价值设8。若把它也当递推节点，前一动作优势变为1.446；最后再把观察词loss设0，并不能把前一动作的优势恢复成0.74。这是人为构造的反例，不是模型真实估值。

程序按角色抽取动作链，再递推，保持动作价值、奖励和边界相同，改变观察节点数量与伪价值。972组核心输入与独立闭式求和比对；每组12种观察变体，共11664次比较。gamma=lambda=1时出现望远镜消去，错误路径在这类特例也可能碰巧相同，所以不能只用这一种参数验证。

这里固定了动作节点的价值。真实模型仍需要读取工具观察；改变观察语义，下一动作价值也会变化。跳过递推节点不等于从上下文删掉观察。

<ActionCreditLab />

## 3. 真正结束与暂时截断

两个动作尚未拿到奖励时，若任务真正终止，bootstrap为0；若只是采样预算用尽，可以在明确的任务约定下保留后继状态估值。

示例gamma=0.9、lambda=0.8：真正终止得到[-0.128,-0.4]；使用0.6后继估值的截断例得到[0.2608,0.14]。不能把所有超长任务都自动标成终止，也不能把任意失败当作可继续。

外部奖励应先归到负责它的动作边界。程序拒绝直接把非零奖励塞给观察行，避免“跳过观察”时静默丢奖。

## 4. 一条轨迹能入队，不等于batch只有一条

程序固定32个虚拟完成事件，分8组、每组4条。比较单条完成即可入队与整组完成后才能入队；组额外等待总量为111个虚拟tick。

随后两边都用batch8组包。即使每任务只采一条，训练仍可等够一个batch；SAO论文实际batch128，不能把single-rollout翻成每个优化步只用一个样本。

虚拟版本钟固定为floor(tick/3)，只展示额外等待怎样增加版本差；没有真的更新策略。该控制例固定相同轨迹，专门隔离等待屏障，不是复刻论文两个采样分布。论文同样128条轨迹下，SAO是128个prompt×1，而GRPO是16个prompt×8，prompt覆盖另有区别。

## 5. 两个容易误读的诊断

预测值比真实回报统一高10时，残差没有方差，解释方差EV仍可为1，均方误差却为100。EV反映相对起伏，不保证绝对校准；真实回报全相同、分母方差0时还需另作定义。

论文写比例带为(1−epsilon_low,1+epsilon_high)，实验段又给0.3和5.0。按epsilon代入得到(0.7,6.0)；若当成直接端点则为(0.3,5.0)。程序并排展示两种读法和开闭边界，不擅自认定作者实际实现哪一种。它没有运行梯度；是否停止比例权重求导的差别沿[Lab131](/zh-cn/labs/glm5-async-credit)的独立证据。

## 6. 检查范围与继续

两个成功运行各完成972核心例、11664观察比较，2个CLI拒绝场景和5个函数输入合同检查通过。重复运行只验证可迁移与确定性，不算额外独立场景。

没有策略采样、模型前向、反向传播、优化器或GPU。后续小模型、critic、异步队列和多GPU对照均见[完整训练设计](/labs/134-sao-credit/training-design-v1.txt)，尚未实现或执行。
