# Lab98：从像素块到视觉序列

当前状态：原创材料、参数与63条路线的预期已冻结；NumPy处理器尚未实现。43条预期成功、20条预期拒绝，不代表63条实验已通过。

这里从完整公开的4×6、5×7数值图开始，追踪分块顺序、共享投影、CLS与位置表、两层小编码器以及有效块池化。权重是作者给定的演算参数，没有训练来源；三个输出分数没有物体类别含义。

- `CONTRACT.md`：数值、边界、掩码及位置合同。
- `SOURCES.md`：实际采用的一手材料和读取范围。
- `fixtures/`与`sources.json`：输入JSON及身份，包括明确的坏输入。
- `config.json`、`weights.json`、`positions.json`、`cases.json`：完整参数和运行路线。
- `expectations.json`、`spatial-expectations.json`：实现前的数值与坐标答案。
- `input-origin.json`：声明时的来源和状态；不是未来运行报告。
- `input-freeze.json`：27个冻结文件及作者脚本身份；本README可随实现进度更新。

标准库参考已经计算这些预期，并做字面/闭式和关系自检；这与后续NumPy处理器的实际运行分开。采用论文与源码仅为机制核查，没有下载模型权重、运行JAX/Flax、调用模型API或使用GPU。后续命令入口与真实结果将在实现完成后补入本README。
