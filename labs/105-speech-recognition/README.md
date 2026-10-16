# Lab105：从声音位置到转写序列

2026-10-16，分层实施中。A层CTC作者算术与真实CPU损失算子已执行；B层Whisper符号/解码/时间戳、C层转写评测与D层模型实验仍待。12项通过不等于语音识别模型通过。

## A层现在能检查什么

`ctc_math.py`用NumPy实现路径折叠、log域前后向、类别后验与logits梯度；beta只包含未来发射，与原论文包含当前发射的定义不同。`ctc_probe.py`用独立groupby穷举、中心差分及PyTorch2.9.1+cpu交叉核对。全部输入概率由作者指定，没有声学模型产生它们。

执行前冻结的规则在`CTC_SPEC_V1.md`。首次执行71781f，12/12通过；5dfe25/a19e41完整读取保存报告。Python3.13.7/NumPy2.3.5/Torch2.9.1+cpu，CPU float64、1线程。原始结果在`results/ctc-v1/`，包括输入、27条路径、状态表与绑定SHA的report。

- “看书”五条路径质量0.42，loss0.8675005677047232；所有27条路径聚合为9种标签、总质量1。
- 后验与穷举最大差3.33e-16；中心差分logits梯度最大差2.12e-10；PyTorch梯度最大差1.67e-16。
- 两步[.6,.4]反例：最优路径是两个blank，空标签总质量.36；“看”总质量.64。
- 补齐到4行却保留有效长度3时loss不变、尾行梯度0；误记长度4时loss变为4.5698030421508。
- 两目标长度2/1时，mean1.0019837415665904，普通样本均值1.2188588834927712，总标签归一化0.8125725889951808，各有不同分母。
- 两步对齐“看看”不可达：默认inf/本次NaN梯度；zero_infinity=True给0损失/0梯度，不能当成正确识别。
- 空目标核CPU算子；2000步空目标直接乘积下溢0，logDP仍给有限loss1386.2943611198225。

## 自己运行

建议另建专用Python环境并安装匹配的CPU PyTorch与NumPy。脚本锁定本次两个包版本；改变版本应建新实验条件，不覆盖旧证据。

```powershell
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python labs/105-speech-recognition/ctc_probe.py --output labs/105-speech-recognition/results/my-ctc-run
```

输出目录若存在会拒绝覆盖。有限性/形状/目标类别等拒绝规则属于本作者入口，不是原生算子的全部验证承诺。Python版本/CPU wheel可用性需在实际环境核对；不同操作系统不能仅凭命令存在宣布安装或复现成功。程序没有下载模型权重，也没有运行ASR、训练、GPU或听感评测。

## 来源与后续

ICML2006作者托管论文、PyTorch2.9接口与当前2.9.1+cpu Python包装层已读，来源与SHA在`research/manifests/multimodal-asr-ctc-v1.json`；未读原生C++/CUDA内核。本文代码为本书原创教学实现，不是复制论文的训练系统。后续范围见`DESIGN.md`与`research/reading/multimodal-asr-intake-design-v1.md`。
