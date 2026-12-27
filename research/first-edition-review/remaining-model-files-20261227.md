# 选定文件的后续核对与分母反例

2026-12-27。从[205 个路径](model-members-20261227.json)中取 48 个两端都有文件、对象号不同的位置。混元 Transformers 的八个文件已有[单独比对和局部运行](model-boundaries-20261227.md)。本次[核对程序](remaining-model-files-20261227.py)读取另外 40 对本身的内容，按两端对象号核对 80 个文件的类型、字节数和摘要。没有下载权重、音频或视频。

[结果表](remaining-model-files-20261227.json)给出 28 对 Python 文件、11 对 Markdown 和一对依赖列表的摘要、改行区间和适用的函数差异。合计 1,448,596 字节。行差异为从 0 开始且不含右端的区间。28 对 Python 文件的整份语法树都有差别。去掉文档字符串后，只有一对完全相同。函数层面沿用[原统计](model-file-changes-20261227.md)，按模块顶层和类中直接声明的函数名分组，重载按出现顺序对齐。430 组语法树相同，25 组形参树不同，72 组有其他编辑，11 组只在后版出现，7 组只在前版出现。文件级变化也可能位于函数以外。没有把这份统计记作通读或全量运行。

## 先问平均的是谁

对照 OLMo-core [前版](https://github.com/allenai/OLMo-core/blob/0589a034f721f13383d4c1a519df9e6880691212/src/olmo_core/nn/cross_entropy_loss.py#L126-L152)和[后版](https://github.com/allenai/OLMo-core/blob/adeccd3654097d6b8541f65fce5de53b68551c95/src/olmo_core/nn/cross_entropy_loss.py#L126-L150)的损失计算。检查了两版第 55 行的局部归约选择和第 131 行起的整体归约。前版局部按指定方式归约，当结果有多项且选择均值时，外层再取均值。后版在启用张量并行且要求均值时，局部先取和，外层用未被忽略的标签总数作分母。两个版本还都有额外的 `div_factor` 分支。

[课文例子](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#three-plus-one)使用 1、3、5、7 四个损失值。[独立复算](loss-partition-20261227.py)构造二分类分数，正确类取零，另一类取 `log(expm1(目标损失))`。代入交叉熵后得到给定损失。用 CPU 双精度对齐同一批有效位置，补位标签设为 -100。三个分组分别求损失和对输入分数的梯度。结果见[实际输出](loss-partition-20261227.json)。

| 有效位置分组 | 各组平均后再平均 | 总和除以有效位置数 | 后者与整批计算的梯度最大绝对差 |
| --- | ---: | ---: | ---: |
| 3 和 1 | 5 | 4 | 0 |
| 2 和 2 | 4 | 4 | 0 |
| 4 和 0 | 空组均值无定义，跳过该算法 | 4 | 0 |

第一行若采用均值再平均，梯度最大绝对差约为 0.24977。空组全部位置对输入分数的梯度为零。以上是单进程构造的数学对照。未执行外部项目、进程通信、真实张量并行、附加损失或训练，不推断任一已发布权重的训练过程有错误。课文的微批例子与此处张量并行的归约边界不同，二者可共用按有效数加权的算术。

## 其余文件的定向观察

- [MSA 后版说明](https://github.com/MiniMax-AI/MSA/blob/3418b9cf6811c501b75efb6a399c42713d65a8f8/README.md)增加 MSA2 的图和比较说明。原 MSA 教学例子不据此更名。M2 的说明改了产品名称，Music3 的说明改了徽章。未使用其中的音频示例。
- [AuK 的命令入口](https://github.com/Tencent-Hunyuan/AuK/blob/752cff85df7406b2c72ab97a5fdfb723fa84704f/src/auk/infer/infer_cli.py)增加逐层卸载选项，模型调用处增加对掩码中是否有补位的判断。检查了这几段差异，没由选项名称推算显存或速度。
- [三维初版的加载入口](https://github.com/Tencent-Hunyuan/Hunyuan3D-1/blob/3a74410c77691a5477dc550bf4e5346369184f7e/mvd/hunyuan3d_mvd_std_pipeline.py)在读取两份条件嵌入时显式指定了 `weights_only`。[2.1 的依赖说明](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/requirements.txt)将 Blender 的依赖限定在可选的格式转换用途。另查 `mesh_utils.py` 与 `textureGenPipeline.py` 的导入和调用位置。打开与输出哪种格式影响需要的组件，不能把纹理生成与转换看作同一步。未进行渲染。
- Hy-MT2 的中英文说明均加上新一代入口。它们不改变旧版实验对象。[MiMo 后版说明](https://github.com/XiaomiMiMo/MiMo/blob/9b04d355b39567c9e2db42ec8b6e3a74c853cc8d/README.md#use-restrictions)增加使用限制一节。两端仓库的 LICENSE 文件对象相同，只看许可文件变化会漏掉这段新增文字。正式分发时分别核对采用的提交、说明、具体发布物与用途。本次没有分发项目原件或对许可关系作法律结论。
- [H3 的去噪调用](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/src/diffusers/modular_pipelines/minimax_h3/denoise.py)新增缓存上下文，另有文本编码参数和设备数据类型处理的差异。Music3 的 `modular_blocks_minimax_music3.py` 这一对去掉文档字符串后语法树相同，其余四对不能照此处理。没有生成媒体，也未用新代码替换旧试验结果。
- 旧 Mixtral 参考入口的目录情况见[目录比对](model-directories-20261227.md)。前版路由方法的实测仅对固定文件和教学输入有效。其余函数差异还应按采用情况逐项回看，特别是 OLMo 残差分支、三维纹理流程和两个 Diffusers 调用链，不能把“文件已对照”作为所有解释已更新的证明。
