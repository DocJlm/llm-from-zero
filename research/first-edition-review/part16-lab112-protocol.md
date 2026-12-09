# Lab112 单进程 CPU 比较约定

沿用[第 1616 节 B 设计](../../labs/112-video-generation/B_EXPERIMENT_DESIGN_V1.md)及[原始配置](../../labs/112-video-generation/b-experiment-v1.json)。这份执行说明补充运行身份、验证排序、测试消融与归档形式，原始程序和早期报告保留。规范作业采用版本控制中记录的 [训练入口](../../labs/112-video-generation/b_cpu_train.py) 和 [选择与评价入口](../../labs/112-video-generation/b_cpu_matrix.py)。

- 先重建 family-v2 原始像素。CPU 单线程、FP32、有效批 8、每次 2 段累积四次、AdamW、2000 次更新。两种网络各 11、29、47 三个训练种子。每个进程只负责一个网络和一个种子，六个进程可以并行，互不交换梯度。并行耗时含本机竞争，不用它比较硬件性能。
- 两个模型各 12 次更新的[预检](part16-lab112/pilot-v1/report.json)仅用于定量估算，另各跑两个验证条件和四个采样种子的 32 步生成。前两步训练与首次生成不计入后续中位数。按当时中位数串行外推六组约 3696 秒，未计冷启动、校验和备份。正式作业从头开始，不复用预检权重。
- 原始程序没有把微批写进检查点。新入口保持原张量格式，为每个检查点另存同名 JSON，绑定步号、架构、种子、微批、全局批、程序、配置、材料和运行环境。重新载入须交叉核验元数据、分片与校验值，检查全部 AdamW 参数步号及状态有限性。每次训练以完整更新为边界。
- 每个作业的 200、400 至 2000 步共十个候选，在相同 40 条验证请求与四种初始噪声上取全体结果。先取 160 项中任务成功数最多的候选。同分按原评价器的有效帧水平绝对误差和除以有效帧数升序，用整数分数比较。无有效帧时排在有有效帧者之后。再同分取较早步。成功仍要求八帧全部检出，且每一帧横、纵误差各不超过 2 像素。纵向误差另记，不临时改排序规则。
- 六个选点一起冻结，写下所有候选依据和选择文件的摘要。完成此步前不做测试或速度外推的模型推理。每个选择分别跑常规测试 40 条与速度外推 20 条，各配 101、103、107、109 四个采样种子。联合条件、只给首图、只给运动、同一划分向后轮换一条运动条件共四种模式。轮换取下一行，末行回到第一行，仍用原任务评分。方向全部相反，常规集合中一半还改变速度。外推集合均为速度 3，速度不变。
- 每个请求生成一次，不选最好种子。保留全部 uint8 的 9 帧 NPY，按候选或集合和模式分别无损打包。每份逐条 JSONL 记录成员摘要、原条件、可见运动、实际前向次数、裁剪前越界率、评分与失败。首帧保持原样，后八帧单独评分。程序复读 ZIP 每个成员核对字节。请求缺失或运行异常保留并停止提交该项，定位失败仍进入总分母。
- 总预算为 60 组验证、48 组留出评价。前者 9600 条，后者 5760 条，全部按每条 32 次速度计算。以下规模只表示预定工作，实际范围由每个提交标记、原件与独立复核记录决定。

## 同环境复做

Windows x86-64、CPython 3.12.16。复用了已安装好的 CPU 解释器和 Lab110 的十三个冻结 wheel。新建环境可照下面的步骤。所有运行目录都是独占的，请为复做选择尚不存在的目录。第一阶段只做预检。

```powershell
$run = '.references/my-video-run'
$lab = 'labs/112-video-generation'
py -3.12 -m venv "$run/cpu"
$py = "$run/cpu/Scripts/python.exe"
& $py -m pip download --no-deps --require-hashes -r labs/110-diffusion-transformer/requirements-cpu-win-py312.txt --dest "$run/wheels"
& $py -m pip install --no-index --find-links "$run/wheels" torch==2.9.1+cpu numpy==1.26.4 pillow==12.0.0 packaging
& $py -m pip check
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
& $py -B -X utf8 "$lab/b_cpu_preflight.py" --wheels "$run/wheels" --out "$run/pilot-v1"
```

