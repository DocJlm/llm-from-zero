# C3实际运行：TimeSformer张量路径和更新边界

2026-10-17，接续私有提交3f96da44b3aa6d2cd1091d669bd042acf647f2c9。30cb8f确认工作区洁净，原Goal active。固定TimeSformer提交a5ef29a7b7264baff199a30b3306ac27de901133，原论文/代码阅读不重复计数。

## 执行前材料与实际环境

b5ba0a在运行前生成规格、作者生成器、输入和独立预期四原件；0841ae再次确认四件SHA和首次目录不存在。预期只由标准库算术产生，两个JSON的actual_results=null保持。四件并非先单独提交再运行，本轮用工具输出的运行前SHA及程序内固定SHA形成冻结证据；后续随整批私有提交。

1af012只查环境元数据后发现缺einops。aa5cf1从官方PyPI取得0.8.1纯Python wheel，64359B、SHA919387eb55330f5757c6bea9165c5ff5cfe63a642682ea788a6d472576d81737，与官方元数据一致，安全解包到忽略目录；没有pip安装或改全局环境。manifest记录31个包文件、wheel及PyPI元数据。依赖源码没有通读，不增加“已读”数量。

实际执行环境是Python3.13.7、Torch2.9.1+cpu、隔离einops0.8.1、CPU单线程、种子1703。数值模型和标量优化采用float64；原索引函数及初始化保留其内部原始dtype行为。不是TimeSformer原2021软件环境。

原AST类体Mlp、Attention、Block、PatchEmbed、VisionTransformer保持不变，只跳过仓库顶层导入、registry和会自动加载权重的包装类。辅助trunc_normal和_ntuple函数体同样原样加载；旧torch._six.container_abcs映射到collections.abc。utils的itertools.repeat和vit的einops.repeat使用独立全局命名空间。DropPath概率全部为0，原分支自然使用nn.Identity，没有注入DropPath替身。

作者主动指定Identity归一化、零或恒等投影、坐标像素、CLS标签等条件，不能当成发布模型默认权重。小核心完整前向不等于预训练模型效果。原核心仍使用实际Conv2d、Linear、注意力softmax和einops轴变换；不是自己重写轴函数后只对自己的实现作比对。

原加载器只执行位置插值的两个if语句；测试累加器只执行update_stats，self为作者Torch状态容器；训练只执行更新分支，使用真实标量SGD；样本数只执行原表达式；序列化只执行原dump语句，对本次作者内存数据读回。没有执行完整训练/测试入口、媒体解码、分布式通信、预训练加载、网络API或GPU作业。

## 首轮结果

6da5e2终态exit0：11个正常合同T01—T11、2个指定限制O01/O02全部符合冻结预期，共512个标量/结构叶子核对点。首轮目录labs/107-video-time-evidence/results/timesformer-c3-first-v1共15文件、57277B：13份逐例结果、完整汇总和report。report为21631B、SHA8c6d4af7043129210a9e4195553f7eca11e64c69a84cebd6fd12c14d33f975f6。7646c5读取了报告、关键实际输出及原异常。不存在失败后修改预期的过程。

