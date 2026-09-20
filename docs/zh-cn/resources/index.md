---
id: navigation-resources
title: 实验资源与核算
description: 按任务、精度、上下文和训练方式理解内存与计算需求。
kind: navigation
order: 5
outline: false
---

# 实验资源与核算

“这个模型需要多少显存”没有一个脱离条件的答案。加载权重、生成文本、全参数训练和 LoRA 微调，保存的东西各不相同；上下文长度与批量大小也会改变占用。

先写清要做的任务，再算账。估算中的每一项都应说明模型结构、精度和配置；算出的参数存储量，还不是程序运行时的全部峰值。资源指南会把这些条件拆开，让你知道哪些数字可以推算，哪些需要实际测量。

<ContentDirectory kind="resource" />
