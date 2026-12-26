# 课件里保存了一次运行，为什么还要试一次 10

2026-12-27。接续[六章笔记的阅读范围](p2s-expressions-20261227.md)。查看第四章笔记的两条明确图片链接，对回[固定版 Notebook](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/slides/chapter_4-Conditionals.ipynb)从零编号的第 22、30 格。另核第 4 格的两幅原图。

## 先沿着四张图走一次

- 第 4 格左边的[单分支图](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/resources/slides/chap4/if-condition.jpg)先判条件。假分支在右边绕过唯一的语句框，随后回到同一路径。图下方有 runoob.com 标记。
- 同格右边的[彩色代码图](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/resources/slides/chap4/python-if.webp)用绿色表示整个缩进块，用红线从右侧绕行，两支都回到后续语句。第 6 格无条件打印最后一个字母，只有中间两个字母受条件控制。
- 第 22 格的[双分支图](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/resources/slides/chap4/if_else_flow_chart.png)右下角有 16。图中先打招呼，再判断是否小于 10，根据真假各打印一条不同的消息，最后都打印告别语。
- 第 30 格的[三分支图](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/resources/slides/chap4/if_elif_else_flow_chart.png)左侧是代码，右侧是流程，右下角有 20。第一次判断为假时才会问是否小于或等于 99。10 和 99 都走中间分支，到 100 才走最右侧。第 31 格用另外一组数字和字母举例，不能当作这张图的等价程序。

## 第 21 格究竟运行了哪条路径

紧邻双分支图的第 21 格只写了小于 10 的分支，没有 else。保存输出中输入是 9，确实经过了这一支。只拿这份输出与图对照，很难注意到右侧少了一句。[学员笔记](https://pickle-diamond-3e3.notion.site/CHAPTER-4-Conditionals-4678b6e8759849d1b388959a7cb8404d)返回内容的第 116 至 118 行则包含两侧消息。

| 输入 | 课件第 21 格的打印行数 | 笔记程序的打印行数 | 第 22 格的路径 | 第 30 格的路径 |
| ---: | ---: | ---: | --- | --- |
| 9 | 3 | 3 | 左 | 左 |
| 10 | 2 | 3 | 右 | 中 |
| 99 | 2 | 3 | 右 | 中 |
| 100 | 2 | 3 | 右 | 右 |

这里不计输入提示或用户键入的值。[核对程序](p2s-branches-20261227.py)读取语法树中的比较与常量打印语句，另按看图记录走两种分支。只有 9 对应 Notebook 中实际留存的输出。其他三行是路径推演，没有执行上游程序。对照本书[条件与循环](../../docs/zh-cn/course/02-computer-python/variables-branches-loops.md)时，至少找一个恰好等于目标、一个低于目标的输入，再核对两支汇合后是否都按约定更新记录。

## 取材界限

笔记两条 Markdown 图片地址的分支名是 main。只用路径定位，不凭可变网址认定访问当天或写笔记时显示的版本。本次用 GitHub 的固定提交读取四个文件，核过字节长度、Git 对象及 SHA-256，见[回执](../manifests/p2s-branches-20261227.json)。保留课件目录中的原来源说明。仓库来源、图中标记与再分发授权分开看，本书不复制这些图。笔记中另两个无地址的图片占位仍不能确认身份，未把同一主题的第 4 格两图算作对应原件。
