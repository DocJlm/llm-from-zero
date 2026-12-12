# Lab141：图、动作和声音排在一起以后

## 1. 先给小车安排一次有声音的经过

一辆红车从左向右走，经过蓝色标记时，左声道响一下。外观可以来自图片，运动来自另一段参考，提示音来自音频；同一目标也可以用文字说明。

本实验先把问题缩成8个时间位置、4×4空间格和左右各8个声音事件值。它们是可逐数检查的教学数据，不是H3的潜在编码。随后用独立的布局算术理解H3参考序列，再用74820参数的原创小网络检查联合速度预测。高分辨率输入素材由程序绘制，也不当作模型生成结果。

## 2. 四种条件，仍然属于同一个世界

192个世界来自4颜色×2方向×3车道×4事件时刻×2声道；每世界四个请求，共768条。世界整体按固定哈希分为128训练、32开发、32测试，配对请求不跨集合。格式仍然复用，不能称未知模板泛化。

| 模式 | 文字给出的信息 | 素材给出的信息 |
|---|---|---|
| text | 颜色、方向、车道/事件、声道 | 无 |
| first | 方向、车道/事件、声道 | 首帧中的颜色 |
| both | 车道/事件、声道 | 首尾帧中的颜色与方向 |
| reference | 四项保留未知标记 | 外观图片、灰色运动参考、声音事件参考 |

`worlds.jsonl`保存参数、目标和五类原创素材；`requests.jsonl`保存有序引用、内容SHA和目标身份。reference的运动素材是灰色小车，外观图不带事件标记，声音明确作为参考提供。这是条件融合任务，不能把复制允许复用的声音解释成模型独立学会了声音合成。

## 3. 先运行不需要第三方包的部分

