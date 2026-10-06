# Lab97数组与PNG采用段阅读

2026-10-06，root。采集清单为`research/manifests/multimodal-image-input-array-png-v1.json`。上游固定HTML和抽取文本保留在`.references/multimodal-image-input/array-png-v1/`，不上Git。

实际全文读NumPy2.3文档的asarray 121行、transpose 84行、ascontiguousarray 78行、ndarray.astype 76行，共359行，含参数、返回、注记和全部示例；不是NumPy实现源码全文。实际读Pillow12.3.0 Image file formats的PNG/APNG连续870–1113行共244行；其它格式未读。另补读此前Image页frombytes条目301–332行32行，未执行其余页接口。采集/定位不算阅读，具体工具证据为449077、d11733、510f29。

观察与采用：

- asarray可能复用已有数组，copy=False不等于“总能无复制成功”；dtype或布局不合要求时可能需要复制甚至拒绝。Lab97先记图像样本，另产生float32处理数组，不靠共享视图偷偷改原输入。
- transpose给出的axes表示新轴对应哪条旧轴。HWC→CHW需要(2,0,1)，默认反转轴得到的是CWH；reshape成相同shape也不代表元素落在同一通道。应同时核轴名、完整数值和非方形尺寸。
- transpose尽可能返回view，所以shape变化不自动证明连续内存已经重新排列。ascontiguousarray在需要时产生C布局，在本来满足条件时可以返回同一对象。实验会分别记录中间strides与最终C_CONTIGUOUS/nbytes，而不是画一张换轴示意图就说完成了复制。
- astype默认casting为unsafe，这是转换策略，不是输入有效性验证。本实验先限定8位颜色/float32路线，不把16位或浮点转uint8当作万能读取修复。类型转换与除255、减mean、除std是不同步骤。
- PNG的EXIF在load之前不保证出现在info；调色板透明度可为索引或一组alpha字节。源检查必须保留模式/调色板/透明度，不能只存np.asarray后的编号。tEXt/iTXt等说明可改变文件字节而不改变像素。
- PNG保存默认一帧；APNG的default_image会改变n_frames含义。本实验材料明确两帧、无独立默认图，运行合同拒绝多帧，不只取seek(0)冒称读完整个文件。文档的disposal/blend语义实际读过，但没有宣称实现了动画处理器。
- frombytes接收的是解包像素缓冲，不是PNG压缩文件。素材编码器使用它把作者给定的通道字节变成图像再写PNG；实际输入读取仍应open/load，不能把二者混淆。

本轮另建立独立`.venv-image-input`：Pillow12.3.0、NumPy2.3.5、CPython3.13.7，官方具体wheel SHA与pip-report一致。安装器捕获pip文本时发生本地编码/UTF-8不一致，两个文本流丢失并保留null；不能称完整pip原日志已保存。包安装exit0、pip报告和最终版本探针已核，限制见`research/image-input-environment-v1/verification.json`；修正了未来helper捕获方式，没有重复安装以覆盖原记录。

24份原创材料已经编码，并作文件身份、mode/size/原始样本、EXIF、P透明索引及APNG两帧的素材核对，全部符合声明。它只证明输入素材正确，不证明44条预处理路线通过；没有调用exif_transpose/convert/resize或归一化。Lab97预处理器此时仍不存在，预期表未从素材检查结果读取或回填。

新增唯一Datawhale全文0；真实模型/真实tokenizer/GPU调用0。原始输入的PNG编码与CPU解码是确实执行过的素材工作，与未运行的预处理实验分开记。
