# Lab97采用来源与原创范围

输入网格、编号、RGBA/调色板、案例表、几何手算和预期是本项目原创教学材料。素材编码器使用Pillow写PNG，不把库输出的预处理结果当作预期。上游实现不复制为本实验的运行模块。

- [Pillow12.3.0 Concepts](https://pillow.readthedocs.io/en/stable/handbook/concepts.html)：285行抽取正文全文，mode/bands、宽高/坐标、palette/alpha/方向与滤镜。不是整套库全文。
- [File handling](https://pillow.readthedocs.io/en/stable/reference/open_files.html)：101行全文，识别、load、文件生命周期及多帧区别。
- [Image API](https://pillow.readthedocs.io/en/stable/reference/Image.html)：只读采用的open、合成、创建/数组、转换/裁剪/resize、字节/转置/verify/load/close等选段。
- [ImageOps及其源码](https://pillow.readthedocs.io/en/stable/_modules/PIL/ImageOps.html)：接口仅EXIF及几何段；源码contain/cover/pad、fit、exif_transpose共273行。fit(1,0)文档角落标签与实现不一致，采用源码的右/上含义；不声称已读C采样内核。
- [PNG与APNG](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#png)：固定页PNG/APNG节870–1113行，包括EXIF须load后读取、transparency、保存选项及单/多帧语义。未读该页其余格式。
- NumPy2.3的[asarray](https://numpy.org/doc/2.3/reference/generated/numpy.asarray.html)、[transpose](https://numpy.org/doc/2.3/reference/generated/numpy.transpose.html)、[ascontiguousarray](https://numpy.org/doc/2.3/reference/generated/numpy.ascontiguousarray.html)、[astype](https://numpy.org/doc/2.3/reference/generated/numpy.ndarray.astype.html)：四个API抽取正文共359行全文；轴置换、copy/dtype及C连续性，不是NumPy源码通读。安装固定2.3.5。

上游快照只在忽略的`.references/multimodal-image-input/`，文件清单在`research/manifests/multimodal-image-input-primary-v1.json`、`multimodal-imageops-source-v1.json`、`multimodal-image-input-array-png-v1.json`。实际阅读观察在research/reading，采集与阅读分别记。

Pillow采用PyPI声明MIT-CMU许可，NumPy使用其发行包许可；本项目不转贴其整份文档/源码，也不把图片素材或模型权重混入代码分发。环境安装使用官方PyPI元数据固定的CPython3.13 Windows x64 wheel SHA。未调用模型/真实tokenizer，没有真实模型准确率或GPU资源实测。