在解压后的实验目录执行，每次使用新的输出目录：

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B run-reference.py --output my-reference
python -B resource-budget.py --output my-budget
```

数据检查同时核身份、划分、引用顺序和内容；重新计算SHA不能把错误素材变成合法世界。14类负例包括布尔索引、重复ID、未知角色、内容修改后重算SHA、错误划分和目标冒充参考。

参考程序检查24种布局、400个请求帧数、16种帧率重采样和9组常速Flow；另有14类拒绝用例。预算文件只有公式估算，没有设备测速或云费用。

## 4. 一个视频声轨会改变后面的音频编号

打开`my-reference/example-layout.json`。例子按图片、带声视频、独立音频排列。视频的声轨先占`Audio 1`，视频本身占`Video 1`，最后的独立音频成为`Audio 2`。如果把两段素材交换位置，必须连同提示中的引用关系一起检查。

这个小例子有4行条件编码、12行视觉参考、14行音频参考、10行目标音频和8行目标视频，共48行。目标时钟从23开始。这个23是位置编码坐标，不是23秒；将坐标直接当播放时间会产生错误。

`example-timesteps.json`又是另一套量：目标视频和音频分别处在.5/.8去噪进度，视觉条件为.999，音频参考为1。原固定实现有一处描述写音频参考`t=0`，实际调度调用传入1；应顺着执行路径核对，不能只摘注释。

上游Ref2VA对照在研究记录中做了231项隔离检查：使用已读原函数，框架状态接线、小画布和字符分词器替身明确记录；没有加载H3、Qwen或VAE，不把标签检查称真实分词/生成验收。

## 5. 小模型检查的是梯度与恢复

小模型要把参数转成数组来核对状态摘要。这一步还需要 NumPy。请在独立环境安装包内的 CPU 依赖。安装时需要联网。先检查三个整数能否打印为 `[0 1 2]`，再做模型检查。

```bash
python -m pip install -r requirements-cpu.txt
python -c "import torch, numpy; print(torch.arange(3).numpy())"
python -B check-model.py --data my-data --output my-model-check
```

网络为2层、隐藏64、4头、FFN128、dropout.1。RGB、音频和整数条件分别投影后进入共享主干；条件简化为干净端1，目标做非因果联合去噪。这不是H3结构复现。

训练构造`x_t=t·x_clean+(1−t)ε`，目标速度为`x_clean−ε`。视频和音频分别按有效标量数归一化：

$$
L=\frac{\sum_{i\in V}(\hat v_i-v_i)^2}{|V|}
+\frac{\sum_{j\in A}(\hat v_j-v_j)^2}{|A|}.
$$

诊断用不同有效长度验证批量/微批梯度，最大差约4.44×10⁻¹⁶；错误地平均微批均值会产生约.435的最大梯度差。还核对padding、两项有限差分、条件行不变及带dropout的检查点恢复。

一次最终诊断实际16次前向、11次反向、6次更新，含重放，最长连续3步；不是3000步完整训练。恢复前复制优化器载入数据，避免后续更新改写旧检查点；11类坏检查点被拒绝。初版结果、共享状态问题和修复对照保存在研究台账，正式参考结果为`model-check-v2/results.json`。

## 6. 看看输入材料，核对它的时间

安装可选Pillow依赖，可重建一组高分辨率参考素材：

```bash
python -m pip install -r requirements-media.txt
python -B render-material.py --data my-data --output my-material
python -B check-material.py --material my-material --output my-material-check
```

![原创运动输入的八个时间切片](material-v1/contact-sheet.png)

包内示例包含124张1344×768的PNG运动帧、首尾帧、外观图、立体声WAV和接触表。帧率24，视频时长124/24秒；音频采用32000Hz、165333个采样点，量化到整数采样后两者相差约10.4微秒。灰色运动与彩色外观分别提供条件。

默认世界的事件发生在第35帧，提示音起点为第46667采样点。程序检查文件SHA、PNG/WAV可解码性、单侧声道能量和600Hz构造信号；这些检查不替代真实听辨。此处没有MP4文件，输入帧序列时必须显式保留24fps。

## 7. 从接口小检查走向完整实验

完整方案在[training-design.md](training-design.md)，分开CPU、微型训练、真实H3推理和2/4/8卡。完整微型训练预设三seed各3000更新；下面命令是可选的长训练路线：

```bash
python -B train.py --data my-data --steps 3000 --batch 16 --seed 141 --output my-training
python -B sample.py --data my-data --checkpoint my-training/checkpoint.pt --world 0 --mode reference --grid-points 20 --output my-sample
python -B score-samples.py --data my-data --samples my-sample/sample.json --output my-scores
```

采样程序先移除训练目标，只把显式条件与新噪声送入网络；输出RGB格和声音事件特征，尚不是自然视频或音频。`score-samples.py`按未裁剪MSE与预先固定的.5事件阈值计分。单个world 0只是接口例子，输出保留所属划分，不能作为完整测试成绩。

训练入口可用`--stop-after`在优化步结束暂停，再以相同`--steps/--batch/--seed`和`--resume`恢复到新输出目录。本包的烟雾检查只做1步加恢复1步、两次单步特征采样；未完成上述3000步路线。完整评价仍需全部预登记世界、失败分母、配对统计与实际音画检查。

## 8. 六个自查问题

<details><summary>只交换素材列表顺序，内容SHA不变，是同一个请求吗？</summary>

未必。素材顺序还决定标签编号及参考块在位置时钟上的位置。必须核对有序引用与提示中的编号，而不只比较文件集合。
</details>

<details><summary>参考图很宽，目标视频就必须一样宽吗？</summary>

Ref2VA的参考图与目标画布分开解析。它不同于首帧模式以第一张关键帧作为默认几何依据；本包把这两种角色明确区分。
</details>

<details><summary>立体声两个声道共用VAE参数，就能先平均成单声道吗？</summary>

不能。共用参数不合并内容；声道独立编码并按各自位置保存。平均会消除本实验要求保留的左右提示信息。
</details>

<details><summary>批量拆成两个微批，平均它们各自的loss一定正确吗？</summary>

只有有效分母相同等特定条件才成立。这里视频和音频各有自己的有效标量总数；应分别累加分子，再除各自全局分母。诊断专门构造了不等长反例。
</details>

<details><summary>恢复后还能得到相同两步结果，为何仍需检查旧快照是否改变？</summary>

一次恢复轨迹相同，只证明这次重放。若优化器与快照共享张量，训练会改写保存的动量和步数，下次恢复就可能失真。先复制载入状态，再检查快照不变。
</details>

<details><summary>8个时间格与124张PNG能证明H3生成能力吗？</summary>

不能。前者是原创小模型表征，后者是程序生成的输入材料。H3需要自己的编码器、潜在几何、检查点与执行环境；生成质量还需另行实际评价。
</details>
