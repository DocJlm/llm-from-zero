# 1617 · Lab113 的 CPU 复做与证据

2026-12-09。只执行 [Lab113](../../labs/113-unified-multimodal/README.md) 的原创 B。使用原来的 [12 项计划](../../labs/113-unified-multimodal/results/b-plan-v1/jobs.jsonl)、[数据清单](../../labs/113-unified-multimodal/results/data-v1/manifest.json)、[网络与 DDIM](../../labs/113-unified-multimodal/b_unified_experiment_v1.py)、[评价](../../labs/113-unified-multimodal/data_eval_v1.py)与[完整 R 资格](../../labs/113-unified-multimodal/B_SELECTION_ADDENDUM_V1.md)。原版计划中的 not_started 记录生成计划时的状态。C 的 1,446 个 Janus 请求、单卡与多卡运行没有在这里执行。没有取得或再分发第三方模型权重。

## 先查输入和计数

[预试](part16-lab113/preflight.json)复核 672 条规则输出，四个生成种子 11、29、47、83 在列表中依次对应暗、亮、暗、亮。只改左上角一个背景像素的红通道，G 增加 39 通过、40 失败，E 增加 2 通过、3 失败。完整表示可区分训练、验证、测试各 192、48、48 对亮暗图，消去亮度后逐对相等。预试另有 20 步和 20 次单请求预测，只用于估算耗时。

[训练复算](part16-lab113/training-audit.json)按训练种子与全局步号重新派生随机流，独立从任务池抽出索引，逐条对照全部 192,000 个请求编号。每个任务每组呈现 4,000 条。问答池共有 1,536 个请求，种子 11、29、47 实际抽到的不同编号分别为 1,414、1,417、1,412。原始日志没有逐条保存训练噪声张量，编号核对不证明全部噪声逐字节一致。

每个状态都检查 profile、协议、参数、两份矩、数值有限性和更新次数。到第 2,000 步，共享主干的文本输出层只更新 500 次，时间嵌入和图像输出层各 1,500 次。独立版有 144 个参数张量各更新 500 次，另外 12 个从未用于对应任务，没有 AdamW 状态。两个新进程各重跑 201 至 400 步，逐步核对除耗时外的日志，比较整个第 400 步状态的张量字节与非张量字段。额外的 400 步单列。

## 谁能进入测试

[验证](part16-lab113/validation-audit.json)覆盖 120 × 672 条。每组十个点，从 200 到 2,000，步长 200。每点用原始 load_candidate 重算评分，另检查文件所在作业、路径、步号、代码与原始数组的身份，再调用补充选择器的 eligible_key。96 张 R 均可评分才继续。12 组[选择文件](part16-lab113/selection.json)冻结于 2026-12-09 09:24:36 UTC，SHA256 为 `4d6b2096c63be0fa5ecfb32ddc6cdfd8506d19faaabdd0accc7309ac06878930`。第二条标准库路径重算每个排序键并核对 12 个选择。测试开始时间逐份晚于冻结时间。

验证的 34,560 张图都在前景数量检查失败。Q、G、E 的最小成功率均为 0，三者均值的先后完全由 Q 决定，若再平手才比较重建误差和步号。选出结果不表示图像能力达标。

[测试](part16-lab113/test-audit.json)有完整条件、去源图、去文本各 8,064 条。原始 predict_one 仍一次处理一条请求，用原来 32 个时刻。批量脚本改变了归档格式，把同一目录每张图的 16 × 16 × 3 个 float32 按 HWC 顺序连续存入 raw.f32le，逐条记录字节偏移及 SHA256。标准库重读 120 + 36 份文件，校验原始数据、越界比例、舍入及裁剪的结果、前景数，调用原评分器重算全体逐行指标。普通请求共 104,832 条，其中 59,904 个问答、44,928 张图。另有 12 次明确编排的先画后问，各含两张图和八道问题。24 张图均不可解析，96 个引用的真值全部缺席，条件准确率为 null。

