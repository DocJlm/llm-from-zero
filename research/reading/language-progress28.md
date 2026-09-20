# 第28批：RLVR、规模规律与GPU英文对照

新增3篇完整英文正文：78460+72494+116402=267356字符。文字、公式、表格及内嵌教学伪代码全部按连续范围读完；远程图仅图注与URL，未核图像/所引外文论文，代码未执行。台账 language-batch28a/b/c.jsonl。

累计1549个唯一ledger路径：903 full_text_read、375 duplicate、270 non_tutorial、1 partial。DIY尚4篇英文（GPU编程、分布式、推理、LeCun）与4PDF（assignment1、systems中英、alignment README），另base PDF partial，共9项文字/PDF待续。机械manifest不含部分已记配套路径，计数口径继续分开。

核心发现：
- RLVR的REINFORCE式把多个reward-to-go再相加；nano-aha实际无old ratio/clip不能直接叫GRPO-clip；entropy mask与指标重复归一需改。
- 规模规律d维直方图回归指数错误；一般L(N,D)推L(C,M)隐含alpha=beta；重复token变量首遍计数不清。
- A100层级数量和乘法有错；2TB/s参数吞吐小算10倍；65B BF16放80GB不成立。
- FlashAttention在线O递推归一位置不清；V1/V2 loop order与split-KV/sliced-Q混淆，V3伪代码缺同步/重标定。不能用这些伪代码做课程实现。
- 硬件商业数据/价钱/全栈开源/无缝移植等缺原始规格与测试条件，只记为需查来源，不作资源结论。

接续：补GPU编程和分布式英文、剩PDF，随后base长PDF及媒体/外链真实缺口。没有网站修改、发布或云计算费用。