下面只在要重做整项实验时运行。每个进程独立，示例使用串行，原件来自每阶段六个作业并发。不要将多进程的耗时相加称为用户等待时间。单次运行保留 5 GiB 磁盘与 1 GiB 系统可用内存余量，原件占用另计。安装依赖时需要联网，实验运行不访问外部模型。

```powershell
$names = @()
foreach ($arch in @('independent','coupled')) {
    foreach ($seed in @(11,29,47)) {
        $name = "$arch-$seed"
        $names += $name
        & $py -B -X utf8 "$lab/b_cpu_train.py" --pilot "$run/pilot-v1" --out "$run/training-v1/$name" --architecture $arch --seed $seed --until 2000
        if ($LASTEXITCODE -ne 0) { throw "Training stopped at $name" }
    }
    & $py -B -X utf8 "$lab/b_cpu_train.py" --pilot "$run/pilot-v1" --out "$run/resume-v1/$arch-11" --architecture $arch --seed 11 --until 400 --resume "$run/training-v1/$arch-11/step-000200.pt"
    if ($LASTEXITCODE -ne 0) { throw "Replay stopped at $arch" }
}
foreach ($name in $names) {
    & $py -B -X utf8 "$lab/b_cpu_matrix.py" --root $run --run $name --stage validation
    if ($LASTEXITCODE -ne 0) { throw "Validation stopped at $name" }
}
& $py -B -X utf8 "$lab/b_cpu_matrix.py" --root $run --stage select
if ($LASTEXITCODE -ne 0) { throw 'No frozen selection' }
foreach ($name in $names) {
    & $py -B -X utf8 "$lab/b_cpu_matrix.py" --root $run --run $name --stage held
    if ($LASTEXITCODE -ne 0) { throw "Held-out evaluation stopped at $name" }
}
```

## 已有结果和边界

实际训练 12,000 次更新，96,000 次视频呈现，768,000 次未来帧呈现。每架构每种子只选一个检查点。按三个种子重建 300 份不同轮次的训练排列和 30 份随机流状态，逐一核对两个架构的 600 轮数据顺序与 60 份检查点随机状态。种子 11 的两个新进程分别续跑 200 次更新，样本、损失、梯度范数和第 400 步状态精确相同。另用临时副本分别检查移除分片、损坏校验旁件、改变微批、改变步号、错误架构、错误种子、错误 Adam 步号，合计拒绝 14 次。预检 24 次与额外重放 400 次没有计入 12,000。[训练复核](part16-lab112-training.json)

[60 组验证](part16-lab112/validation-v1)与 [48 组留出](part16-lab112/held-v1)合计 15,360 段原始数组，491,520 次正式速度调用。每个请求均通过数组读取与已知首帧检查。独立从 ZIP 复核每个样本的摘要和全部未来帧的调色板掩码、框、目标、方向、前景和像素误差。对报告的裁剪前越界率做范围检查，未根据量化数组反推浮点越界率。122,880 个预测帧均未通过固定检测，位置误差无定义。对两种架构均没有成功的运动样本，无法据此判断时间卷积改善了运动质量。

[独立评分明细](part16-lab112/audit-v1)按组、家族、运动和采样种子保留，汇总见 [summary](part16-lab112-summary.json)。验证候选仅用于按预定规则选点。测试与外推额外按每个条件分别存四次采样的均值。三个训练种子的标准差使用样本分母 2，描述有限重复，不能推出自然视频泛化。两种测试的首帧来自相同十个组，不视为独立场景。

[补充诊断](part16-lab112-head-protocol.md)对 60 个检查点各做一次固定验证条件的额外生成，共 1,920 次调用。每个输出权重矩阵秩为 32。用完整 48 维投影核对时，每步速度最大坐标残差约 6.49×10⁻⁷，最后一步等式残差约 1.15×10⁻⁶，量化结果与原始验证样本逐字节相同。此处是对已观察失败的解释，未进行改变瓶颈宽度后重训的因果比较。[逐步读数](part16-lab112/head-v1)

训练、评分、输出层诊断和汇总脚本位于本目录，路径分别为 [training](part16-lab112-training.py)、[evaluation](part16-lab112-evaluation.py)、[head](part16-lab112-head.py) 与 [summary](part16-lab112-summary.py)。它们默认核验对应的仓库原件，检查特定结果和固定目录。若使用新目录，复核副本应改指新路径，保留旧证据。正式选择前先核对每个 run 的验证记录，之后再核其留出结果。输出层和汇总脚本的事后断言不能当成未来实验的通过条件。
