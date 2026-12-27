# 一次迭代里调用了谁

2026-12-27。把[前次逐文件比对](remaining-model-files-20261227.json)里的三组改动对回课文。[复核程序](model-calls-20261227.py)按 Git 文件对象号取两端文本，再对照逐文件 SHA-256。在内存中分析 16 对文件，其中 15 对是 Python。没有导入上游实现或取得模型权重，未生成音频和视频。只核与说明相关的配置、函数和调用，未将整批文件登记为通读。

## 杯把内侧的一个点

- 对照 [82920d64](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/82920d643c0dc2f7bfd7255f45f62d386edfe60c/hy3dpaint/DifferentiableRenderer/mesh_utils.py#L17) 与 [cb8965df](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/hy3dpaint/DifferentiableRenderer/mesh_utils.py#L199-L209) 的 Blender 导入。后版把 `bpy` 从通用依赖表移出，调用时才检查。后版[绘制入口](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/hy3dpaint/textureGenPipeline.py#L73-L109)在初始化中先查网格补绘和默认 cr 光栅化组件。选择 OBJ 不能免除这些组件。GLB 路径在生成前检查 `bpy`，转换函数也在 try 之前取得模块。缺组件提前失败与导出期间捕获异常后返回 False 要分开看。
- [后版合并逻辑](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/hy3dpaint/DifferentiableRenderer/MeshRender.py#L1382-L1402)跳过零覆盖视角，最终无有效像素则报错。两版重复比例判据都是严格大于 0.99。课文中两个新增点例子各用一个独立集合复算。该阈值的分母是当前视图贡献的位置数。旧 `pipeline_utils.py` 在每次追加投影后用已有列表重新调用合并。新版由渲染器迭代处理每份投影。没有据此推算加速倍数。
- 两版把内部 MR 的前两个通道按金属度、粗糙度拆开。独立合并函数前版用数组赋值，后版用图像通道合并。主流程则调用 Blender 转换，并且返回 OBJ 的路径。课文小实验使用本书 Lab154 的 glTF 导出器，实际产物和边界见[算例](channels-and-steps-20261227.json)。

## H3 的输出与 Music3 的窗口

Diffusers 从 [d035dcd7](https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3) 到 [0fe91f03](https://github.com/huggingface/diffusers/tree/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_h3) 的两端固定版本。按函数体、参数及返回注解的区别复查，另记设备上的位置编码类型调整。H3 编码入口由内部模型加手动钩子变成顶层调用，限制词表输出长度，仍取指定层隐藏状态。去噪的一次主干调用联合返回两份预测，下一块分别更新视频和声音。后版增加缓存上下文，未测实际复用或设备性能。

最初的检查依赖语法树转回文本时是否带一对括号，失败后改为检查赋值节点中完整的两个返回目标及顺序。程序另核两次更新都跳过条件行。[机器结果](model-calls-20261227.json)记录两版的行号、各文件去掉函数注解和文档字符串后的语法树摘要。该比较没有消除普通字符串、参数默认值和装饰器，也不判定注解的运行时影响。

[Music3 模块](https://github.com/huggingface/diffusers/tree/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_music3)这五对文件在上述处理后语法树相同。按 200 帧窗、100 帧步长复核 1 到 7,500 的全部输入长度。另把保存区间从长度 0 到 4,096 逐个对照分段公式。短于 344 的练习是独立整数反例，没有声称它会在通常长窗的中间出现。循环每步的预测次数取决于引导器实际交回几份输入。波形裁切的 86 和 258 与传递前窗状态的 172 各自计量。以上仅检查程序调用和算术，没有合成或播放作品。
