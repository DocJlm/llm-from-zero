# Seed图像伴随实验：把分数、目标与预算分开

10条请求，8条有响应，6条选优结果成功，应该报告60%还是75%？模型把每张图都画成同一张，奖励仍可能有方差吗？100次调用减到6次，整次请求一定快16.67倍吗？本包用固定输入逐个回答这些问题。

只需Python 3.10或更新版本的标准库。没有模型、权重、数据集下载或网络请求。进入解压目录执行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

输出目录必须不存在。再次运行请换名字；程序保留旧文件，不覆盖失败记录。`-B`表示不生成字节码缓存；不要用禁用断言的`-O`运行检查。只复核随包的实际运行记录，可执行：

```powershell
python -B verify_saved.py reference-run
```

## 输出里是什么

`primary.json`对应Seedream/SeedEdit核心资料的10组有限核查，`support.json`对应RewardDance/Hyper-BAGEL等支撑机制的10组。`summary.json`汇总范围，两个log保留程序输出，`manifest.json`记录当前程序、固定输入、已知答案与结果文件的校验值。

199个公开数值单元来自论文转录，保留各自单位与历史条件。其余是原创数学输入，包括重试/缺失、字符距离、掩码与流路径、概率归一化、GSB、方差、KL梯度、元查询及缓存反例。它们不是生成模型的实际成绩，没有训练曲线或硬件吞吐。

## 先读三组结果

1. `original_retry_and_missingness_example`：首次尝试是3/10，四次中最好结果是6/10；丢掉无响应请求才变成6/8。选优和完整请求分母分别影响结果。
2. `yes_probability_and_frozen_judge`：A的yes/no/其他为40/10/50，B为60/30/10。原yes概率让B领先，二类归一化让A领先。接着看冻结裁判参数为何仍能保留输入梯度。
3. `published_acceleration_and_quality_scope`：GenEval整体略升，但两对象、颜色、位置下降；假设每次调用1成本单位、固定开销20，100→6的完整成本比只有120/26。

还可看`variance_does_not_prove_diversity`：相同输出在不同提示下得到不同分数，不等于输出有多样性。`ODE_trajectory_chord_and_stop_gradient`则把真实六步路径、端点直线和冻结前缀后的梯度分别保存。

## 复核器查什么

复核器不执行`checks_primary.py`或`checks_support.py`。它检查文件集合、严格JSON、来源和输出校验值，再逐字段对照随包固定的已知答案。浮点计算采用绝对1e-8、相对1e-9容差；计数、字符串、布尔值与结构必须准确。结果被修改后仅重算SHA，仍会被答案对照拒绝。

已知答案来自本项目先前已审阅的有限核查记录，适用于本包冻结输入；它不是对任意公式、任意模型或任意自然图片的证明。若修改机制或输入，请另建版本、独立核算新答案，不能直接把当前输出复制成“正确答案”再宣布验证。

## 想继续训练

[DESIGN.md](DESIGN.md)冻结了三组任务条件消融、可选服务输出评价和CPU至八GPU的检查与恢复合同。其新增训练入口尚未实现，文中不提供伪可执行命令。原Lab151已有小编辑模型和短程诊断状态保持；本包的20组算术不能升级其训练结论。

来源与改动见[SOURCES.md](SOURCES.md)，许可见[LICENSE.md](LICENSE.md)。
