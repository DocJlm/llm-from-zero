---
id: model-codestral-embed
title: Codestral Embed 怎样找到该改的文件
description: 把小票需求与代码片段变成可比较的坐标，检查压缩后的长度，再从片段还原到文件。
kind: model
part: 代码表征与检索
family: Codestral
versions: ["codestral-embed-2505"]
order: 313
sourceChecked: 2026-12-11
code: labs/173-code-file-retrieval
prerequisites:
  - id: course-retrieval-vectors
    title: 怎样把问题和段落变成可比较的向量
    link: /zh-cn/course/15-applications/retrieval-vectors
related: [model-codestral, paper-codestral-embed, lab-code-file-retrieval]
sources:
  - title: Codestral Embed 发布文与检索图
    version: 2025-05-28
    url: https://mistral.ai/news/codestral-embed/
  - title: Code Embeddings 接口文档
    version: 2026-12-11 重核输出类型、默认维数 1536、示例 1553 与上限 3072
    url: https://docs.mistral.ai/inference/embeddings/code-embeddings
  - title: 官方代码检索 Notebook
    version: 固定 b37f7eb
    url: https://github.com/mistralai/cookbook/blob/b37f7ebfd08bcc326ad86622585c39648490e9b9/mistral/embeddings/code_embedding.ipynb
---

# Codestral Embed 怎样找到该改的文件

一张小票少算了两件商品。同事只记得“扫过三本书，件数却显示一”，文件名、变量名一个也想不起来。搜索“件数”可能得不到结果，因为程序员写的是 count。你需要的是一小列可以打开核查的文件，最好第一份里就能看到加总数量的那一行。

## 给问题和代码各留一串坐标

可以先把每个函数的路径与正文放在一起，让编码器把这段文字映成一串数，同时保存片段编号和文件路径。提问时用同一模型和输出设置给问题编码，再按向量相似度排片段。路径也会影响表示。测试两种切块方式时，要让两边都带路径，才能解释两次结果的差别。Codestral Embed 的 2025 年 5 月发布版本标作 codestral-embed-2505，支持从自然语言或代码检索代码。光标补全则需要由另一类模型生成缺失文字。[发布说明](https://mistral.ai/news/codestral-embed/) · [光标补全怎样形成输入](/zh-cn/models/codestral)

一个文件可能贡献十个片段。若相似度最高的两个片段都属于金额计算，给两条搜索结果却只能打开同一个文件。可以用每个文件得分最高的片段代表它，再取所需数量的不同文件。实验里有一个专门加件数的函数，看看它的片段在哪一步排到了金额函数后面。[小票文件检索实验](/zh-cn/labs/code-file-retrieval)

## 把一串坐标装进多少字节

假设要存一百万个 256 维片段。用 float32，每个片段要 $256\times4=1024$ 字节；用 int8 要 256 字节；若每个坐标只留一个符号位，八个坐标共用一字节，每个片段只要 32 字节。乘以一百万，就是这三种选择各自的原始向量载荷。另需给片段原文、文件路径和搜索索引留空间。

接口给出五种输出格式。float、int8、uint8 按坐标返回数值；binary 和 ubinary 把位装进有符号或无符号字节。输出维数和返回列表的项数因此有不同含义。文档把默认维数写作 1536，上限为 3072，同页示例却把未指定维数的结果写成 1553。接入程序时显式写明维数、记下请求格式，再验证每一行的实际长度。批量处理还要按响应中的 index 把每行接回它对应的输入。[输出格式与示例](https://docs.mistral.ai/inference/embeddings/code-embeddings)

## 怎样知道省下的空间值不值

该模型将维度安排成可取前缀的次序。若自己截去末尾坐标，保留下来的向量长度也可能变，所以计算余弦时要重新求范数。再把同一批真实查询送入两个索引，对照原先在前几名的相关文件是否还在。用户关心的是能否看到负责件数的代码。至于两个索引各省多少内存、查询花多长时间，要在相同语料和机器上分别测量。[如何读发布文中的存储与排序图](/zh-cn/papers/codestral-embed)

<details class="check-question"><summary>256 维的 ubinary 返回 32 个数，能据此说模型只给了 32 维吗？</summary>

每个数装八个坐标的位。要核对的是 32 个字节是否对应请求的 256 个坐标。

</details>

<details class="check-question"><summary>片段前五名全来自同一文件，能交出五份不同文件吗？</summary>

目前只能交出一份。继续取片段并按文件归并，或直接计算每份文件最高的片段分数再排文件。

</details>

<details class="check-question"><summary>把向量缩短一半后，怎样判断这批小票问题还能否找到正确文件？</summary>

冻结问题、代码快照、相关文件标签和排名规则，分别生成两份文件排名，逐题对照召回与命中位置。

</details>
