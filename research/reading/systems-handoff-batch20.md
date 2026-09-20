# 第20批交接：Agent评测器完整主链

2026-09-19。固定hello-gpu提交`9abf09618682c9c65ad5dfe288ceb9fa06a8e315`。20条在`systems-batch20-gpu01–07.jsonl`，18条full_text_read和2条导航/non_tutorial；没有新增独立文章。累计770条、251篇独立正文，2734份下载SHA均通过，剩余队列2244。没有执行上游代码、GPU、API或安装依赖。

完整阅读：chapter1最小HIP/Torch示例；chapter14 baseline、calibrate、compare、evaluate 414行、worker 1722行、task_spec 1228行、source_policy 1132行及两测试137/686行；chapter15 fixture和README；chapter17 selected；Agent包入口、LLM封装和全提示词。

可借鉴的设计：v2声明式tensor/shape/dtype/初始化域；冻结reference/合同SHA；reference/candidate/incumbent隔离tensor与输入快照；每次输出毒化、finite/alias/contiguous/input不可变检查；整数精确对照；分配和验证排除在event计时外；交替配对后用样本改进率中位数；原始结构化轨迹独立于LLM报告。

静态疑点与界限（未动态复现）：

- source_policy明确自述不是安全沙箱。candidate host入口L723–736没有遍历或禁止非jit decorators，而reference L1118明确禁止；不能沿用“已阻止所有Python副作用”。除法幅度估算L83–84在小分母时也不是保守上界。
- evaluator子进程env/cwd/cache隔离不等OS权限隔离。外层pipe有界，worker内部StringIO无同等上限。内存份额仅约束Torch allocator，预算公式不覆盖所有临时算子和库workspace。
- return ABI预分配改写empty开销，是约定kernel成本；每次poison在event前，仍会影响缓存物理状态。少量同shape种子不是任意shape证明。
- reference接口与finite通过不证明其数学定义正确；仍需手算/独立微型oracle。mock tests不是GPU运行证据，测试没有覆盖上述decorator与小分母静态边界。
- calibration两倍样本最大噪声不是置信区间。fixture固定1%门槛没有本次校准证据，旧兼容v2无dimensions/preflight SHA。
- llm.py默认enable_thinking=false为供应商相关字段，非法EXTRA_BODY静默回退；env parser不处理dotenv引号；无显式API时长/token/费用预算。selected docstring写warps4但实际调用依赖Triton默认值。

下一批继续Agent agent/tools/intake/measure及相关runner；之后完成硬件基础支持代码与剩余应用正文。所有教学结论都保留版本及验证范围。
