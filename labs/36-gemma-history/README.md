# Lab36：Gemma历史中的小张量计算

原创CPU算术实验，连接Gemma1/2/3的几个可复算设计：GQA、RoPE、softcap与mask顺序、支路RMSNorm、GeGLU、教师交叉熵与一次学生更新、视觉空间池化、条件KV存储量。不是Gemma权重运行或完整训练复现。

## 运行

在仓库根目录，使用Python 3.12和PyTorch 2.8.0（保存结果实际为2.8.0+cpu）：

```bash
python labs/36-gemma-history/check_examples.py
python labs/36-gemma-history/run_lab.py --out runs/gemma36-first
```

没有PyTorch时，在你选定的新虚拟环境中安装：

```bash
python -m pip install -r labs/36-gemma-history/requirements.txt
```

程序显式创建CPU float64张量，不调用GPU。输出目录必须不存在；省略`--out`则打印JSON。已有结果不会覆盖。命令不下载权重、不调用API、不导入上游模型实现。

## 输入与结果

- Q为4头×4位置×4通道，K/V为2头×4位置×4通道。输入在`run_lab.inputs()`中由明确整数构造。
- 教师概率`[.55,.25,.15,.05]`；学生logits`[0,.2,-.1,.3]`；学习率`.4`；做一次真实梯度更新。
- 8×8×2视觉特征明确给定为`8*r+c`和`100+8*r+c`，只代表编码后的特征，不是图片或视觉主干输出测量。
- 资源估算选Gemma3-4B的34层、4KV头、头宽256。128K为明确预算设置，历史4B代码默认8192。两种缓存公式分别假定全长分配和局部层真正紧凑存储。
- `results/reference-cpu/results.json`保存完整实际输出、运行版本和核心代码SHA。教学softcap=2、RoPE基数=100，不冒用真实模型的50或10000/1000000。

28项检查包括独立Python标量注意力、相对旋转恒等式、未来干预、错误顺序反例、GeGLU手算、CE/KL标量对照、有限差分、硬标签梯度的枚举期望、真实参数更新、二维池化坐标求和及逐层缓存求和。自动求导只用于学生与函数导数，不训练完整模型。

`sources.json`给固定报告和代码版本。所有读者代码为原创缩小实验，未复制官方模型源实现。PyTorch代码许可与模型权重条款是不同对象；本实验不分发上游权重、分词器、图片或训练语料。
