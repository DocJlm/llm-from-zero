# Lab55：DPO 从完整回答概率到一次更新

这个实验把四对作者写定的偏好，接到真正的微型因果解码器。它有840个参数，随机初始化后只做一次SGD。程序检查的是概率、梯度、参考模型和保存身份，没有下载权重、生成聊天回答或评价中文能力。

使用本项目已冻结的 `../28-transformer-block/decoder.py` 中 `Config/TinyDecoder`；不执行旧实验入口、不改旧文件。本目录的 `oracle.py` 用Python标准库独立实现整个小解码器，用于核对PyTorch前向和全部参数梯度。

## 环境和运行

正式结果使用Python3.12.10、PyTorch2.8.0+cpu，CPU float64、1线程。初始化时按Lab28约定用float32随机抽样，再将参数转float64；seed5501。训练无Dropout、数据乱序、生成或其他随机过程。`requirements.txt` 固定本实验依赖，不需要Transformers、PEFT或下载模型。

项目已有对应环境时，从仓库根运行：

```powershell
.venv/Scripts/python.exe -X utf8 labs/55-dpo/dpo.py
.venv/Scripts/python.exe -X utf8 labs/55-dpo/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/55-dpo/verify_saved.py
```

第一条默认运行完整840参数差分并把JSON打印到终端，**不写文件**；每个张量的进度写到stderr。第二条检查输入、因果边界和恢复条件；第三条重读正式保存结果，以另一差分步长独立核840坐标，并真正加载/重放磁盘checkpoint。

需要新建隔离环境时，在仓库根运行。下面的CPU wheel要求用于Linux/Windows；Windows创建后的解释器路径为 `.venv-dpo/Scripts/python.exe`，Linux为 `.venv-dpo/bin/python`：

```text
python -m venv .venv-dpo
<新环境的 Python 路径> -m pip install -r labs/55-dpo/requirements.txt
<新环境的 Python 路径> -X utf8 labs/55-dpo/dpo.py
```

