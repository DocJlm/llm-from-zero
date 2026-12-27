---
id: lab-document-blocks
title: 预约牌实验，读到的是哪个时间
description: 在两张原图上查看词框，再改动页号、文字和表头，追查六项检查各自能发现的错误。
kind: lab
part: 文档识别与版面评测
order: 300
hardware: CPU，Python 与 Pillow；可用 Windows 英文 OCR 重读原图。单卡与多卡对照见实验设计。
code: labs/168-document-blocks
prerequisites:
  - id: course-image-resolution-and-documents
    title: 小字、表格与多图为什么更难
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related: [model-mistral-ocr, paper-mistral-ocr, course-image-resolution-and-documents, course-visual-evidence-evaluation]
sources:
  - title: 原创预约牌、标注与逐词观测
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/168-document-blocks
    version: Lab168
  - title: 区域类型与阅读顺序的应用
    url: https://mistral.ai/news/ocr-4/
    version: 2026 年 6 月
---

<script setup>
import DocumentBlocksLab from '../../.vitepress/theme/components/DocumentBlocksLab.vue'
</script>

# 预约牌实验，读到的是哪个时间

请在星期一的预约牌上找到两处 18:00。一处单独印在星期旁边，一处在下方表格的右格。打开“显示识别词框”，再把查看区域从“独立时间”切到“开放时间表”。两处都看得清，识别器交回了哪一处？

<DocumentBlocksLab />

## 怎样认定一个词来自这块区域

每个识别词有一个矩形框。比如第一页的 BLUE，左上角是 (38,25)，右下角是 (82,38)。两点取平均，中心就在 (60,31.5)。这个点落在页眉框内，就把 BLUE 记到页眉。再按同一顺序连接区域内的词，与该区域的印刷文字逐字比较。框中心压在边线上时，左边和上边算入，右边和下边排除。一个词如果没有唯一归属，就单独保留供核查。

原图每页标了五块。两页的页眉、大厅名、表内文字各有词框，星期和独立时间都没有词框。十块合起来，完整抄对的是 $6/10=60\%$。如果只拿有词框的六块当分母，会得到 100%，漏掉的四块从账本上消失了。下方表格仍被当作整块比较文字，词框本身没有证明表头横跨两列。[从原图核字段归属](/zh-cn/course/16-multimodal/image-resolution-and-documents)

## 把错误写进记录，看看哪一项会报错

选“交换页眉与标题类型”。第一页的页眉和大厅名同为 BLUE HALL，字符串检查全部通过；类型检查定位了两个原区域。记录中的 `0:title` 表示页索引为 0 的标题，“0”是第一张图。再试“缩短跨列表头”。两列的时间和表头文字都还在，只有单元格的跨度出现差异。试着先预测“改错页号”和“抄错时间”各会点亮哪一项，再切换验证。[文档模型怎样返回区域](/zh-cn/models/mistral-ocr)

这些改动从人工参考记录出发，每一块都保留了原来的身份，方便一次观察一种变化。“漏掉大厅名”还会让它后面的块提前一位，因而同时触发覆盖检查与逐位置的顺序检查；这不表示后面每一块都被漏掉了。“删去分数”会留下十个缺失值，仍然可以检查文字与表头。上面的图片词框来自一次实际识别，下方的结构对照由程序构造。[不同规则如何计分](/zh-cn/papers/mistral-ocr)

## 下载后复算

[下载预约牌 CPU 实验包](/labs/document-blocks/document-blocks.zip)。解压进入 document-blocks 目录，用 Python 3.10 或以上运行。第一项检查会核对原图像素和八种改动；最后一条直接使用包里的逐词记录，其他系统也能复算。

~~~sh
python -m pip install -r requirements.txt
python -B check.py
python -B run.py --case lost_colspan
python -B score_words.py
~~~

有 Windows 英文识别语言包时，可以在 Windows PowerShell 中运行下面两行。从第一条输出中找第二页的 GOLD，核它的框是否落在大厅名区域；然后查看第二条输出里的逐块结果。

~~~powershell
powershell.exe -NoProfile -File ./read-windows.ps1 -OutputFile my-observations.json
python -B score_words.py my-observations.json
~~~

要研究字号的影响，先复制两页图，只改独立时间的字形大小，保留原图、变化后的图及各自标注，按区域对照错误怎样变化。单卡对照可在相同图上运行有公开权重的模型，保存原始回答，再按它实际支持的坐标和结构评分。扩到多卡时按整份文档分片，用页号排查重复和遗漏，再将各卡的正确块数相加，除以总参考块数。包内 README 记录了这些实验的控制变量、速度和显存采集项。

<details class="check-question"><summary>全文检索能找到星期二的 20:00，可以说上方的时间读到了吗？</summary>

打开星期二，选独立时间和表格分别查看。返回的是表内 20:00 的词框，上方独立时间没有对应词框。

</details>

<details class="check-question"><summary>两行文字和坐标都对，为何还会报两个类型错误？</summary>

“交换页眉与标题类型”把两个区域的用途对调了。按标题取大厅名的程序会取到页眉。

</details>

### 两张卡的分数可以直接平均吗？ {#combine-regions}

<details class="check-question"><summary>两张卡分别读对 3/5 和 9/15 块，应怎样合并？</summary>

正确数相加为 12，总数相加为 20，整体得到 60%。这次两张卡恰好都答对了 60%，直接平均也能算对。换一组数再查一次。

假设第二张卡只读对 6/15 块。两张卡各自的正确率是 60% 和 40%，直接平均会报 50%。把 20 块标注排到一起，真正读对的只有 $3+6=9$ 块，按块算是 45%。第二张卡负责的区域是第一张的三倍，它对整体正确率的影响也应是三倍。[把这道题换成盲评的票数](/zh-cn/papers/mistral-ocr#two-votes)

</details>
