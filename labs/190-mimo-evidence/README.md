# Lab190　从 MiMo 的文件头和报告复算三件事

解压后进入含 run.py 的目录，用 Python 3.10 或更高版本运行。程序只读相邻的 facts.json，无需联网或安装依赖。Windows 终端可在 python 后加 -X utf8。

```text
python run.py geometry v25 4096
python run.py geometry pro 4096 --batch 1 --element-bytes 2
python run.py prefix --seed 3
python run.py tables
python check.py
```

1. **缓存。** 两层融合投影的输出行数减去查询段宽度，再除以一个键头与一个值头的宽度之和。用该结果与各层模式算有效数据字节。4096 个位置下两个型号分别为 114.375 和 237.5 MiB。试试 128、129、0、1048576。fraction 的分母保留原头数，仅取消窗口；空序列的比例未定义。批内假设每条序列等长。
2. **固定前缀。** 找到第一轮的 student_tokens 和第二轮的 fixed_prefix。种子 3 时，学生先输出“更正版 18点”，第二轮历史里仍有示范“原版 16点”。teacher_p 给出教师对学生实际选中词的条件概率。“版本”和“时间”各算一个教学符号，概率是手写的。
3. **表格。** 视觉来源占全部输入的位置比例、视觉来源内部计入损失的比例、视觉来源占全体损失的位置比例，按报告表 4 展示数复算。表 6 的后续强化学习数值对应各领域分别训练的检查点，输出的差值单位为百分点。

facts.json 保留两份固定发布件的网址、头部摘要、配置尺寸，以及表 4、表 6 的少数展示值。billion_tokens 的三列依次是总 token 数（十亿）、全体 token 的来源占比（%）、损失 token 数（十亿）。scores 内的 base、sft、domain_rl 是三列报告分数；程序从它们计算增量。缓存没有计入引擎分页、额外前缀、权重、工作区和多卡复制。压缩包只含本项目的讲解、代码、选取的事实和许可说明。[报告 v1](https://arxiv.org/abs/2610.11959v1)