| 案例 | 原始执行路径与实际观察 | 边界 |
|---|---|---|
| T01 | 原PatchEmbed的Conv2d；BT=6行、每帧6块、T3/W3，36个块和均匹配 | 作者编码像素，不是真实图像识别 |
| T02 | 两视频、三帧、2×3空间网格；前向截获2×19×4全部值匹配，最终两行CLS均107/108/109/110 | 两层核心、MLP/注意力输出零、dropout0 |
| T03 | pos_drop后给六行CLS加0/1/2/100/101/102；x[:B]取0和1，第二最终CLS108/109/110/111 | 人为扰动对照；不能说默认视频内容串线 |
| T04 | 匹配模块顺序ModuleList、Block、Block、Block；三层temporal_fc权重/偏置非零数全0，空间QKV均非全0 | 检查构造后初始化，没有checkpoint覆盖 |
| T05 | 原divided Block的时间输入4×3×2、空间输入6×3×2；第一视频CLS18/36，全部28个输出数值匹配 | Q/K零、V/投影恒等、MLP零、Identity归一化 |
| T06 | 原joint Block输入2×7×2；第一CLS101/7及202/7，全部输出匹配 | 与T05同一作者输入，非模型优劣测评 |
| T07 | 2×2→3×2：原前向位置0/1/0/1/2/3；原加载语句0/0/1/2/2/3；时间10/20→10/10/20 | 只执行插值，不下载/加载checkpoint |
| T08 | 原索引函数视图[0,255]/[248,503]/[496,751]；原采样网格0/36/72/109/145/182/218/255；越界先clamp后long | Torch编号帧，不是PyAV实解码/PTS验证 |
| T09 | 原update_stats得logits和[2,0]、clip_count3；softmax均值A=0.3648387987415557，选择另一类 | 作者反例，未执行任何基准视频 |
| T10 | 10微批、窗8：只在第8次更新，w=0.1；尾梯度−1.8、后两次loss0.405 | 实际标量优化器执行，不是视频模型训练 |
| T11 | 原CPU日志计数式对Tensor[2,3,4,2,2]得3，对list[Tensor]得2 | 只执行表达式，不启动TrainMeter |
| O01 | 新增未参与loss参数，在整窗梯度除法得到TypeError；消息含NoneType，optimizer尚未step | 指定限制确实发生，不等于训练功能通过 |
| O02 | 原pickle.dump后读回两份[1]，两者形状[1]，实际preds本应[1,2] | 只反序列化本次作者生成的内存字节 |

对浮点参考采用atol/rtol各1e-10；整数参考要求数值精确，字符串/布尔精确。原输出完整保存，不把展示小数回填成手算分数。核对器允许实际输出附加原异常消息；期望字段全部逐一检查。核心函数不接收expected、不读文件；冻结输入只指定案例参数，预期由核对器独立比较。

## 来源阅读和保留

本轮765c01完整复读vit.py；25e017及前序0fc133、1af012、cf3c1c、46becd定点复读vit_utils、helpers、decoder、meters、train_net和test_net采用路径。都在已有全文/局部范围内，没有把重读登记为新文件或增加原2931行去重阅读量。原阅读台账的executed=false保留其当时状态，实际执行增量在本记录和C3报告。

report记录8组原AST片段的源路径、行范围和AST摘要：vit五类39—305；utils24—55、57—75、78—83；decoder10—27、30—58；meter86—119；resize170—177、180—183；train102—116与164—167；test131。没有把整个文件或未执行分支说成全部运行。原22源码/2元数据、31包文件/wheel/PyPI元数据均核SHA后才加载，共57缓存文件。

707730另执行三次CLI保护入口：已有输出、结果根外路径、python -O，均exit2。未重跑13案例，首轮15文件字节/SHA保持，拒绝目标没有生成。原命令与stderr见video-timesformer-c3-cli-check-v1.json。

## 教学采用与下一步

7c2ba4把CLS来源对照、两种空间插值、divided/joint手算、初始化遍历、预测保存、标量尾窗/None梯度和日志轴补入5.3—5.10。5.1—5.11原段在8ddd4d复读，5.12—5.20在47621a全文复读，5.21—5.28在3b6841全文复读；后续完整第5节作者审校另存记录。不把仅静态检查称浏览器或全章验收。

C3有限合同完成。完整模型的标签表、预训练权重、数据拆分、训练配方和资源评价进入D设计；默认不执行权重/数据下载或付费GPU。第6/7节独立候选需随整章整合，第8节六解答、交互与正式1611仍待制作。无新代理；新论文/Datawhale通读均0。A/B/C1/C2、Video-MME/TALL及语音历史结果均不重跑，原C2首轮失败继续保存。全书Goal保持active，仓库维持私有。
