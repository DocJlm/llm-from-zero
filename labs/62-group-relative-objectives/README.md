# Lab62：组相对目标、标准差和长度分母

这个实验枚举同题四份回答的所有81个有序组，用独立的15种计数组核对结果。两参数控制A/B/C分支，后续确定性输出到EOS。它检查数学目标与统计分母，不训练语言模型。

Python 3.12，只有标准库。仓库根目录运行；不要启用 `-O`、`-OO` 或非零 `PYTHONOPTIMIZE`，两个入口会在导入数值模块和创建输出目录前明确拒绝这些模式：

```bash
python labs/62-group-relative-objectives/run_lab.py --output-dir labs/62-group-relative-objectives/outputs/my-run
python labs/62-group-relative-objectives/verify_saved.py labs/62-group-relative-objectives/outputs/my-run
```

输出须为仓库内尚不存在的目录，已有目录拒绝覆盖。只核已有参考结果：

```bash
python labs/62-group-relative-objectives/verify_saved.py labs/62-group-relative-objectives/outputs/cpu-formal-v1
```

## 固定条件

- 旧分支概率为(1/4,1/2,1/4)，长度含EOS为(2,3,5)，奖励(1,0,0)，每题G=4。
- 两个事先指定的位置分别取旧概率与(5/16,7/16,1/4)，不是训练迭代。
- 统计量和旧组测度固定。样本std之后加1e−6；另列总体std/LOO/长度诊断。
- 主配方结构都设beta=0。原始GRPO的KL、DAPO完整过滤和dual-clip不冒充已复现。
- 核心[4,5]含PAD，真实EOS入长度；prompt不入目标。合成长度元数据只检查统计与mask身份，不计算mask后loss。

比较三结构时同时改变多个条件；单因素解释看七项隔离诊断。完整有限分布的每组概率不同，不能把81组平均成等权。

## 已保存参考结果

首次正式运行通过28项：25项数学合同，3项存储合同。4个固定中心差分坐标，最大误差约1.47e−11；0自动求导、0优化器、0critic、0随机rollout。相对/绝对路径保存核验均通过。

逐回答长度均值的梯度为(161/2560,−59/1280)，与真实梯度(3/16,−1/8)不平行。全组随机token分母也在本固定例子中改变期望方向；这不是所有随机分母都会改变方向的定理。

固定批流表示24份回答/78token生成量，其中8份/25token保留。程序只读合成记录，不调用模型。响应/token账不是GPU时间。

## 文件

- fixture.json：批准设计的原字节。
- mechanisms.py：有序组、逐token目标与解析梯度、动态流/长度元数据。
- oracle.py：独立多项计数组、精确分数和4个差分坐标，每进程缓存。
- checks.py：25项数学合同，逐字段核中间结果。
- protocol.py：来源、schema、阶段保存和最后3项存储合同。
- run_lab.py：首次运行入口。
- verify_saved.py：唯一读回入口，分别输出原生成来源与当前核验工具身份。

report.json保存25项数值完成状态；storage-checks.json绑定原报告、最后3项和第7阶段。两者共同证明28项通过，不能只取一个字段冒充全部验收。stages目录保留7份完整阶段快照；发生异常时保存已经形成的阶段与部分记录，不伪造未完成数组。快照不是训练恢复点。

保存核验在新进程会重算同样4个差分坐标。它是重建已有机制的审计，不是新配方或新训练。原报告不回写；生成源码若变更，须保留受审的原版本，不能自动接受未知映射。

当前入口已修复优化模式保护和存储阶段部分记录的即时保留。`cpu-formal-v1` 的原 protocol/run/verify 字节保存在 `archived-source/cpu-formal-v1/`；旧报告通过固定旧 run-plan、完整六来源/四 provenance 及准确归档字节核验。当前 driver 对应新的维护 run-plan，不能用旧计划静默接受新源码。两套身份都使用同一 CLI，未另设长期并存的旧入口。

原正常数值运行不变。维护检查只重建旧结果一次，并做两个优化模式拒绝、一个存储单元受控后续失败；后者实际保留了正例、前两拒绝变体、当前第三变体与已开始/完成计数，没有重跑整段数值生成。当前 driver 的全新生成流程未在这次维护中重新执行。旧 numerical-freeze 的三个 live 源路径改版后，应使用 `research/reading/grpo-course-maintenance-check.json` 的精确归档映射核其历史字节，不能声称旧原地冻结检查仍适用。

## 不包含的实验

没有检验真实长回答增长、熵坍塌、准确率、泛化、遗忘或硬件性能；没有导入Oat/verl，也不下载权重、数据或调用API。0更新不能产生收敛曲线。研究设计与真实阅读范围见 research/reading/grpo-course-*。
