# Lab98：从像素块到视觉序列

固定 ViT 权重已在 CPU 上对两张原创图分别完成三种分辨率的前向，并实际检查 CLS、分类分数、注意力行和与单块置零的差异。读者包内的实测数组与检查记录位于 `research/first-edition-review/part16-vision-record/vit`。下文的早期运行记录按当时的范围保留。

当前状态：NumPy实现已完成，63条路线的作者检查通过，其中43条产生数值结果、20条按声明拒绝。独立审阅尚待，不能据此称全书已经验收。

这里从完整公开的4×6、5×7数值图开始，追踪分块顺序、共享投影、CLS与位置表、两层小编码器以及有效块池化。权重是作者给定的演算参数，没有训练来源；三个输出分数没有物体类别含义。

想把同一条路径接到预训练ViT，可继续读[真实模型实验协议](./REAL_MODEL_PROTOCOL.md)：固定权重与处理器、CPU表示检查、单GPU数值/资源对照，以及多GPU推理分片和DDP训练设计。该扩展不会随本实验自动下载或运行。

- `CONTRACT.md`：数值、边界、掩码及位置合同。
- `SOURCES.md`：实际采用的一手材料和读取范围。
- `fixtures/`与`sources.json`：输入JSON及身份，包括明确的坏输入。
- `config.json`、`weights.json`、`positions.json`、`cases.json`：完整参数和运行路线。
- `expectations.json`、`spatial-expectations.json`：实现前的数值与坐标答案。
- `input-origin.json`：声明时的来源和状态；不是未来运行报告。
- `input-freeze.json`：27个冻结文件及作者脚本身份；本README可随实现进度更新。

标准库参考在NumPy处理器编写前计算预期，并做字面/闭式和关系自检；原始输入冻结后已私有备份，再实现处理器。没有下载模型权重、运行JAX/Flax、调用模型API或使用GPU。

## 运行

从仓库根目录，使用含NumPy2.3.5的Python环境。可复用Lab97的环境；也可根据requirements准备隔离环境，Windows CPython3.13另有精确wheel哈希锁文件。

```powershell
python -X utf8 -B labs/98-visual-sequence/run.py --output labs/98-visual-sequence/results/my-run
```

`my-run`必须不存在，旧结果不会被覆盖。可加`--case E02 --case E04`做限定对照；报告会显示full_matrix=false，部分成组检查也不会执行，不等同于完整63条路线。

## 看什么结果

`pipeline.py`接收给定数据，实际用NumPy保存批轴、分块与投影，另算卷积等价路径，接入位置、CLS和两层编码器。处理函数不读取文件或预期答案。`run.py`负责身份核对、运行与保存，所有选定计算结束后才解析预期并评审。

每个`cases/<id>/trace.json`保留模式、阶段、数组、有效位图、空间映射与真实形状；编码器路线含两层LN、Q/K/V、每头分数/概率/加权值、输出投影、两次残差、MLP、最终LN、池化和三个logit。阶段列表记录实际经过的位置；拒绝、意外实现错误和成功分开。

成功路线另外保存`.f64le`原始小端float64数组，shape与源字段在trace的arrays项内。仅有二进制文件不够解释数组；需要同时保存trace。`evaluation.json`分别列数值、空间、二进制回读与失败阶段检查；顶层report保留每例状态及文件清单。

## 实际检查范围

2026-10-06首轮`development-v1`的63条数值/空间预期和119个补充条件通过，最大数值误差约2.13e−14，小于合同1e−10。随后作者按合同检查时发现拒绝记录没有明确阶段，因此补充阶段历史与意外异常分类，原运行保留。

第二轮`reference-v1`为当前采用结果：63/63、121补充条件通过，43成功/20正确拒绝。阶段之外的63份case trace与首轮完全一致，没有修改冻结输入或答案。另作一次显式故障注入，确认实现错误保留在projection阶段且不会冒充正确拒绝；这项人工控制在报告中有单独说明。

两轮各232份清单内产物以及各自顶层报告身份已核；当前源码与reference的源副本一致。CLI两次边界检查分别拒绝复用结果目录和未知case，原结果字节未变。改变第二层中间值但保留最终logit，也会被评审器发现；不能只靠最后三个数相同就通过。

补充条件的数量包含逐图卷积/类型/注意力条件，不表示121种独立任务。参数固定的小实验只核数值机制和输入约定，没有学出物体识别能力。每轮约十余秒包含数组记录和文件写入，不能用来推断真实ViT或GPU性能。完整接收与限制见`research/visual-sequence-lab-acceptance-v1.json`。
