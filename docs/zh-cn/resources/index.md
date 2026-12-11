---
id: navigation-resources
title: 实验资源与核算
description: 按任务、精度、上下文和训练方式理解内存与计算需求。
kind: navigation
order: 5
outline: false
---

<script setup>
import { withBase } from 'vitepress'
const builtSite = import.meta.env.PROD
</script>

# 实验资源与核算

“这个模型需要多少显存”没有一个脱离条件的答案。加载权重、生成文本、全参数训练和 LoRA 微调，保存的东西各不相同；上下文长度与批量大小也会改变占用。

先写清要做的任务，再算账。估算中的每一项都应说明模型结构、精度和配置；算出的参数存储量，还不是程序运行时的全部峰值。资源指南会把这些条件拆开，让你知道哪些数字可以推算，哪些需要实际测量。

<ContentDirectory kind="resource" />

## 网站来源与许可 {#site-credits}

本书原创讲解和图示采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。阅读界面的基础样式、进度与书签功能改编自 Datawhale easy-vibe。本书重新编写课程内容，调整了导航、字号和键盘操作。[easy-vibe 来源版本](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d)

网页上的西文字体 Inter 和公式里的 KaTeX 字体各有自己的版权声明，采用 SIL Open Font License 1.1。[Inter 字体许可全文](/notices/Inter-OFL.txt) · [KaTeX 字体许可与保留名称](/notices/KaTeX-fonts-OFL.txt)

<p v-if="builtSite">构建工具会收集网页客户端引用的依赖版本和许可。<a :href="withBase('/notices/dependencies.txt')">查看这次构建的依赖声明</a>。其中 fastdom 将 MIT 全文放在软件包的 README 中，本站另附<a :href="withBase('/notices/fastdom-MIT.txt')">fastdom 的原始许可声明</a>。</p>

第 1207 节的向量加法与逐行 softmax 示例改编自 Triton 官方教程。[代码来源与修改说明](/zh-cn/course/12-training-systems/kernel-tiles#triton-sources) · [Triton 原始 MIT 许可全文](/notices/Triton-MIT.txt)