macOS使用 `.venv-dpo/bin/python -m pip install torch==2.8.0`，不使用Linux/Windows专用的`+cpu` wheel；模型仍明确放在CPU上运行。安装方式依据[PyTorch官方2.8.0旧版本说明](https://pytorch.org/get-started/previous-versions/#v280)。其他平台或版本应新建自己的输出目录，再用验证器指定该报告；固定正式checkpoint的版本身份检查不会把`2.8.0`与`2.8.0+cpu`当成同一环境。没有声称所有平台的底层浮点结果逐位一致。已有别的PyTorch版本时可另开环境，不要为这个实验覆盖项目原环境。

保存自己的完整运行：

```powershell
.venv/Scripts/python.exe -X utf8 labs/55-dpo/dpo.py --output labs/55-dpo/outputs/my-check
.venv/Scripts/python.exe -X utf8 labs/55-dpo/verify_saved.py labs/55-dpo/outputs/my-check/report.json
```

`my-check` 必须不存在，重复运行会明确拒绝覆盖。脚本的内部路径以脚本位置解析；换工作目录时使用Python和脚本的绝对路径，`--output`仍按你的当前目录解析。`--quick`显式省略840参数差分，报告会标记未做，不能拿quick报告作为完整验收结果。

## 四对数据和形状

`fixture.json` 在运行前由已审设计固定。十个token片段为：

`PAD, BOS, EOS, 解释, 给例子, 先, 练习, 再, 。, 好`。

它们是作者直接指定的片段与ID，没有暗示真实tokenizer会这样分词。

| pair | prompt | chosen | rejected |
|---|---|---|---|
| 0 | 解释 | 先给例子再练习。 | 好。 |
| 1 | 解释 | 给例子。 | 练习。 |
| 2 | 解释 | 给例子。 | 好。 |
| 3 | 练习 | 先练习再给例子。 | 好。 |

每个prompt以BOS开始、每个回答以EOS结束。chosen长度（含EOS）为6/3/3/6，rejected均为3，共30个有效回答token。所有8条序列按chosen0–3、rejected0–3排列，右PAD到8：IDs/labels为`[8,8]`，logits为`[8,8,10]`。

每条回答的有效token logp先**求和**。四对DPO loss最后除**4个pair**，不是除30，也不是先对两个prompt各自平均。第一个prompt有3对，因此总权重3/4；一个候选在多个pair出现会多次贡献梯度。

模型参数：token embedding80、位置64、attention288、FFN280、块内LN32、final LN16、输出head80，总840、17个张量。policy/reference各自存储一份；reference显式不需要grad，优化器只含policy。

Lab28只有普通因果mask，没有padding attention mask。本实验只用右PAD，有效目标全在PAD之前；通过裁掉右PAD逐条跑、改变右PAD ID、未来token干预核实这一边界。不要把它推广到左PAD或内部PAD。

## 正式结果和怎样阅读

正式包是 **`outputs/cpu-formal-identity-v2/`**：

- `report.json`：全部数据、模型参数before/grad/after、每条回答logp、pair margin/loss、独立oracle和17张量差分误差/耗时。
- `step0.pt`：已施加固定head扰动、尚未更新的policy，以及未改变的reference和无momentum SGD状态。
- `step1.pt`：一次SGD之后的完整状态。

policy/reference最初相同，margin全0、loss=log2；之后只给policy head加设计中固定的小扰动，使非零margin能检出错误梯度权重。这个扰动不是SFT训练成果。

正式SGD：β=.5、lr=.05、momentum0、weight decay0、无裁剪，只有一步。

| 量 | 更新前 | 更新后 |
|---|---:|---:|
| 四pair平均DPO loss | 0.6972066078 | 0.4834617283 |
| pair0 margin | −0.0452134198 | 0.7800918821 |
| pair1 margin | −0.0100655233 | 0.0313233495 |
| pair2 margin | −0.0450863558 | 0.3914791199 |
| pair3 margin | 0.0701649075 | 0.8280770805 |

这些是固定构造数据上的一次真实计算，不是验证集成绩。第0对chosen的原始logp更新后仍远低于较短rejected的logp，但其**相对于reference的比值改善**，所以DPO margin为正；不要把margin与原始回答概率顺序混为一谈。

独立标准库全模型前向最大差`2.78e−16`；640logit解析梯度差`4.17e−17`。840参数中心差分全部执行，原h=1e−5时最大差`8.68e−10`；验证器换h=2e−5、倒序检查得到`3.55e−9`，均低于预定2e−7容差。每张量实际耗时在报告内，不能把它当GPU速度或大模型训练性能。

3+1不等微批按pair数加权，最大参数梯度差`5.56e−17`；错误平均两批均值，最大梯度差`0.2409819958`。输入PAD embedding梯度为0；输出head的PAD类梯度范数约`.07725`，因为该类仍在10类softmax分母内。prompt“解释”的embedding梯度范数约`.45196`，说明prompt虽然没有直接标签，仍通过上下文影响回答。

报告还有封闭三候选Gibbs、长度mean反例、chosen绝对概率下降的独立标量更新、β变小与reference-free对照。它们分别标注范围，不是本小解码器的训练成绩。

## 保存与恢复能保证什么

保存身份包含完整fixture规范JSON的SHA、词表顺序、模型/数据/损失/更新配置、只读Lab28及本实验程序SHA、运行精度和版本。原始文件路径一致但内存labels变了，也必须拒绝作为同一次恢复。

加载使用本项目自己生成的可信文件、`map_location='cpu'`、`weights_only=True`；checkpoint只装tensor和基本类型，不把任意外来pickle当作实验输入。验证器从step0重建两个模型和optimizer，再执行到step1，与保存结果的policy/reference/optimizer全部相同。从step1恢复到目标step1不会再执行第二次更新。

本流程没有训练采样，所以没有训练RNG游标需要恢复；模型构造在局部RNG上下文内完成后再加载权重。这个结论只属于本次确定性一步，不代表有Dropout、在线采样、异步DataLoader、多卡的生产DPO可省状态。

## 常见错误

- `Output already exists`：换新的输出目录，不删除或覆盖原正式结果。
- `identity differs`：检查词表顺序、标签、β、源码版本和运行版本；不要关掉检查让不同实验冒充同一恢复。
- `nonempty shifted target`：回答标签全部被-100掩掉了。检查首个回答token对应的是prompt最后位置的logits。
- 超过context：此实验不截断。偏好可能依赖结尾，不能一边截掉理由一边保留原标签。
- 差分变慢：按stderr的17张量进度等待；不需要显卡。只想检查形状时可用`--quick`，但保留“未做参数差分”的结果标记。

`outputs/initial-quick/`保留首次元数据序列化失败后的两个partial checkpoint，无report；`outputs/cpu-formal/`保留身份检查修复前的完整结果。它们是过程记录，不是当前默认复验包。只读`research/reading/dpo-lab-failures.md`可看到原因；旧输出不覆盖。修复前后核心数值完全相同，独立验证器已对照。

## 来源

原论文 [DPO v3](https://arxiv.org/abs/2305.18290v3)，采用§3–5、公式7和附录代码；p17附录梯度符号差异以实际源图和独立差分核对。固定官方 [trainers.py](https://github.com/eric-mitchell/direct-preference-optimization/blob/f8b8c0f49dc92a430bae41585f9d467d3618fe2f/trainers.py) 的45–115、210–270行用于比对序列sum、pair mean和reference流程，未执行该训练器。原论文与代码全文/选定范围的真实阅读记录在`research/reading/preference-primary-*`。

本目录DPO和标量oracle均为原创实现，没有复制官方源码。只复用本项目已有的Lab28类；原始文件许可不由模型名、论文标题或网页摘要推断。
