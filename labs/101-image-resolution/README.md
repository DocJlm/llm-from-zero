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

从[模型实验协议](./REAL_MODEL_PROTOCOL.md)继续：固定Qwen2-VL-2B检查点、三档像素预算、16条请求、历史回放、监督标签、评分、单GPU/多GPU训练与资源测量。输入准备和随机tiny检查可以在CPU运行：

```powershell
python prepare_model_inputs.py --output results/my-model-inputs
python check_tiny_model.py --prepared results/my-model-inputs --output results/my-tiny-model
```

[48份模型输入与24组batch](./results/model-inputs-v1/report.json)的173项检查通过；[随机小模型10项检查](./results/tiny-model-v1/report.json)核了因果loss、merger梯度、左右padding、全局目标分母和一次SGD更新。tiny只有18,088参数，真实ID作一一映射以缩小词表；两个CPU副本的梯度对照不是DDP通信。

新增的两张小字不同图卡裁左半后像素完全相同，为“无法确定”提供了明确见证。原始15份CPU输入保持不变，新模型输入单独冻结。该批输入准备没有生成回答。后续用固定 2B 权重在 CPU BF16 下完成低预算 T01、T02 的贪心生成，两题都多抄了字段标签。48 份输入均可复核；完整三档生成、GPU 训练与分布式实验保留执行设计。已配套[1605正文与七组交互](https://github.com/DocJlm/llm-from-zero/blob/main/docs/zh-cn/course/16-multimodal/image-resolution-and-documents.md)，包含六组练习及完整解答。

[文档区域扩展](./document-inputs-v1/spec.json)新增两页原创表格，把转录和字段归属分开，并保存局部图/缩略图/千分坐标回到原图的映射。12例已通过，坐标是作者给定的算例，没有调用OCR模型：

```powershell
python check_document_mapping.py --output results/my-document-mapping
```

坐标逆映射恢复位置，不能恢复缩放前的像素。原始冻结输入保持不变，文档扩展有自己的freeze及[实际结果](./results/document-mapping-v1/report.json)。
