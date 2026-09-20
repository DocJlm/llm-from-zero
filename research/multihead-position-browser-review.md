# 多头注意力、位置信息与Lab27局部验收

2026-09-20，root。603、604移入docs/zh-cn/course/06-transformer的multi-head.md、positional-information.md。与GPT-oss三页共同新增五篇，累计82篇正文和7导航；此数字不代表全书完成。

## 内容与代码

root全文审读两稿及12题解答、Lab27主程序/26项检查/README、作者来源记录与交接。保留固定总宽度下4C²参数的条件、每头独立softmax与输出投影的职责；位置实验区分无mask整体等变、一层因果末查询不变、内容与位置槽分别重排。正弦纯位置点积的性质不推广到内容加位置后的完整分数，不把函数能接受大位置ID写成长上下文效果。

一手来源实际阅读由协作者完成：Attention v7物理3–6、8–9页，RoFormer v1物理1–5页，nanoGPT固定提交29–204行；全部原文件整体仍为partial。root审读其笔记，不冒记自己的全文通读。作者冻结manifest和reading记录保持原始范围。

26项标准库CPU检查通过；两段正文Python独立执行通过，集成后snippet检查器改为docs路径并再次运行。正式算术报告未改。

新写research/verify-multihead-position.py，以PyTorch2.8 CPU float64的nn.MultiheadAttention独立对照18组宽度、头数、长度及因果条件：输出最大误差4.44e−15，并逐头比较完整权重矩阵。重算作者固定报告、可学习位置槽重排案例；自动求导检查未来输入对首行的导数，causal为0，unmasked最大绝对值0.8238015。9组复数旋转对照正弦加角关系，另以PyTorch softmax复算相对bias的170/7。结果reading/multihead-position-root-validation.json。不含训练、GPU、真实模型任务评测。

Lab主程序SHA256为6693f68aa9f699768585d9f5d6f6488924f861e6b995cf13bb34656255f485bb。作者freeze.json保留交接前路径/SHA；当前两章与其相比只改变手机公式断行。

## 浏览器操作

- 初次集成82篇构建18.89秒，两页390×844均无整页横向溢出、无KaTeX错误；603三组QKV共行、604四维正弦向量各有一条公式过宽，分别改成对齐断行。
- 两页12题实际逐个滚入视口点击，DOM确认各6个open；603文末相关入口实际点击进入604，URL确认。
- 最终82篇+7导航构建19.10秒；新端口4193启动后先打开首页验证。603的78处、604的71处数学均无错误及内容溢出。
- Ctrl+K搜索“四维位置向量怎样算”，唯一结果实际点击进入正确604小节，URL和可见位置确认。
- 手机实际查表和正弦示例表格可读，表格clientWidth/scrollWidth均342，无横滚需要。桌面1440×1000读代码与加角公式；390×844深色显示单位圆、弧度基础，文字与公式可读。
- 最终console/errors为空。27项JS检查通过；这轮没有改交互代码。

已逐张查看research/qa中的multihead-mobile.png、position-mobile.png、multihead-formula-mobile-final.png、position-sinusoidal-mobile-final.png、position-desktop.png、position-dark-mobile.png。前两张是未分行前页顶，最终数学证据以formula/sinusoidal两图为准。

预览4192、4193和浏览器关闭。全站构建保留既有chunk提示，未把本批局部验收写成完整首版验收；未公开仓库或站点。完整block与更后章节继续制作。
