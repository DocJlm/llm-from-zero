# Lab99：图文匹配的数值合同

CLIP 与 SigLIP 的固定权重已下载校验并在 CPU 上实际完成十二图、六句的编码和两向检索，另保留重复候选、文本长度、模板、几何与池化对照。读者包内的实测数组与检查记录位于 `research/first-edition-review/part16-vision-record/clip` 和同级 `siglip` 目录。下文的早期运行记录按当时的范围保留。

配套1603《图片和文字怎样学会匹配》。NumPy数值处理器已完成作者验收：65条路线及116项补充检查通过，保存于`results/development-v1/`。原创小向量用于观察单位化、双向softmax、重复语义、逐对sigmoid和分块，不是实际图片/文字经过预训练编码器的输出。

制作顺序：声明输入及预期→核参考数学→冻结→实现→运行并保存失败→接入章节。不得因待测实现输出不同覆盖输入或答案。[真实编码器实验协议](REAL_MODEL_PROTOCOL.md)已给出固定CLIP/SigLIP、CPU/单GPU/多GPU检索与训练对照，不默认下载权重或付费运行。

`CONTRACT.md`定义输入、目标及产物；`SOURCES.md`说明一手依据。README与REAL_MODEL_PROTOCOL不属于数学输入冻结范围，后续据实际进度更新。

已冻结65条路线、38个fixture：33条完整数值预期、32条拒绝预期。`expectations.json`由80位Decimal标量参考先行生成；作者203项闭式/关系核对和86项有限差分通过，最大差分误差约4.33e−17。随后NumPy实际执行33条计算和32条拒绝，全部中间值/梯度/块贡献、错误码与失败阶段符合预期。独立审阅另待安排。

`fixtures/duplicate-key.json`、`nan.json`和`overflow-number.json`故意包含严格解析/有限数策略要拒绝的内容，其余拒绝案例也不能用于训练。保留原字节，不用编辑器“自动修复”这些材料。

历史参考命令是`python research/build-alignment-reference-v1.py`（在项目根执行）；输入和答案已存在时它拒绝覆盖。实际数值环境为Python3.13.7、NumPy2.3.5，无模型权重、训练、分词器、GPU或API调用。真实开放编码器协议另附，不把数学实验当作真实模型性能验证。

在本Lab目录安装声明依赖后运行：

```shell
python -m pip install -r requirements.txt
python run.py --output results/my-run
python run.py --output results/my-subset --case C03
```

输出必须是`results/`内不存在的新子目录。拒绝覆盖、未知ID、绝对路径和越界路径的4项CLI检查已实际通过，旧120份文件保持不变。已保存的`subset-v1`只算C03，显示`full_matrix=false`，不能当作65条全部通过。

`pipeline.py`只接收原始字节和四个计算参数，不读取答案。全矩阵/分块分别算相似度和loss；分块不接收前一路径的矩阵，真实重访每块并跨块累计LSE。归一化和链式梯度辅助函数共享，另有先冻结的Decimal参考约束；不把共享步骤说成另一位作者独立实现。为查看中间量保留完整trace，因此没有宣称测得内存节省或多卡加速。

49项冻结文件、全部运行产物及源码副本已核哈希。比较容差为`1e-10 + 1e-9 * abs(reference)`；最大绝对差约2.38e−7出现在约−1.506e9的原向量梯度，相对差约1.58e−16，符合预先声明的容差。大倍率下打印为0的loss只是浮点精度现象，不等于数学上精确为0或语义判断绝对确定。

作者接收记录：`research/alignment-lab-acceptance-v1.json`与`research/reading/multimodal-alignment-runtime-v1.md`。原结果不改名或覆盖；`development-v1`就是实际完整首轮的目录名。

真实模型材料在`real-model-inputs/`：12幅原创几何PNG、6句描述及每类3模板，12条正对和所有文件SHA；`real-model-spec.json`固定两模型revision、配置/分词文件SHA与远端权重声明。分词资产仅取得身份，未执行tokenizer。另有两个随机小编码器的43项CPU接口检查通过，证据在`research/alignment-transformers-contract-v1/`，不属于预训练推理或训练。协议三段Python代码只做语法检查，GPU/性能/质量结果待实际运行填写。作者接收见`research/multimodal-alignment-protocol-acceptance-v1.json`。
