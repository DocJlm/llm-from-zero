# 旧站题目怎样对应到 Python 作业文件

2026-12-11。[第二版贡献指南的作业部分](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Contribute/contribute_detail/homework.md)明确连向 Vijos 的 P2S 域，并提及迁往 Hydro 的计划。[课表](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md)使用的是 Hydro。两个站各自有题号和作业入口。下列阅读只对应旧站。

## 哪些正文已经看过

[题库](https://vijos.org/d/datawhale_p2s/p)当次列出 13 个编号。另从[作业清单](https://vijos.org/d/datawhale_p2s/homework)进入 2022 年 10 月的 [test](https://vijos.org/d/datawhale_p2s/homework/633ebeabf41362b872fe7dfd) 与 [hw1](https://vijos.org/d/datawhale_p2s/homework/633ede07f41362b872fe7ec7)，两份公开作业页各列一道题。已阅读这 15 个入口的完整题面区，包括可见提示、示例和题面代码。没有根据连续编号猜测缺号的内容。目录只核作业及题目链接，未核站点通用导航、题解、提交历史或评测器内部用例。

[19 个网页与一份附件的收据](../manifests/python-vijos-20261211.json)包含网址、获取时间、原始摘要、题面区规范化文字摘要和附件成员摘要。网页、附件都保存在忽略目录。固定仓库有 CC BY-NC-SA 4.0 许可文件，未据此推断外部题站与附件适用相同许可。以下只留阅读观察、对应位置和实验结果。

| 题面入口 | 读到的要求和容易踩错的地方 |
| --- | --- |
| [test 的 P1001](https://vijos.org/d/datawhale_p2s/homework/633ebeabf41362b872fe7dfd/1001) | 两个非负整数各自最多 32767，和可能达到 65534。输入上界不能直接当作和的上界。页面给出多个语言版本，Python 部分要区分旧版读入函数和 Python 3。 |
| [hw1 的 P1002](https://vijos.org/d/datawhale_p2s/homework/633ede07f41362b872fe7ec7/1002)、[题库 P1002](https://vijos.org/d/datawhale_p2s/p/1002)、[P1005](https://vijos.org/d/datawhale_p2s/p/1005) | 除去标题与作业截止提示，三份距离题的归一化题干相同。坐标允许小数，返回值要是浮点数。保留三条路径，按一份题干记。 |
| [P1004](https://vijos.org/d/datawhale_p2s/p/1004) | 同样练读两个数求和。英文题面显示没有测试数据，写的内存限制为 1024 KiB，与 P1001 页的 16 MiB 有别。所给 Python 读入语句沿用旧版本。这两页不作完全相同的副本。 |
| [P1006](https://vijos.org/d/datawhale_p2s/p/1006) | 接触也计相交。作业文件按圆心距不大于半径和判定，包含一个圆盘完全包住另一圆盘的情形。若学生理解为仅问两条圆周是否有公共点，同心异半径就是区分两种理解的反例。 |
| [P1007](https://vijos.org/d/datawhale_p2s/p/1007) | 两端不保证有序。先找真正的上下界，再看数落在区间哪里。末例特意把边界顺序反过来。 |
| [P1008](https://vijos.org/d/datawhale_p2s/p/1008) | 每盒最多 12 个，求最少盒数。空输入和刚好多装一个是两条不同的边界。整数商余和先做浮点除法再上取整的两份实现，放大输入后会分叉。 |
| [P1009](https://vijos.org/d/datawhale_p2s/p/1009) | 行列都从零数，题面要求非法输入返回空值，特别点明浮点数和字符串。只查负数、列号过大还不够。用组合数作整数参考也能排查中间浮点除法带来的偏差。 |
| [P1010](https://vijos.org/d/datawhale_p2s/p/1010) | 从右数，个位编号零，超出最高位读零。负数也读绝对值的数位，要先处理符号。 |
| [P1011](https://vijos.org/d/datawhale_p2s/p/1011) | 改数位可以向更高位扩展。仓库里的负数检查还能发现用正数拼出新数后忘了还原负号的问题。 |
| [P1012](https://vijos.org/d/datawhale_p2s/p/1012) | 到两个奇数等距时取数轴上较小者，负偶数的相邻答案很能检验理解。输出还要是整数。只检查类型可能把错误答案也放过。 |
| [P1013](https://vijos.org/d/datawhale_p2s/p/1013) | 完整的排数决定总数，零排也有定义。题面没有把边长限制为常见的五排。 |
| [P1014](https://vijos.org/d/datawhale_p2s/p/1014) | 反过来求容纳给定数量所需的最少排数。最后一排只用了一个位置也要算。整数三角数刚过界时，浮点求根会把这个差别抹掉。 |
| [P1015](https://vijos.org/d/datawhale_p2s/p/1015) | 中间插三个点就有四个区间。三路颜色各自插值并按题设舍入，再按十进制三位一组打包。中间通道的前导零不能丢。越界下标另行处理。 |

[第一个作业页指向的测试数据](https://cdn.vijos.org/fs/9c415d027061901c8a01710dba784c95d75da0cb)是 5,194 字节的 ZIP。逐件查看 30 个文件，按 GB18030 解读文字，逐行对回样例和配置文件列出的十对输入输出。用整数加法重新核算 11 对，全部吻合。附件的提示只给 Pascal 和 C++ 两段，网页的示例更多。没有执行示例或提交到站点。

## 题面与仓库实现能否互证

又读了固定提交的 [homework/hw1.py](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/homework/hw1.py) 全文件。函数名能逐项对上 P1005 至 P1015。文件还包括几个同名的前后实现、一份可选骰子题、若干断言和入口。骰子题另有缺少定义的辅助函数，未把它配给旧站的任一题号。

[核查程序](python-vijos-20261211.py)只对上述散列的文件取函数定义，提供 `math`、`decimal` 两个标准库模块。不执行入口和外部课程检查器。先运行原 `testAll`，再对这十一组里的每条断言分别求值。[实际记录](python-vijos-20261211.json)包含定义行号、失败的断言位置和补测输入。

- 原测试函数默认启用八组，合计 55 条断言全部通过。另三组被注释，分别是换数位、最近奇数和颜色插值，函数体均固定返回 42。单独检查这三组，失败数分别为 6/6、8/10、12/12。最近奇数有两条只问返回值是不是整数，42 正好能通过。若只跑默认的八组，既看不到这两条检查的局限，也看不到三个未完成函数。
- 同名定义按文件顺序生效，装盒的后一版先做浮点除法。在 `12 × 2⁵³ + 1` 个物件上少算一盒。另一道反求排数的题，装满 `2²⁸` 排后再添一个，后一排被浮点求根忽略。两项都是为检验数值边界构造的大整数，没有证据说明评测站曾用这些输入。
- 组合数题用字符串行号和 `3.0` 试算都抛出了 `TypeError`。计第 60 行第 30 列，结果与精确整数相同。只把行号换成 61，返回值比整数参考小 16。输入校验、整数计算精度两处要分别处理。

这些结果支撑教材的断言设计与数字表示复审。2023 年课表的[六组 Hydro 题和调试文章](foundations-external-access.md)仍没有正文，不能用这批更早的练习抵消。
