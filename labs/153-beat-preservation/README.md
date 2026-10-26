# Lab153：敲对拍点，保留背景

当前版本：数据v1、设计v2，训练、采样、完整状态恢复和文件评分接口已接通。两组79524参数模型各实际训练到第6步，并验证连续6步与2+4步的完整状态一致。**64条主要生成请求均通过文件协议，严格成功为0/64。** 完整2000步三seed与GPU仍是设计；正式网页尚待集成。

一个圆点在短片里触线三次，你要让三种短音分别在对应时刻响起。随后只把第二声减半，其他声响和背景应保持。声音类别、何时响、该改哪一部分是三个不同问题。

本实验采用4秒48帧的原创小画面和8000Hz程序短音。768个世界生成6144个请求，时间模板按576/96/96世界隔离。三种短音为400/700/1100Hz，背景为100Hz；这些规则信号没有语言内容，不评价自然语音质量。

## 1. 先检查完整数据

在解压后的实验目录运行。新输出目录必须尚不存在；包内已有`data-v1`，重建请用另一个名称。

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B check-alignment.py --data my-data --output my-alignment
```

数据检查读取全部源WAV、PNG和目标控制数组，用独立像素规则及FFT检查。PNG按内容去重后只有3张独立图，但32个视频索引各有48帧，每世界的完整帧序列都被验证。所有768个生成请求均有足够的类别、幅度与背景说明，避免同一输入要求不同目标。

数据包含每世界原WAV与控制数组、每编辑目标的控制数组；编辑目标波形由控制表示和固定载波唯一确定，不额外保存5376份可重建目标WAV。评分器直接检查实际提交的WAV。

## 2. 分开生成与编辑的输入

```bash
python -B make-views.py --data my-data --family G --split test --smoke --output my-G
python -B make-views.py --data my-data --family E --split test --smoke --output my-E
python -B check-protocol.py --G my-G --E my-E --output my-protocol-check
```

G目录只有4个生成请求及其图像，不能含声音目标；E目录有28个编辑请求及4段合法源声音。它们是4个测试模板的有限样例，不代表完整测试。`--targets`只用于明确的监督视图；无目标视图拒绝目标读取，训练与测试split不混用。

视图检查会复制到新的反例目录并重算清单SHA，验证错误ID/指令、目标字段、错误媒体、越界路径等仍被拒绝。完整流程另用冻结的`runtime-contract.json`绑定外部视图身份，并记录实际Python文件打开；它是本练习固定数据协议的检查，不是通用恶意代码沙箱。

## 3. 小模型和条件对照

```bash
python -B check-model.py --G my-G --E my-E --output my-model-check
```

模型从真实PNG取视觉特征，从源WAV的独立频段投影取声音条件；输入不含目标起点表。两组模型均为79524参数、2层64维Transformer，7个文字位置、48个视频位置、200个声音条件位置和200个目标位置，共455位置。

`timed`保留条件的时间顺序；`pooled`在条件编码后、加入时间位置前求均值并广播。两组的形状和参数量相同。时间编码使用真实秒数，视频第6帧和控制第25帧都对应0.5秒。

检查先验证零初始化输出头，再临时随机化输出头以检查条件、mask和梯度路径；这没有执行优化器更新，不能叫训练。`model-check-v1`报告26项通过：11次forward入口、5次完成、1次显式velocity、4次显式条件编码、1次autograd；显式方法计数不包含forward内部的嵌套调用。

## 4. 先校准评分器

```bash
python -B reference.py --data my-data --output my-reference
python -B resource-budget.py --output my-budget
```

规则基准包括8种正确任务输出，以及静音、复制源声音、错拍、漏响、多响、错改事件、删除背景、损坏文件等21个反例。它们不是模型输出。评分器读取实际WAV与控制文件，不相信附带的“成功”声明；缺文件也保留在请求分母里。

严格成功同时检查事件数量、类别/顺序、起点、幅度、背景、非目标保留和目标波形误差。去背景任务的背景目标为0，其他任务要求保持背景；去背景时没有“编辑窗口之外”的时间段，但三条非目标短音仍需保持。详见`training-design.md`的阈值和分母。

## 5. 从新目录重建并验证整个CPU流程

依赖版本见`requirements.txt`。在实验目录执行以下命令，输出目录必须不存在：

```bash
python -B verify-workflow.py --output my-workflow
```

该命令重建完整数据与八个最小输入视图，检查身份，然后对两组分别运行6步、2步与从第2步续到第6步；接着生成64条主要WAV，执行独立评分、训练/采样恢复、坏状态、真实读取边界和文件反例检查。它不执行2000步学习预算。程序逐项保存命令日志、终态、状态树、实际文件和校验值；最后一个覆盖测试预期返回1，其余命令应返回0。

八个运行视图均由冻结数据重建，`runtime-contract-rebuilt.json`须与随包合同字节一致。训练/开发视图有明确目标，测试与有限样例视图没有目标。运行视图可以重建，仓库不重复提交这批副本；状态与文件身份记录保留。运行时产生的`.pt`只保存在本地，练习包提供源码、实际输出、状态树和校验值，可从固定seed重新得到检查点。

## 6. 单独练习训练与采样恢复

完整流程已准备`my-workflow/views`。下面展示一个新的暂停与续跑练习：

```bash
python -B train.py --views my-workflow/views --arm timed --stop-after 2 --output my-part
python -B train.py --views my-workflow/views --arm timed --stop-after 6 --resume my-part/state.pt --output my-resumed
python -B sample.py --view my-workflow/views/smokeG --key smokeG --arm timed --model my-resumed/state.pt --stop-after-evals 7 --output my-audio-part
python -B sample.py --view my-workflow/views/smokeG --key smokeG --arm timed --model my-resumed/state.pt --resume my-audio-part/state.pt --previous-output my-audio-part --output my-audio-resumed
```

`--stop-after`只控制这次执行到哪里，总训练计划始终是2000次更新。前100次学习率线性升至3e-4，第101至2000次按余弦降到1e-5；恢复不能把总计划从2改成6。模型、AdamW全状态、调度游标、采样器、下一批ID和随机状态都保存。两组各187个张量叶节点及全部状态字段已精确对齐；37个坏训练检查点被拒绝。

采样固定32次Euler更新，条件编码一次后每步仍运行完整的两层联合Transformer。暂停在0/1/7/32步以及两个请求之间，共20次续跑均与连续运行的全部状态、WAV和原始控制文件一致。46个坏状态或文件改变被拒绝。这个微型CPU实验还重算当前请求已经走过的部分路径来核对潜状态，这些额外验证计算单独计数；不能据此宣称恢复有固定加速倍数。

## 7. 看成绩时先看分母

两组各用4个测试世界、32请求；其中G4条、E28条。实验采用的训练/测试模板隔离未变，完整测试仍为每模型768条。有限样例只覆盖固定的4个世界。

| 模型 | 实际更新 | 文件协议 | 严格成功 | 编辑保留 |
|---|---:|---:|---:|---:|
| timed | 6 | 32/32 | 0/32 | 0/28 |
| pooled | 6 | 32/32 | 0/32 | 0/28 |

事件数量、起点、顺序、峰值、背景和目标波形也全部未通过。这说明端到端工程已跑通，而这次短训练尚未学会任务；不能从这些结果判断哪组学习效果更好。训练状态恢复成功、文件能读、实际音频质量是三件不同的事。

```bash
python -B evaluate.py --data my-workflow/data --G my-workflow/runs/timed-G-v2 --E my-workflow/runs/timed-E-v2 --arm timed --output my-score
```

评分请求来自冻结的外部请求表，输出文件不能缩小分母。13个实际文件反例覆盖缺WAV、坏WAV、重复/越界ID、缺索引、缩小自报请求、错误元数据与模型不匹配。每种都保留全部32个请求。按世界重采样的区间仅描述这4个世界，不能把全0样本得到的退化区间当作总体成功率证明。

完整2000更新×两组×三seed、每模型768测试请求和多GPU路线见`training-design.md`。来源、原创与许可说明见`SOURCES.md`和`BOOK-LICENSE.md`；实际媒体听核状态在维护记录中单独保存。


## Seed视频原创伴随包

[seed-video-v1](../152-turning-boat/seed-video-v1/README.md)提供11组可运行有限核查与独立保存记录复核。DESIGN.md完整冻结双角色路径修改、时间/身份对照、服务评价与CPU至八GPU预算和恢复；B/C/D新增入口未实现或执行。原实验、数据和质量记录保持，算术通过不替代模型学习。


## Seed声音原创伴随包

[seed-audio-v1](../106-speech-generation/seed-audio-v1/README.md)增加14组可运行有限核查和独立保存记录复核，覆盖上下文概率、语义提交、奖励平顶与历史表格。DESIGN.md冻结B1/B2材料、划分/对照、C真实媒体/盲听/计时和D CPU至多GPU资源与恢复；新增B/C/D入口尚未实现或执行。原代码、材料和结果不重写，不把算术通过当新的语音模型成绩。
