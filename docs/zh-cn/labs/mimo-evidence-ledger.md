---
id: lab-mimo-25-26
title: Lab190　给 MiMo 的缓存、对话历史和表格逐项对账
description: 在 CPU 上从融合投影倒推 KV 头，换三个切点重采样闭馆通知，并重算报告的三种视觉占比。
kind: lab
part: 模型资源与后训练证据
order: 364
hardware: CPU，Python 3.10 及以上，标准库
code: labs/190-mimo-evidence/run.py
sourceChecked: 2026-12-10
prerequisites:
  - id: model-mimo-25-26
    title: MiMo 的投影与训练检查点
    link: /zh-cn/models/mimo-v2-5-6
related:
  - paper-mimo-v26
  - lab-mimo-v2-flash
  - resource-memory-ledger
sources:
  - title: MiMo-V2.5 固定配置
    url: https://huggingface.co/XiaomiMiMo/MiMo-V2.5/blob/e810e497e21470fcaa726f403ecbf2c369cddb13/config.json
    version: e810e497；尺寸另与发布分片头核对
  - title: MiMo-V2.5-Pro 固定配置
    url: https://huggingface.co/XiaomiMiMo/MiMo-V2.5-Pro/blob/c3b82a1356f9b15a1b903d7840f5277ce5944e70/config.json
    version: c3b82a13；同口径资源对照
  - title: MiMo-V2.6 技术报告
    url: https://arxiv.org/abs/2610.11959v1
    version: v1，图 13、表 4 及表 6
---

# Lab190　给 MiMo 的缓存、对话历史和表格逐项对账

先猜一个结果。读到第 129 个位置时，窗口长 128 的层已经装满，全模型的有效缓存还会增长吗？把答案写在纸上，再从命令输出中找出具体是哪几层让数字变化。

[下载离线实验包](/labs/mimo-25-26/mimo-evidence-v1.zip)，全部解压，进入能看到 `run.py` 和 `facts.json` 的文件夹，再打开终端。输入 `python --version`，确认 Python 至少是 3.10。以下三个实验独立运行，使用 Python 标准库。输出写到终端，可用 `> result.json` 保存其中一次。想核对下载内容时，使用[文件校验值](/labs/mimo-25-26/SHA256SUMS.txt)。

## 第一步，找出第 129 个位置的账单 {#cache-cases}

```text
python -X utf8 run.py geometry v25 128
python -X utf8 run.py geometry v25 129
python -X utf8 run.py geometry v25 4096
python -X utf8 run.py geometry pro 4096
```

输出中的 `kv_heads` 是程序从文件头形状推得的头数。`global_bytes` 是全局层的有效键值字节，`window_bytes` 是滑窗层的有效键值字节。把前两次输出相减，普通版的全局层增加 23,040 字节，滑窗层增加 0 字节。第一个命令输出的 `fraction` 是 1，它的分母假设保留同样的层和头，仅让滑窗层也存下全部历史。

| 4,096 个位置，每个缓存元素 2 字节 | 全局层字节 | 滑窗层字节 | 合计 MiB | 相对取消裁剪 |
| --- | ---: | ---: | ---: | ---: |
| v25 | 94,371,840 | 25,559,040 | 114.375 | 61/464 |
| pro | 209,715,200 | 39,321,600 | 237.5 | 19/112 |

现在只改一项。命令末尾加 `--batch 2`，假设两条同长度序列各占一份缓存，合计翻倍。恢复单序列后加 `--element-bytes 1`，观察有效字节减半。文件头给的是权重类型；缓存采用几字节由这次实验明确指定。若想知道投影行数如何推出这些数，请看[从形状认 KV 头](../models/mimo-v2-5-6#read-qkv-shape)。

按[共享键值的投影宽度](/zh-cn/course/09-modern-architectures/shared-key-values#投影维度怎样变化)画出查询、键和值三列。先用投影输出行数除以每头宽度，再乘保留位置数。若把查询头数也抄到键和值两列，后面的每一步乘法都可能正确，结果仍会高估。

## 第二步，把学生送回固定历史重答一轮 {#reroll-one-turn}

```text
python -X utf8 run.py prefix --seed 3
python -X utf8 run.py prefix --seed 4
```

三轮问题围绕同一条闭馆通知。每次先看 `fixed_prefix` 的最后一条，它是这次要答的问题。`student_tokens` 是新抽出的“版本”和“时间”，每项有学生、教师给这个选中符号的概率。`demonstration` 是原示范在这个位置给的回答。程序把一句话简化成两个符号，用事先写好的小概率表代替模型。

用种子 3 看第一轮，学生抽到了“更正版”，学生给它的概率为 0.25，教师只给 0.05。接着两者都看到学生写的“更正版”，教师给接下来的“18点”以 0.95 的概率。第二个词和错误的版本很搭，仍可能组成对原问题的错答。教师的逐词反馈与整句是否答对是两个量。

再找第二轮 `fixed_prefix` 里的第一条助手发言，它写着“原版 16点”。你现在能同时指出哪句话来自示范、哪句话是第一轮学生自己的回答。更换种子，再逐轮比较固定历史和新回答。[图 13 的三个切点](../papers/mimo-v2-6#fixed-prefix)

## 第三步，从原列复算比例与增量 {#read-stage-scores}

```text
python -X utf8 run.py tables
python -X utf8 check.py
```

打开 `facts.json` 的 `billion_tokens`。视觉行依次保存 21.2、27.4、9.4，原表的三列单位为十亿 token、百分比、十亿损失 token。程序从展示计数计算比例，**不拿中间那列当作计数**。例如视觉损失占全部损失约 34.56%，而视觉数据内部计入损失的比例约 44.34%。只看输出，能否写出两个分数各自的分母？答案见[表 4 带读](../papers/mimo-v2-6#choose-denominator)。

输出的 `score_differences` 来自表 6 中两项任务各自的三列。如果把文档问答从 9.0 到 19.5 写成“提高 10.5%”，读者可能理解成只乘 1.105。写成“提高 10.5 个百分点”可直接回算。两个领域各自后续训练得到的检查点也应分别标注。

## 有运行条件时，怎样和引擎对照 {#measure-cache}

CPU 练习交付的是缓存算术、玩具采样和表格复算。要做设备实验，可以先选一款能在已有设备上装入的小型混合注意力模型，固定版本、量化、KV 类型、批量、长度和缓存策略。把它的层表和宽度代入公式，留一份自己的预期值。小模型用来核测量方法，换到 MiMo 权重时需重新计算。

单卡先记录加载权重后的分配量，再对同一短文生成一个 token。重复取恰好跨窗口前后的两种长度，分别记录引擎有效缓存、预留页数、设备峰值、预填充和逐 token 解码耗时。对齐引擎报告的位置数，提示与新增 token 分开记。即使有效负载只差一个位置，引擎也可能提前申请整页，设备峰值还包含临时工作区。每个长度重复测量并保留原值，才能解释这种台阶。

多卡沿用同一输入、输出上限、精度、并行布局和引擎版本做同配置重复，再单独改变并行度。逐卡记录实际头分配、是否复制 KV、各卡峰值以及步间通信；同时报告最大单卡与跨卡合计。拿算术直接除以卡数会遗漏复制和不均匀分片。真实模型所需磁盘、内存和显存要在下载与排机前单列。[资源账本](../resources/memory-ledger)

::: details 如果设成 0 个已缓存位置，比例为何显示 null？
此时两种缓存策略的有效负载都是 0，除法的分母为零。字节数仍可明确写成 0。若输入超过固定配置的最大位置 1,048,576，程序会直接提示输入范围错误。
:::
