# 1207 Triton 实际阅读台账

2026-09-20，本轮限定研究已完成。上游仅缓存于 `.references/training-systems-triton/`。未运行上游模块、Triton interpreter、GPU、模型或 benchmark；AST 只用于找函数行段。

固定主版本：官方 Triton `v3.4.0`，提交 `c817b9b63d40ead1ed023b7663f5ea14f676f4bc`。PyTorch `v2.8.0` 的版本文件为 `3.4.0`，但 CI pin 为 `11ec6354315768a85da41032535e3b7b99c5f706`，**两提交不相同**。本文研究官方 3.4.0 发布源码，不宣称它与 PyTorch CI pin 逐字相同。来源 URL、字节与 SHA 见 acquisition.json。

## 已读

| 材料 | 实际范围 | 具体观察 |
| --- | --- | --- |
| Triton 2019 MAPL 原论文，官方 Harvard PDF | 10 页全文，正文第 1–8 页、参考文献第 9–10 页；图 1–11、表 1、Listing 1–8 均看过页面图；本件无附录 | 历史 Triton-C/LLVM IR 不能冒充现代 Python/MLIR；可继承 tile 抽象及布局、存储、同步的分工。原图是在 GTX1070 与当时库版本下的特定任务，不是新测性能。 |
| `python/tutorials/01-vector-add.py` | 全文 1–135 行 | program id 决定区间，mask 保护 load/store；wrapper 缺全面形状/stride 合同，末尾会真正运行基准，不应直接 import。 |
| `python/tutorials/02-fused-softmax.py` | 全文 1–236 行 | 持久 program 可跨行循环；补齐 lane 要用负无穷参与 max/exp，而非默认任意值；官方数学搬运表的单位与末尾 JIT 评论需单独纠正。 |
| `python/tutorials/03-matrix-multiplication.py` | 全文 1–443 行 | M/N 环绕加载与输出 mask 分工；K 尾块填零；FP32 accumulator 最后转 FP16；自动调优与 stride 缓存键有边界。 |
| `python/triton/testing.py` | 1–190、244–418 行连续阅读；其余只 AST 函数目录，未读 | do_bench 默认 mean；先 1 次调用、5 次估计，再按时间算 warmup/repeat；图表 CSV 没保留逐次时间样本。 |
| `python/triton/runtime/autotuner.py` | 全文 1–477 行（258 为空行） | 缓存未命中会遍历候选并反复执行，选完另做实际一次；复位/恢复 hooks 有特定对象范围，不是通用状态回滚。 |
| 3.4.0 README / LICENSE | 全文 1–275 / 1–23 行 | 主线支持 Linux、NVIDIA CC8.0+、AMD ROCm6.2+；CPU 当时 under development。保留 MIT 版权说明，不能将本机 CPU 手写参照叫实际 Triton 后端测量。 |
| PyTorch 2.8 两个 Triton 版本/pin 文件 | 各 1 行全文 | 版本相同不等于固定提交相同。 |
| 3.4.0 发布页 | 定点读版本、提交及部分 highlights；非所有 PR | 提交从官方 release HTML 完整链接核出。 |
| 当前 3.8.0 发布页 | web 提取 131–250 行中的版本、前端、后端、安全分析器与平台概要；未读全发布说明或逐项复核 PR | 最新入口已超出 3.4；Gluon、描述符、分析器演进不自动纳入 1207。 |
| `python/triton/backends/driver.py` | 全文 1–53 行 | 默认基准路由由backend提供，不能只看autotuner签名猜测执行。 |
| `third_party/nvidia/backend/driver.py` | 733–756 行；其他仅AST目录 | NVIDIA默认do_bench；256MiB缓冲触碰在基准之外仍有成本，不当作精确物理缓存状态证明。 |
| `python/triton/runtime/jit.py` | 547–619、700–710 行；其他仅AST目录 | warmup=True跳过用户kernel启动分支，编译/环境不因此免费；与benchmark预热区别明确。 |
| `python/triton/language/core.py` | 1609–1655、1994–2045、2092–2151、2166–2216、2600–2651 行；另少量rg命中不计全文 | program id、grid数、dot精度选项、mask/load/store、归约接口；不宣称已经审完semantic lowering或所有类型规则。 |
| `python/triton/language/standard.py` | 50–61、165–188、258–290 行 | softmax调用链、max提升窄类型、sum类型选择；原创FP32工作dtype须明确。 |
| `python/triton/language/math.py` | 8–45、94–100 行 | exp支持类型与调用接口；近似exp误差不能由数学公式或CPU参照证明。 |
| `docs/getting-started/tutorials/grouped_vs_row_major_ordering.png` | 整张图静态查看 | 9+81与27+27是图示首9输出的数据块复用关系，不是本次DRAM事务实测。 |

论文先读 web PDF 提取文本第 1–7 页连续覆盖，随后读本地提取的第 8–10 页；另外逐页查看 10 张 1600 像素渲染页面。图 8/10/11只读坐标、图例、条件与趋势，不从像素反推没有公开的原始测量数组。

## 既有资料去重

本轮全文读 `systems-handoff-batch08.md` 1–26、batch18 1–16、batch19 1–13、batch20 1–18、batch27 1–14 行，继承 hello-gpu/相关 Datawhale 阅读中有关输出毒化、finite、计时复位、历史来源与缓存证据的教训；没有重新通读其全部 Notebook/源码，也不新增这些文章的独立已读计数。初始广泛 rg 输出截断仅作盘点，不作阅读完成证据。

## 论文逐页观察索引

| PDF页 | 已读内容与采用边界 |
| --- | --- |
| 1 | 摘要/动机、图1及来源许可。图的硬件/库/shape不可抹去，原图强度单位也不直接搬成本书新数据。 |
| 2 | 图2、Listing1与贡献。编译/调优/benchmark为不同环节；历史指针写法需独立验证。 |
| 3 | 相关工作与Triton-C语法、Listing2/3、broadcast引入。只借块级抽象，不重教旧语言。 |
| 4 | broadcast续、图3、Listing4/5、IR结构。抽象程序自动并行不等于设备单线程；打印mask不等于load/store实际使用mask。 |
| 5 | SSA/PSSA、图4、Listing6/7、预取。归约/分支与越界保护属于明确语义，不是编译器自动猜用户意图。 |
| 6 | 图5/6/7和RAW/WAR方程。分块层次、合并访存、同时存活区与同步分工，不能混成一个大BLOCK速度定律。 |
| 7 | 调优、数值条件、图8/9。有限候选穷举与特定shape库比较；小M/N的并行度问题不能靠语言名称消除。 |
| 8 | 表1、图10/11、Listing8、结论致谢。指定卷积算法对比与融合示例不推广为任意工作负载速度。 |
| 9 | 参考文献1–32与第32条续接；只读引用条目，不计它们的被引原文已读。 |
| 10 | 第32条续及33–48；文件到参考文献结束，没有附录。 |

本轮约定范围已经读完。GPU执行、CPU三组参照实现、现代编译器后端与各PR的验证均不在本轮完成范围；后续是否实施由根代理单独分配。design.md是预设计，不能当结果报告。

获取障碍如实保留：GitHub API tag 请求返回 403 rate limit，改读官方发布 HTML；`pdftotext` 不可用，但已成功用现有 pdftoppm 渲染，随后用 bundled pypdf 提取文本。最初尝试 fitz 未安装，未安装新依赖。以上均不涉及 GPU/模型执行。
