---
id: lab-notice-reranking
title: 失物公告重排实验，领取地点被截掉了吗
description: 对照四份失物公告的原文、模型输入编号和相关分，检查候选齐全时证据仍会怎样消失。
kind: lab
part: 检索与应用
hardware: 浏览器或 Python 3.10+ 标准库重放，模型前向记录来自 CPU
order: 349
sourceChecked: 2026-11-14
code: labs/186-notice-reranking
prerequisites:
  - id: course-fusion-and-reranking
    title: 找到候选以后，再检查谁真的相关
    link: /zh-cn/course/15-applications/fusion-and-reranking
related: [model-bge, lab-reading-room-retrieval, paper-bge-m3]
sources:
  - title: BGE-reranker-v2-m3 固定模型卡
    url: https://huggingface.co/BAAI/bge-reranker-v2-m3/blob/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e/README.md
    version: 成对输入、相关分及 sigmoid 选项
---

<script setup>
import NoticeInspector from '../../.vitepress/theme/components/NoticeReranking.vue'
</script>

# 失物公告重排实验，领取地点被截掉了吗

有人问“红色手套在哪里领取？”失物公告 B 写了领取地点，D 提到的是编织课的样品。两条都被检索到了。先用默认的 48 词元上限，检查公告 B，找找“东门值班室”这几个字。原公告有这句话，送进模型的那一栏还有吗？

<NoticeInspector />

## 四份原件怎么会得到同一个分数

四份公告前面各有三遍相同的登记说明。分词器把问题放在前面，再接公告，首尾还要加上模型使用的特殊符号。48 个位置由整对输入共用。实验保留问题，从公告右侧截断，于是四段独有说明都被截掉。展开编号可见，在同一个问题下，四组完整输入完全相同。

用 v2-m3 查手套时，四份原件都得到约 −6.6401。实验按公告编号显示并列项。A 虽排在屏幕第一行，模型给 A 和 B 的偏好差却是零。上一节的蓝卡实验是正确文档在候选选择时被漏掉，这里应当从保留的文本和输入预算查起。[蓝卡的候选池实验](/zh-cn/labs/reading-room-retrieval)

## 给同一个问题做两次对照

先保持说明在末尾，把上限从 48 调到 256。B 的 27 个独有字符全部进入输入，原始分约为 2.5593；D 得 0.9211。回到原公告，B 说物主应到东门值班室领取，D 却明说未登记失物。两个分数的差异可以提示先读哪条，最终回答仍应引用实际文字。

再把上限恢复到 48，改成把独有说明放在公共前言之前。B 的领取地点这次保住了。它的分数约为 5.2309。这个改变同时挪动了说明位置，改变了截断后保留的内容，不能从这次比较单独推断模型偏好文章开头。若想观察位置的影响，可把上限固定在 256，此时两种排列都能读到全部文字。[BGE 家族与分类头](/zh-cn/models/bge)

## 从首个位置到一个相关分

编码器同时读问题和候选，最后一层首个位置的表示记作 $h$。固定实现的分类头先算 $\tanh(W_1h+b_1)$，再做一次线性映射，得到一个原始分 $z$。在评估模式下，两处 dropout 都停止随机丢弃。点开明细可以看到 $1/(1+e^{-z})$。这个转换在实数上单调递增，四份公告的先后次序不变。要把转换后的数当成“答对概率”，还需要用标注数据检验校准。[分类头源码](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/xlm_roberta/modeling_xlm_roberta.py) · [联合编码与分数](/zh-cn/course/15-applications/fusion-and-reranking)

## 下载后检查输入

[下载失物公告 CPU 实验包](/labs/notice-reranking/notice-reranking.zip)。解压并进入 notice-reranking 目录，运行下面三条命令。前两条只改变输入上限。

~~~sh
python -X utf8 run.py --model v2-m3 --question Q2 --layout tail --cap 48
python -X utf8 run.py --model v2-m3 --question Q2 --layout tail --cap 256
python -X utf8 check.py
~~~

两款重排器、两个问题、两种说明位置和两种上限构成 16 份榜单。包内保存每份榜单的四组输入编号、可见文字、单条和批量模型分数。检查脚本重新计算编号哈希，复核并列和评分变换。包内说明给出单卡精度对照与多卡分片设计；换问题或新增公告需要重新运行对应模型。

<details class="check-question"><summary>哪一种改动能让短预算下的 B 与 D 在输入阶段就出现差异？</summary>

把各自的独有说明放到公共前言之前。保持 48 的预算，在界面查看两份公告的可见文字和输入编号。

</details>

<details class="check-question"><summary>原公告有 100 个字符，为什么不能直接说需要 100 个词元？</summary>

分词器可以把连续字符合并，也可以将一个词拆开。成对输入还包括问题和特殊符号，实际长度应从分词结果读取。

</details>

<details class="check-question"><summary>四条原始分并列，做 sigmoid 能给它们排出优劣吗？</summary>

相同输入值经过同一函数仍得到相同输出值。实验用公告编号稳定显示并列项。

</details>
