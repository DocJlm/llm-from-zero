# 从卡片原图复查 SmolVLM 的八次生成

每张原图是 200×100 像素。四个编号依次对应三张卡、只留左上卡、把左下卡移到右下、空桌面。images 中四份 case-N.png 是实际输入的 RGB 图，另有十六个 512×512 的视图。global-0 表示单视图设置；tiles-0、1、2 依次是另一设置的左块、右块、全景。这些图由处理器的实际像素张量按发布配置反归一化后复原得到。pixels.json 保留每张图的尺寸与 RGB 内容散列。

解压后在含 labs、research 的包根目录运行：

~~~bash
python -m pip install Pillow
python -B labs/195-smolvlm-views/inspect_views.py
~~~

这条命令核验四幅原图的连通区域、两种设置的视觉占位符、连接器形状、八行记录与二十幅 PNG。原始输入和停止 token、问题、配置与答案在 research/reading 中。卡片、原始运行、读者程序为本书原创，项目许可与第三方说明在包根目录。

## 用相同检查点重新生成

已有符合清单的本地模型目录时，可复用其文件。否则可从[固定模型仓库](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3)取得 research/manifests/part16-smolvlm-256m-instruct.json 列出的文件，按原文件名保存在同一个目录。该固定权重受模型卡标注的 Apache 2.0 许可约束。权重文件中的张量载荷为 512,969,856 字节，程序还需要装载 FP32 参数、处理视图和缓存。完整环境需 CPU 版 PyTorch 2.9.1、Transformers 4.57.3、NumPy、Pillow 与模型加载依赖。参考运行使用慢速图像处理器、SDPA、两个 CPU 线程。

从包根执行如下命令，把 MODEL_DIR 替换为模型目录，选择尚不存在的输出目录。程序先校验版本和文件散列，再生成八次。它只从指定的本地目录加载模型；模型缺失时会在生成前指出出错文件。

~~~bash
python -B research/reading/smolvlm-cards-20261210.py --model-dir MODEL_DIR --output-dir my-run
python -B labs/195-smolvlm-views/inspect_views.py --run my-run
~~~

新目录保存 answers.json、四张原图和十六个处理后的视图。检查器同时报告新生成的行与包内记录是否完全一致。跨版本或设备比较请分别保存精度、库版本、输入编号、原始续写和停止原因。单卡可固定相同输入和精度后做对照；多卡可按原图分发，每卡各自完成两种设置并按图号汇总。吞吐、峰值和任务正确率需要各自的测量，不能从设备数相乘得到。
