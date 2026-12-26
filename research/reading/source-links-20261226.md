# 作业页返回了内容，为什么仍然找不到题目

2026-12-26。复查两类原件。一类要区分 Datawhale 保存的版本和课堂上链接的文件，另一类要区分访问结果和实际响应内容。[程序](source-links-20261226.py)只读保留的文件与提交记录，不执行上游代码。[核对结果](../manifests/source-links-20261226.json)记了路径、编号、页码和响应类型。本次两次输出相同，新增教程通读数为零。

## 说明文件删掉以前有没有留下入口

[LeeDL 第十份作业](https://github.com/datawhalechina/leedl-tutorial/tree/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW10_AdversarialAttack)的固定目录只有一份讲义和一份 Notebook。沿 Notebook 的路径查到固定版本为止的提交，再查默认分支上整个目录的历史。后一次多出一条创建说明和一条删除说明的记录。逐个对父提交，三次操作连续。

| 2023 年 5 月 10 日，UTC | 当时变更的文件 | 实际核到的内容 |
| --- | --- | --- |
| [18:35:58](https://github.com/datawhalechina/leedl-tutorial/commit/9582595094228312bd85f80d4e63897e084581af) | 新建说明 | readme.md 只有一个字节，与单个换行的 Git 对象一致。此时递归目录有 48 项，没有下一次添加的两个内容标识。 |
| [18:36:21](https://github.com/datawhalechina/leedl-tutorial/commit/baf385f34b42fa8d5db025f572a0a35ebd905896) | 上传两份作业文件 | 首次加入的两个 Git 文件标识都与固定版本相同。另按版本表逐文件核对大小和 SHA-256。 |
| [18:41:44](https://github.com/datawhalechina/leedl-tutorial/commit/533065dd1edc48ce1310a49ce38123fe9c6a317f) | 删除说明 | 删除的仍是单个换行。说明中没有额外的课堂地址。 |

固定 Notebook 共 19 个代码单元、15 个文字单元，从零编号的 32 和 33 为空。文件顶层的元数据只有内核和语言两项。逐格查源码也没有指向 Colab Drive 的地址。单元内容阅读另见[前次对读](leedl-vision-20261213.md)，此次不重记。

[课程版 PDF](https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/Machine%20Learning%20HW10%20Adversarial%20Attack.pdf#page=23)与固定版共两份，文件字节不同。逐页提取链接，两份都仅在第 23 页指向[同一个课堂 Notebook](https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO?usp=sharing)。此前该文件请求返回 404。可以证明本地保留了仓库上传的版本，不能证明上传前课堂原件是什么状态，也不能由此排除其他位置存在原件。

## 六个地址对应同一页提示

从[固定课表第 7–12 行](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md#L7-L12)取出六个入口，逐个对齐留存的两轮记录。用完整地址对照，不能只按结果去重。

- 9 月 19 日的清单为六次 HTTP 403，每项记了 302 字节。本机保留的六个文件实际各有 309 字节。每个都有七个回车换行。只在内存里把每对 CRLF 换成一个 LF，六份各自的长度和摘要都与清单一致，而且这六份提示的内容完全相同。这个比较没有改写原始文件，也不能推断是哪个程序改了换行。
- 12 月 10 日 UTC 的六项访问记录都写了 HTTP 200。逐一核标题，六项均为 Cerberus Challenge，页面要求验证。不能用这六个成功响应代替六份作业，也没有把后一次的标题记录说成完整留存了题面。
- [第 30 行的调试材料](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md#L30)在第一轮留下 HTTP 521，2233 字节，保存文件本身就符合清单。没有把[讲者另存的讲义](p2s-talk2-20261213.md)或[学员的六张图](p2s-debug-images-20261211.md)当成原页的同版证明。

这两轮历史文件可以逐项复核。12 月 26 日早先不完整的屏幕输出仍按[原记录](foundations-external-access.md)保留。本轮没有重试受限作业、注册账号、加入课程或上传作业。响应页和 GitHub 原始响应只留在忽略目录中，不随书分发。
