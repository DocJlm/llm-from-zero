# Lab111 的解析速度场怎样复查

本次核验只涵盖两项 CPU 前置检查、六个解析参照和六十个解析场采样评价。使用本书原创二维分布。全部作业没有模型前向、训练更新、作者权重或云资源。环境检查另做过两次相同输入的 FP32 算子前反向和裁剪。原计划及其设计阶段的状态字段保留。实际完成情况看 [D 记录](part16-lab111/cpu-v1)、[B 记录](part16-lab111/oracle-v1)和[独立审计](part16-lab111-oracle-audit.json)。

## 不重新积分，先复查一个编号

从[课程页](../../docs/zh-cn/course/16-multimodal/flow-matching.md#flow-point-errors)下载读者包，或在仓库根目录使用 Python 3.10 及以上版本。下面在测试集先读出实际第 64 行的距离，再复算整个集合。第三条改换起点分布、预算和开发集。

```powershell
python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63
python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --method rk4_3_8 --slot 63
python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --split dev --route G/linear/bridge --nfe 4
```

程序核对原始文件的长度与 SHA256，读取保存的 FP64 坐标，复算欧氏距离和 64 方向的切片指标。它不读取任意对象，不运行网络。完整原件还包括每次计时与资源抽样、输入身份、求解残差及分量份额。

## 复核执行环境和输入边界

采用 [B 主规格](../../labs/111-flow-matching/B_SPEC_V1.md)、[第二版数值细则](../../labs/111-flow-matching/B_NUMERIC_DETAILS_V2.md)、[D 规格](../../labs/111-flow-matching/D_SPEC_V1.md)和[实际依赖关系](../../labs/111-flow-matching/d-bindings-v1.json)。规范解析分支只依赖环境、整批输入及对应的已提交参照。没有以这些门槛为训练、学习教师配对或其他拓扑放行。

本次用 Windows x86-64、CPython 3.12.16、PyTorch 2.9.1+cpu、NumPy 1.26.4、SciPy 1.16.3。完整依赖在 [Lab111 锁文件](../../labs/111-flow-matching/requirements-cpu-win-py312.txt)和 [Lab110 锁文件](../../labs/110-diffusion-transformer/requirements-cpu-win-py312.txt)。前者额外一项的 wheel 地址和散列核自 [SciPy 1.16.3 发布记录](https://pypi.org/pypi/scipy/1.16.3/json)。两个实验的环境隔离，本次重用已核验的 13 个安装包文件。运行身份记录解释器、线程、算子设置和依赖散列。

下面用新的本地目录。已有同名实验时换一个路径，保留前次成功和失败记录。下载依赖需要网络，本次没有把 wheel 提交到仓库。

```powershell
$lab = 'labs/111-flow-matching'
$run = '.references/my-flow-cpu'
py -3.12 -m venv "$run/cpu"
$py = "$run/cpu/Scripts/python.exe"
& $py -m pip download --no-deps --require-hashes -r "$lab/requirements-cpu-win-py312.txt" --dest "$run/wheels"
& $py -m pip install --no-index --find-links "$run/wheels" torch==2.9.1+cpu scipy==1.16.3 numpy==1.26.4 pillow==12.0.0 packaging
& $py -m pip check
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$wheels = @('--shared-wheels', "$run/wheels", '--wheels', "$run/wheels")
& $py -B -X utf8 "$lab/d_cpu_contract.py" @wheels --out "$run/checks"
```

检查 42 个数组与对应 ID，含在线训练流头 128 条及各用途留出流。24 批向量先对完整的 64 对端点作指派，再按整批配置使用。另查 18 次教师池索引排列和 9 份图像排列。未生成真实教师池。检查 5,110 个阶段时刻，包含将内部区间两端合法转换为 FP32 的情形，并拒绝 4 个紧邻范围外的 FP32 值。额外分母检查以 53 或 17 个有效值求平均，替换填充内容后梯度相同，错用批容量或权重总和时不同。

## 再积分，完整保留每个点

```powershell
$argsForB = @('--gates', "$run/checks", '--out', "$run/oracle")
& $py -B -X utf8 "$lab/b_run_oracle.py" @wheels @argsForB --kind oracle_reference
& $py -B -X utf8 "$lab/b_run_oracle.py" @wheels @argsForB --kind oracle_sample_evaluate
```

同一分布使用线性全程、余弦全程和线性内部区间。每条路径有 1,024 个开发点和 4,096 个测试点，分开计算，分批大小 64。内部区间用保存的起始数组，独立参考流按计数器重新构建噪声，混合到 0.98 时刻后保存。每个参照用 128 和 256 步 RK4 的 3/8 规则，六项全部通过预定阈值。每个采样分支有 Euler 一次的对照，另按每点 4、16 和 64 次调用比较三种方法。一次批调用评估 64 个位置。两类作业分别有 737,280 和 121,440 次批调用，合计 54,958,080 次位置求值，采样输出 307,200 个点。不同预算共享初始编号，不能按独立随机重复计数。

## 从仓库中的原件独立复算

以下检查针对已归档的 `cpu-v1` 与 `oracle-v1`。复核程序独立重建输入，改用原始逐分量密度和不同的数组分块重做全部积分及统计。会更新对应审计 JSON，不会写入原作业目录。

```powershell
& $py -B -X utf8 research/first-edition-review/part16-lab111-oracle-audit.py
& $py -B -X utf8 research/first-edition-review/part16-lab111-negative-checks.py
```

粗细网格最大的逐点相对差在八峰内部区间测试集，约 6.9351×10⁻⁶，限值为 10⁻³。单高斯细网格相对已知终点的最大相对误差约 2.5658×10⁻¹¹，限值为 10⁻⁴。没有把粗细差当成八峰轨迹严格误差界。独立复算与存档之间，采样坐标最大绝对差约 4.792×10⁻¹³，汇总指标最大绝对差约 1.998×10⁻¹⁴。120 份分组结果中 52 份无偏 MMD² 为负，保留原值。切片指标和 MMD² 比较独立有限样本，不能用它们的波动替代同编号的逐点误差。

[反例检查](part16-lab111-negative-checks.json)在副本里分别移除末行和注入非有限值，两次整组指标均留空。另用同一批样本和自身比较，切片指标为零，无偏 MMD² 计算式产生负数。该项故意破坏了样本组之间的独立性，只用来检查实现会不会截断负数。四个非法网格请求均被拒绝。
