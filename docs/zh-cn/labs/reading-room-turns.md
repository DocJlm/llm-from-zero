---
id: lab-reading-room-turns
title: 阅览室对话实验，同样长的输入差在哪
description: 并排查看两版真实分词器记录的完整文本和全部词元编号，切换工具返回、回答方式、旧标记与助手前缀。
kind: lab
part: 对话模板与输入边界
hardware: CPU，Python 与固定分词器文件。单卡和多卡推理评测设计见实验包。
order: 324
code: labs/176-reading-room-turns
sourceChecked: 2026-11-14
prerequisites:
  - id: course-chat-templates-labels
    title: 一段对话怎样变成训练样本：角色、模板与回答标签
    link: /zh-cn/course/10-finetuning/chat-templates-and-labels
related: [model-granite-41-42, paper-granite-41-42, course-reasoning-model-pipeline]
sources:
  - title: Granite 4.1 技术博客
    url: https://huggingface.co/blog/ibm-granite/granite-4-1
    version: 核至 2026-11-14
  - title: Granite 4.2 技术博客
    url: https://huggingface.co/blog/ibm-granite/granite-4-2
    version: 核至 2026-11-14
  - title: 固定的 4.2 对话模板
    url: https://huggingface.co/ibm-granite/granite-4.2-3b/blob/4e9c275e232f10211ec88644d106a1f6a1b60e06/chat_template.jinja
    version: 4e9c275
---

<script setup>
import ReadingRoomTurnsLab from '../../.vitepress/theme/components/ReadingRoomTurnsLab.vue'
</script>

# 阅览室对话实验，同样长的输入差在哪

读者先问三号桌，助手确认桌号；读者再问是否空闲。两个场景分别停在新问题之后和桌位查询返回之后。下面展示两个真实分词器在 CPU 上为这份人工对话生成的记录。先展开完整文本，找找“桌号是三号”和“三号桌空闲”分别出现在哪里。

<ReadingRoomTurnsLab />

## 先改回答方式，看最后两个编号

保持“已收到桌位记录”，勾选“加上下一条助手前缀”，不勾选保留旧标记。4.2 的默认方式在尾部写入开始标记和换行，最后两个编号是 100274、198。选“直接作答”后，最后两个编号变成 100274、100275，一对标记立即闭合。两种输入各有 120 个词元。切到“低开销”，总数变成 129；展开输入找到新增的提示，它位于最后一个用户问题的末尾，并没有附在桌位结果之后。[版本变化如何影响输入](/zh-cn/models/granite-41-42)

## 一段旧对话和一个未结束的工具循环

选“已收到桌位记录”时，CARD-NEW 来自当前回合的人工助手记录。试着切换“保留上一轮的过程标记”，看哪一个版本重新写入 CARD-OLD，公开答复“桌号是三号”是否随之变化。然后切成“读者刚问空位”：当前场景尚无调用与返回，开启保留旧记录也不会凭空得到 CARD-NEW。两种场景、三种回答方式、两个开关和两个版本，合计 $2\times3\times2\times2\times2=48$ 份记录。有些设置给出完全相同的输入，不能把 48 份记录理解成 48 次不同的模型回答。[两篇技术博客怎样划分训练任务](/zh-cn/papers/granite-41-42)

## 在自己的目录重放

[下载阅览室对话 CPU 实验包](/labs/reading-room-turns/reading-room-turns.zip)。解压后进入 reading-room-turns 目录，依照 README 安装 Python 依赖，再运行下面的命令。准备脚本按固定 revision 下载每个版本五份分词相关文件，校验通过后可离线重放；不需模型权重。

~~~sh
python -B prepare.py --sources ./tokenizers
python -B run.py --sources ./tokenizers --version 4.2 --stage after-tool --mode direct
python -B check.py --sources ./tokenizers
~~~

要比较实际回答质量，可在单卡扩展中把输入编号与模型版本成对保存，另行生成答案，对照桌位记录判分；多卡按题汇总同条件的答案、截断和缺答情况。这里的 120 和 129 只计送入模型前的输入长度。

<details class="check-question"><summary>把“低开销”切到 4.1，没看到新增提示，这次操作是否失败？</summary>

固定 4.1 模板没有读取这个 4.2 选项。可展开文字逐项比较，输入相同是此版本的结果。

</details>

<details class="check-question"><summary>裁掉 CARD-OLD 后，如何确认读者看到过的原答还在？</summary>

展开完整输入文本，查找原答“桌号是三号”，再单独找 CARD-OLD。

</details>

<details class="check-question"><summary>可从 120 个输入词元推断生成 120 个输出词元吗？</summary>

输入在渲染阶段已经确定。输出需要实际解码，长度另受停止条件与生成上限影响。

</details>
