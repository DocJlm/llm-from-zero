# 从下载的程序生成一份计划，再核对一处引用

2026-12-12。[此前逐页核对](family-downloads.md)找到三页共七个已写入正文、在对应页面的 ZIP 里找不到的扩展脚本。三个页面现在都提供一个 158,481 字节的补充包，含这些程序、随它们读取的固定输入、辅助代码、相关设计与许可。解压后从 `START.txt` 可以直接找到六条 CPU 命令。[归档成员与摘要](multimodal-plan-archive.json)

| 教材入口 | 从包内执行的操作 | 可以据此核实的结果 |
| --- | --- | --- |
| [Lab112 视频生成](../../docs/zh-cn/labs/video-generation.md) | 画四张原始图，做八张预处理图，编排 SVD 图生视频、CogVideoX 文生视频与图生视频 | 三个路线各 32 条，96 个请求编号各异。请求状态均为待执行。 |
| [Lab113 统一多模态](../../docs/zh-cn/labs/unified-multimodal.md) | 对固定场景运行七组数据及评测检查，分别生成训练和模型评测计划 | 训练计划列出 12 次作业。评测计划有 6 条预检、1,440 条正式请求。生成的评测清单与既有清单相同。未执行这些模型作业。 |
| [Lab114 多模态证据助手](../../docs/zh-cn/labs/multimodal-evidence-assistant.md) | 从两张原创表格图与两段纯音构建材料，再核对图像区域、音频帧及错误输入 | 四个原件生成十个视图，资产目录与原有目录的 SHA-256 相同。49 项定位检查通过。 |

两段音频均有 32,000 个单声道 PCM16 采样点，采样率 16,000 Hz。每秒按从非正值进入正值计数，第一段前后各 400、2,000 次，第二段顺序相反。交换前后两段的原始采样字节也恰好对应。本包中的这两段纯音来自 Lab104。Lab114 的两段 Huihui 讲解仍按[各自的分发记录](huihui-distribution.md)处理。

检查点选择再用四个可手算的例子核对比较次序。最弱任务成功率相同时才比较三个任务的均值，两个指标都相同才用重建误差，最后取较早步数。分别将请求数、格式有效数和可算误差数从 96 改为 95，程序三次都拒绝比较。这些是构造的指标，不代表训练成绩。真正选择一个检查点需要准备该训练条件下的十份验证结果，现有选择程序逐个核验传入的候选，调用者还需核对十个计划步数是否齐全。传入空验证目录时产生失败记录；给模型审计器空源码和权重目录时也产生失败记录。[比较用例](multimodal-selection-cases.py)

复跑时从生产页面下载 ZIP 与摘要文件，到新目录执行包内命令。运行环境为 Python 3.13.7、PyTorch 2.9.1+cpu、NumPy 1.26.4、Pillow 12.0.0。[普通站回执](multimodal-plans-normal-replay.json) · [本地 Pages 分包回执](multimodal-plans-pages-replay.json) · [复跑程序](multimodal-plan-replay.py)

普通站直接提供或链接 187 个 ZIP。逐个下载后，1,096 份 Markdown 或许可文档中的 801 处相对文件引用均能定位。110 个实验页中可映射到受 Git 跟踪文件的仓库路径与简短 Python 命令涉及 358 个不同脚本、365 组页面与程序关系。每组都在该页所链的 ZIP 里找到相同字节。这个范围只计算匹配到的 Python 文件，外部权重、环境与嵌套归档另计。[下载清单](multimodal-plans-downloads.json) · [各脚本的位置](multimodal-plans-programs.json)

两种本地构建各检查了 546 个目录页面、12,949 处本地正文链接，其中 10,079 处指向具体段落，671 个查询前 16 位相同。三页在 320 与 1280 像素宽分别点击下载，两版共 12 次。618 项项目测试通过，两版构建均提示部分块超过 500 kB。两份新读者包从源码重新打包后与交付文件逐字节相同。[页面与程序核对](multimodal-plans-coverage.json) · [浏览器](multimodal-plans-reader.json) · [搜索](multimodal-plans-search.json) · [本地分包](multimodal-plans-stage.json) · [重复打包](multimodal-plans-pack-rebuild.json)

维护者可在本地生产预览下，将站点根地址与输出 JSON 路径传给 `research/first-edition-review/multimodal-plan-replay.py`。在 Windows 中可通过 `--python` 选用安装上述依赖的解释器；脚本对 HTTP 字节进行校验后创建临时解压目录。复跑仅产生本地实验文件。