## 失败发生在哪里

[补充复算](part16-lab113/diagnostics.json)确认 288 条验证图像请求和 288 条测试图像请求的初始噪声种子互不重叠，核了混合任务 24 张浮点原图及其整数输出。完整条件下重建、生成、编辑的前景数量范围依次为 28–220、32–222、23–218，均超过 16。去源图后每类属性只给一种答案，各组颜色、亮度、位置、花纹依次答对 32、48、24、48 道。

选点完成后另记六条完整采样轨迹。以共享、原亮度、训练种子 11、左上纯红、生成种子 11 为例。第 999 时刻的累计系数约 0.00004036，固定当前带噪状态，干净图估计随噪声预测变化的系数绝对值约 157.4。第一次估计的 768 个通道值中 734 个越界。到第 32 次调用，仍有 158 个低于 0、151 个高于 255。六条轨迹最终的浮点字节全与原始记录相同。该例能定位转换成整数之前已有越界，不能仅凭放大系数推断唯一训练失败原因。未更换求解器、阈值或重新选点。

## 如何复做

从完整仓库根目录执行。原 CPU 协议检查 Python 3.13.7、torch 2.9.1+cpu、代码与数据身份。Windows 内存读数借用 Lab110 的进程计数器，需保留相邻实验目录。正式数据存于 [part16-lab113](part16-lab113/)，不要覆盖。示例用新目录串行重跑，首条只做预试。实际制作并行执行独立单进程作业，每进程张量计算单线程，12 次训练函数各约 139–152 秒，观测到的最大单进程峰值工作集为 301,912,064 字节。各作业耗时有重叠，不可相加当作并行墙钟时间或迁移到其他硬件。

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$lab = 'labs/113-unified-multimodal'
$out = '.references/my-unified-cpu'
if (Test-Path -LiteralPath $out) { throw '请选择新的输出目录' }
function Invoke-UnifiedCpuRun {
  python -B -X utf8 @args
  if ($LASTEXITCODE -ne 0) { throw '保留现场并检查错误' }
}
Invoke-UnifiedCpuRun "$lab/b_cpu_preflight.py" "$out/preflight.json"
$jobs = Get-Content -Encoding utf8 "$lab/results/b-plan-v1/jobs.jsonl" | ForEach-Object { ($_ | ConvertFrom-Json).job_id }
foreach ($job in $jobs) {
  Invoke-UnifiedCpuRun "$lab/b_cpu_train.py" $out $job
  Invoke-UnifiedCpuRun "$lab/b_cpu_evaluate.py" $out validation $job
}
foreach ($job in 'shared-full-seed11','separate-brightness_blind-seed47') {
  Invoke-UnifiedCpuRun "$lab/b_cpu_train.py" $out $job --recovery
}
Invoke-UnifiedCpuRun "$lab/b_cpu_evaluate.py" $out freeze
Invoke-UnifiedCpuRun "$lab/check_outputs.py" --root $out --validation --write "$out/validation-audit.json"
$lock = (Get-FileHash -Algorithm SHA256 -LiteralPath "$out/selection.json").Hash.ToLowerInvariant()
foreach ($job in $jobs) {
  Invoke-UnifiedCpuRun "$lab/b_cpu_evaluate.py" $out test $job --selection-sha256 $lock
}
Invoke-UnifiedCpuRun "$lab/check_outputs.py" --root $out --write "$out/test-audit.json"
~~~

[训练复核程序](part16-lab113-training.py)、[失败诊断程序](part16-lab113-diagnostics.py)和[打包程序](part16-lab113-bundle.py)面向仓库内既有归档。读者包的[清单](part16-lab113-bundle.json)列出 176 个成员及每个成员的文件摘要。它含三种测试条件、选点摘要、混合引用与两份原创检查点，完整训练和验证文件留在私有制作仓库直至整书验收。
