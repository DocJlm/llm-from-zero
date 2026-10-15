# Lab101：图片放大了，细节一定回来吗

从[合同](./CONTRACT.md)看三条路线：同一整图缩放器的固定/较高像素预算，以及InternVL历史分块。原始图卡、坐标输入、条纹和47个算例已先于实现冻结；独立参考检查28项通过。完整CPU首次运行47例全部通过，包含18项预期拒绝及30项固定上游对照。

![两张图卡的小字在不同处理路线中的实际像素](../../research/resolution-lab-supplement-v1/detail-comparison.png)

这里将各路线小字窗口按相同的6倍NEAREST放大以看清像素，横向尺寸不同是处理后像素数量不同。原图与本例局部图块的字形保留完整；低预算版本只剩几行灰色像素。这个观察不代表模型已经正确识字。

只安装`requirements.txt`即可运行不需要Transformers的31个几何/重排/位置算例：

```powershell
python run.py --suite geometry --output results/my-geometry
```

完整47例中的多图入口必须调用固定的真实分词器。准备本地Qwen2-VL-2B-Instruct小文件，并安装CPU Torch2.9.1、Torchvision0.24.1、Transformers4.57.3、tokenizers0.22.1、jinja2 3.1.6后运行：

```powershell
python run.py --output results/my-full --model-files D:\path\to\fixed-qwen2-vl-metadata
```

该目录必须匹配[固定清单](../../research/manifests/multimodal-resolution-qwen2-vl-code-v1.json)的11个文件；包含分词器和权重分片索引，不包含权重分片。默认查找本项目`.references/multimodal-resolution/qwen2-vl-code-v1/model`。程序始终离线；缺文件时会明确失败，不自行联网下载。

制作环境已经有两模型的固定源码快照，可追加`--verify-upstream`比较真实smart_resize、图像预处理、M-RoPE、InternVL裁剪像素与v1/v2重排：

```powershell
python run.py --output results/my-verified --verify-upstream
python run.py --suite geometry --case Q04 --output results/my-one-case
```

现有输出拒绝覆盖，部分算例不会声称完整矩阵通过。结果中的原生尺寸PNG保存不同预算和全部局部图/缩略图；comparison.png为方便查看而再次缩放，不能代替实验输入。

已保存的实际检查：

- [独立参考28项](../../research/resolution-reference-checks-v1.json)：在待测实现创建前，用Fraction和独立坐标/显式数值检查。
- [完整47例及30项上游对照](./results/development-v1/report.json)：真实处理器、模板/三轴位置、官方分块像素和空间重排；10张原生路线视图另见views目录。
- [D01子集](./results/subset-v1/report.json)：在不加载Transformer处理器的入口运行，`full_matrix=false`。
- [12项补充检查](../../research/resolution-lab-supplement-v1/report.json)：四份图卡缩放结果与真实处理器逐值一致；双图输入实际为150/524token；故意破坏四种处理器输出均被拒绝；现有输出与未知case的CLI拒绝检查通过。保留完整上下文、错误消息和八份细节裁剪。

本Lab没有预训练模型回答、OCR分数、训练日志或GPU成本。[来源](./SOURCES.md)与[输入定义](./cards.json)可直接检查。完整模型资源协议与1605正文/交互继续制作。
