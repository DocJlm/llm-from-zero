---
id: model-mistral-ocr
title: Mistral OCR 怎样把文字指回原页
description: 从两页预约牌追踪文字、页码、区域、表格和置信度，读懂 OCR 各代返回的数据。
kind: model
part: Mistral 与多模态模型
family: Mistral / OCR
versions: ["2503", "2505", "2512", "4.0", "4.1"]
order: 298
code: labs/168-document-blocks
sourceChecked: 2026-11-14
prerequisites:
  - id: course-image-resolution-and-documents
    title: 小字、表格与多图为什么更难
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related: [paper-mistral-ocr, lab-document-blocks, course-image-resolution-and-documents, course-visual-evidence-evaluation]
sources:
  - title: Mistral OCR 四代发布说明
    url: https://mistral.ai/news/ocr-4/
    version: 2026 年 6 月
  - title: OCR 版本与接口变更日期
    url: https://docs.mistral.ai/resources/changelogs
    version: 核至 2026-11-14
  - title: Python 客户端页对象
    url: https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/client/models/ocrpageobject.py
    version: 固定 d3da3bd
---

# Mistral OCR 怎样把文字指回原页

星期一的预约牌上有两行 BLUE HALL。第一行是整套预约牌的页眉，第二行是当天开放的大厅。星期二，页眉照旧，第二行换成 GOLD HALL。有人把两行字完整抄下来，再删掉“重复”的第一行。到第二天，你还知道哪一行可以删吗？先打开实验，来回切换两页，找出随日期改变的那一行。[对照预约牌原图](/zh-cn/labs/document-blocks)

把图上印的字转成可搜索的字符，叫作光学字符识别（OCR）。如果下一步要按大厅归档，还要保存字来自哪页、哪个区域，以及该区域在文档里做什么。页眉和大厅名即使拼写相同，也应各自留下一条记录。

## 从读一页到指出哪一块

2025 年 3 月的第一代把页面转成 Markdown，让段落和图像按阅读顺序出现。拿一页图文说明书来说，保留插图在两段之间的位置，读者才能找到“见上图”指的对象。5 月的第二代（2505）模型卡还列出结构化标注，可以请求提取业务所需的字段。这样的字段有助于归档，回查时仍要对照原页。[初代说明](https://mistral.ai/news/mistral-ocr/) · [第二代模型卡](https://docs.mistral.ai/models/ocr-2-25-05)

第三代（2512）支持用 HTML 返回表格。预约牌表头 OPEN HOURS 横跨两列，下一行有两个时间。写成一串字符可以读出时间，用 `colspan="2"` 才能让表格软件复原这个跨列的表头。第四代 4.0 于 2026 年 6 月 23 日加入按阅读顺序返回的区域列表。程序可以选出类型为标题的块，并把矩形画回去，让人检查截取的是页眉还是大厅名。[第三代的表格示例](https://mistral.ai/news/mistral-ocr-3/) · [第四代发布材料带读](/zh-cn/papers/mistral-ocr)

4.1 于 7 月 16 日发布，8 月 31 日正式可用。7 月的变更还把两个别名 `mistral-ocr-latest` 和 `mistral-ocr-4` 指向 4.1，4.0 的退役日期为 9 月 30 日。如果要比较同一页在六月和八月的表现，两份请求都写 latest 会留下歧义。应保存请求日期、实际模型标识、原图和完整响应。[版本日志](https://docs.mistral.ai/resources/changelogs) · [4.1 模型卡](https://docs.mistral.ai/models/ocr-4-1)

## 在缩小的图片上找回原框

实验原图宽 480、高 320 像素。首个页眉框左边距 24、上边距 16，右下角在 (456,44)。浏览器等比缩到 240 像素宽，所有坐标都乘 $240/480=0.5$。左上角因此在 (12,8)，框高为 14 像素。原记录里还要带页号。两张预约牌的页眉处在相同坐标，仅凭矩形无法决定该打开哪一张图。[页面缩放与区域坐标](/zh-cn/course/16-multimodal/image-resolution-and-documents)

固定版本的客户端定义将页索引、页面尺寸、块类型和矩形坐标分别保存。表格块还能指向表格记录。先用页索引取图，再按对应页的尺寸缩放框，最后核框里的文字及类型。服务公开这些输入输出约定，内部训练数据的构成与识别网络的具体参数仍属未知。[页对象定义](https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/client/models/ocrpageobject.py)

## 哪一种分数能帮人复核

想找一页中最值得人工复核的表格，先看请求要了哪一层分数。在 4.1 的接口中，`page` 返回页分，`block` 返回页分和块分，`word` 返回页分和词分。块的文字平均置信度、文字最低置信度、区域类型置信度各有字段。一块里有二十个词，只读错闭馆时间，平均值仍可能很高。即使每个字都很清楚，判断它是标题还是页眉也可能出错。[接口变更记录](https://docs.mistral.ai/resources/changelogs) · [块分数字段](https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/client/models/ocrblockconfidencescores.py)

若响应缺少分数，先记“缺失”。要决定哪些结果可以自动入库，在另一批有人工参考的页面上逐个试阈值，同时记录保留了多少块，以及保留的块有多少正确。只留下一个极容易的页眉，就能得到漂亮的正确率，却无法替读者找出任何闭馆时间。[用原图核验证据](/zh-cn/course/16-multimodal/visual-evidence-evaluation)

<details class="check-question"><summary>两个 BLUE HALL 的文字相同，为什么还要保存两条？</summary>

两条记录指向不同位置，承担页眉和当天大厅名两种作用。换到星期二，只有大厅名改变。

</details>

<details class="check-question"><summary>图像等比缩到原宽的一半，右边界 456 应画在哪里？</summary>

在距图像左边 228 像素处。若图像在网页里还有外边距，坐标原点取图像左上角。

</details>

<details class="check-question"><summary>只请求词分数，可以从缺失的块类型分数推断什么？</summary>

这个请求没有提供块类型分数。若业务关心页眉是否被错认成标题，要拿区域类型与人工标注对照。

</details>
