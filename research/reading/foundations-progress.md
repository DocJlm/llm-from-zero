# 基础资料阅读交接

2026-12-13 复核[数学第八、十章的末页及第 465 页](math-chapter-ends-20261213.md)。中文 PDF 的两处 404 前面能看到“习题”导航。固定文件树和英文稿两章末尾均未找到对应题文，未增加习题数。第九批记录误把“正交”读成了“正定”，已对照同版 Markdown、英文稿边注与 PPCA 论文更正。另用三个观测向量复算后验及平方马氏距离。

更新：2026-09-19。范围：七个指定 Datawhale 仓库。下载与目录分类不等于阅读。

## 第一批完成范围

- 固定提交树清单共 1,382 个文件；初始文本/Notebook/代码/许可下载 295 个，无失败。
- 额外补抓 Sphinx 导出的 `.md.txt` / `.rst.txt`：PyTorch 81 个、EGDL 18 个，现有本地下载合计 394 个。
- `foundations-001.jsonl`：15 篇独立教学正文全文与全部源代码单元已读。旧版 Python 四章；新版第 0–10 章。没有执行整本 Notebook，没有把输出图、截图、iframe 外部资料算作已检查。
- `foundations-inventory-reading.jsonl`：10 份项目/目录元数据和 16 个 EGDL 标题占位页，仅记 `non_tutorial`，不计正文完成数。
- `research/manifests/foundations-inventory.json`：所有文件的路径级分类、下载状态、67 个 PyTorch 源文档精确 blob 重复映射，以及外部未获取来源。
- `foundations-remaining-queue.json`：第一批后 235 个未读正文/代码/历史副本/PDF候选路径。历史生成副本需与新正文比较；候选数不是有效章节数。

## 容易遗漏的范围

1. 新版 Python 除 12 个主线 Notebook，还有 3 个 `talks/` Notebook、`homework/hw1.py` 与环境作业说明。课表还链接外部 Hydro 作业、代码风格 PDF、AutoML PDF、调试博客。两份 PDF 镜像按 blob SHA 记录重复，尚未下载。
2. NumPy 是入门完整 Notebook 加六个熟练 Notebook；还有 CheatSheet、两个配套 Python 文件和数据文件。不能只读 README 的详细目录。
3. Math for AI 是 100 个 `docs/ch*/` Markdown 文件，含独立习题；根目录约 47 MB PDF 尚未与 Markdown 对照。上游 AGENTS.md 只视为上游元数据，不是本项目指令。
4. PyTorch 有 58 个非空正文候选、8 个配套 Notebook、一个配置代码，以及 12 个需单独核对的历史 Sphinx 文字副本。旧版硬件页、transforms、深度学习基础等只存在于生成源归档；不能只抓 `.md` 后漏掉。
5. LeeDL 主要书稿在 release，而非仓库 Markdown。仓库有 17 个作业/暖身 Notebook 和 18 个说明 PDF，均须覆盖。已确定当前 release 为 v1.2.4：
   - 来源页：<https://github.com/datawhalechina/leedl-tutorial/releases/tag/v1.2.4>
   - 固定 PDF：<https://github.com/datawhalechina/leedl-tutorial/releases/download/v1.2.4/LeeDL_Tutorial_v.1.2.4.pdf>
   - 大小 141,945,163 字节，发布时间 2025-06-13；本批未下载/阅读。
6. EGDL 16 个章节归档已逐个检查，全部只有章标题和空 toctree，没有教程正文。记录为上游未完成，不能假装读完原书。

## 已识别的写法与技术问题

- 可取：用成绩管理系统反复迭代列表、字典、类和文件；先展示错误/重复劳动，再引入新概念；比较正确性后再谈性能。
- 本书应补：Notebook 与脚本输出区别、干净 Kernel、显式 UTF-8、with 管理文件、同位置复用与空输入边界、例子可组合的返回值。
- 旧版把读取全局变量说成必须 global；新旧字典资料说无序；旧版仍列 has_key 与错误的方法名；需纠正。
- 新版 7–10 章大量英文讲义，第 7 章有“待补充”；第 8 章把 CPython set 解释为列表桶并作过强 O(1) 保证；第 6 章追加示例实际使用 w、称 split 列表不存内容；不可照搬。
- 手工执行 7 组极小 Python 语义检查通过：全局只读、字典插入顺序、has_key 缺失、tuple 内可变对象、可变自定义实例可哈希、split 结果、负数及浮点 //。未训练模型，也未运行源教程的重型计时/GUI/eval 示例。

## 第二批完成范围

`foundations-002.jsonl` 新增 20 篇独立教学正文的全文记录：新版 Python 第 11 章、三个 talks Notebook、`hw1.py` 共 5 篇；Math 第 1 章三篇学习/术语正文、第 2 章引言、2.1–2.8、张量番外与 2.1–2.20 全部习题题干，共 14 篇；PyTorch 张量页 1 篇。习题题干已全文阅读，不等于全部证明和数值解答已完成。

另外读取 Math 的练习入口、2.9 书目与 Python hw0 指令，记录为 `non_tutorial`，没有凑入 20 篇正文。目前总计 35 篇全文教学记录、29 份非正文记录，所有记录对应源文件路径已验证。剩余队列为 212 个候选路径。

两个 Python 仓库的本地独立教学 Notebook 已读完，旧版 4 篇、新版主线 12 篇及补充 3 篇。v2 的 `hw1.py` 已读。PDF、外部 Hydro 作业、调试博客、图片和许可仍存在未检查项，不能据此称全部资料完成。

第二批主要发现：

- Python 面向对象第 11 章用断言推动实现很有效，但可变的 Fraction 字段不能随意用于哈希；类共享可变属性与实例重新赋值应分开解释。
- `hw1.py` 存在 `return 42` 的未完成题、未提供的 linter 和未定义的 bonus 函数；它是练习骨架，不是完整参考答案。
- 文本检测 Notebook 的验证准确率只用最后一批、保存加载路径不一致、只给前 100 行预测；不能当作已通过的完整训练流程。
- Math 的矩阵形状、原矩阵主元列、核与像、换基推导值得用于设计知识依赖；但张量番外公式和 2.5(b) 习题有明确问题，见 `foundations-technical-checks.md`。
- PyTorch 张量页的索引、reshape 和广播表述已对照官方文档相应段落；此核查不等于整个 PyTorch 教程执行验收。

## 后续队列

第四批继续 PyTorch 余下正文与 Notebook，再处理 NumPy 七个 Notebook 与配套代码、Math 第 6 章以后。v2 PDF/外部作业以及 LeeDL 正文 PDF 仍待获取/分页阅读，固定入口在上文。

本分工仅操作参考快照、清单和阅读记录；未训练模型、未修改网站或公开发布。

## 第三批完成范围

`foundations-003.jsonl` 新增 40 份全文教学记录：Math 第 3–5 章全部正文及习题题干 27 份；PyTorch 安装、自动求导、并行、硬件、训练流程到优化器的正文 12 份，以及完整基础 Notebook 1 份（Cell 0–29）。另有 9 份引言/书目/资源入口，单列 non_tutorial。

当前共 75 份 full_text_read、38 份 non_tutorial，113 个唯一路径。逐条验证了必需字段、固定提交、源文件存在、清单状态与队列排除，全部通过。163 个剩余候选路径仍包括未下载 PDF、历史副本和占位文件，不能作为章节总数。

本批发现：

- Math：满秩与行列式非零的条件写反；余弦函数族不能覆盖所有周期函数；投影/旋转矩阵有符号错误；sigmoid 分母误写减号；平滑不等于解析。每个问题都定位在逐篇记录中，未将翻译正文直接采纳为已校验公式。
- PyTorch：DDP 的 WORLD_SIZE/RANK/LOCAL_RANK 解释有误；KL 损失输入使用错误；验证循环缺初始化；初始化和优化器例子涉及 API/版本差异。基础 Notebook 求导前访问 grad.data 会中断执行。
- 写法上保留“小例子手算→逐步观察→抽象接口”的顺序，同时明确形状、设备、可变状态和实验条件。列出所有函数不等于解释清楚任务。

实际阅读了 PyTorch 官方文档中 KLDivLoss 输入/reduction、zero_grad 的 None 语义、DDP all-reduce 的相应段落，来源与范围记在 technical-checks。未安装 torch、未运行原教程重型训练、未检查图片或外链论文，未产生实测曲线。

## 第四批第 40 份正文检查点

`foundations-004.jsonl` 已保存 40 份新的全文教学记录及 1 份实质重复记录。范围是 PyTorch 第四至九章主线、配套完整 Notebook，以及 RNN、LSTM、Transformer、ViT、Swin 和图像检测。另检查了 4 个引言或占位文件，计入 non_tutorial。累计 115 份 full_text_read、42 份 non_tutorial、1 份 duplicate；字段、固定提交、文件存在与唯一路径检查通过，清单与剩余队列同步。剩余 118 个候选路径，不等于独立正文数量。

本次阅读发现会直接影响教学正确性的内容：U-Net 例子把训练集重复传给验证加载器；手写 MyLSTM 没有沿时间步递归更新隐状态；Embedding 放在 collate 内且未加入优化器；Transformer 的交叉注意力 Q/K/V 文字与代码相反，梯度累积在第一个 batch 就更新，尾部余数与调度步数也不一致；Swin 需重新区分 patch、窗口及投影前后通道数。其他具体问题、教学观察和课程映射保存在逐篇 JSONL，静态阅读不等于执行验证。

下一步读完 YOLO 说明、核对 Sphinx 历史正文，再继续 NumPy 与 Math。所有图片、Notebook 输出、外部资源和 PDF 缺口继续保留；没有运行训练或上传数据。

## 第四批第 53 份源文件检查点

又完成 MMYOLO 三篇正文、NumPy 七个完整 Notebook（共 2373 个单元）、速查表与两个配套 Python 文件。构建配置和函数属于同一个实验，路径数不能解释成独立章节数。Sphinx 历史稿新增 9 份重复映射，另有 5 份目录/占位文件。累计 128 full_text_read、47 non_tutorial、10 duplicate，185 个唯一路径已验证；剩余候选 91 个，主要为 Math 后半本、LeeDL Notebook/PDF 与 Python PDF。

PyTorch 历史导出 U-Net 的约 2 万行执行输出没有阅读全文；已去掉执行输出和图片，比较全部 528 行教学正文与代码，只有标题差异。FashionMNIST 导出修正图片为 28×28，完整差异已读；重复状态没有计作新增正文。

NumPy 的主要审校点：offset/strides 的单位是字节；广播输入通常不复制，但运算结果和临时数组可能很大；Iris 梯度更新与打印的 MAE 并非同一损失；t 检验不是正态性检验，置信水平和显著性水平不能混用；部分示例依赖旧 NumPy/Numba API。JAX 计时要同步、随机 key 要分开，CuPy 的跨设备复制与内存池回收要分别解释。仅实际阅读源单元，未运行巨型数组、训练或多 GPU 实验，也未检查图片/输出及外链。

## 第四批检查点：61 个已读源文件

累计 136 full_text_read、49 non_tutorial、10 duplicate。第四批包含 61 个完整正文/Notebook/配套源文件，不等同 61 个独立章节；NumPy 七个 Notebook 的 2,373 个 cell 全部源文本已读，输出、图片仍未检查。math-for-ai 第六章本地正文与练习已读，拓展书目只按入口记录。第 6.4.4 节及 6.46–6.52 公式在快照中缺失；6.6 的 Beta/高斯共轭说明错误；6.7 换元推导的积分限与自变量错误；6.5 线性反演与带噪后验混淆需原书核查。

剩余队列 81 路径：数学 42（含整书 PDF）、LeeDL 36、Python v2 的 PDF 3。继续数学第七章之后与 LeeDL Notebook；PDF、原图与外部练习均未计为完成。

## 第五批：数学剩余文本 39 篇

math-for-ai 本地 Markdown 正文与练习均已按实际范围读完；章节导语和拓展阅读按是否含独立推导/概念解释分别记正文或资料入口，不按标题机械计数。全组累计175 full_text_read、51 non_tutorial、10 duplicate。逐篇证据在 foundations-005.jsonl。

第7章QP对偶二次项漏负号；第10章中心化矩阵秩与特征值说明错误、PPCA后验协方差与异常判断矛盾；第11章GMM示例均值小数点/符号及权重错误；第12章对偶/仿射组合概念和凸包归一约束缺失。只做源文阅读与推导检查，未将示例日志/原图视作自有实测。

剩余40本地清单路径：LeeDL17 Notebook、1勘误与18 PDF；数学整书PDF1；Python v2 PDF3。另有LeeDL release主书、原图、外部练习与文献仍未检查。继续LeeDL Notebook。

## 第六、七批：完整 Notebook 与 PDF 作业

第六批完成 LeeDL 17 份完整教学 Notebook 与勘误，记录 foundations-006.jsonl。第七批 foundations-007.jsonl 完成 20 份 PDF 全文教学记录和 1 份课表元数据。PDF 逐页提取后分段阅读全文，另渲染核对关键公式、代码截图与图表；每份具体视觉范围写入 read_scope。

累计 275 个唯一路径：213 full_text_read、52 non_tutorial、10 duplicate。字段、提交、源文件存在及清单映射校验通过。本地原始队列只剩 math-for-ai 整书 PDF；另有已下载的 LeeDL release 主书 326 页、数学 PDF 518 页、外部练习和原图待处理，因此本组调研仍未完成。

值得用于教材的对照：RL 作业 PDF 的优势公式正确而 Notebook 文字错误；IG 讲义公式含输入与基线差、Notebook 遗漏；动量攻击的 PDF 公式与代码不一致；部分 ROC 图中的样本排序和累计表错位。新教程要在同一个小例子中同步核对公式、代码、输入输出与评测，不能只翻译论文名词。全部原作业曲线和耗时保留为引用结果，未做训练实测。

LeeDL HW9、HW14 的 Gradescope 题目和 HW13 的补充剪枝 Colab 未读；Python 外部 Hydro 作业/调试博客还待访问。PDF 获取只表示固定版本下载成功，不代表相关外链全部通读。

## 第八批：LeeDL 发行版整书

固定发行版 v1.2.4 的 326 页全文已逐页通读，包含前言、目录、20 章正文、书目及术语表；关键公式与图页另作渲染核对，实际页码写入 foundations-008.jsonl。其余图页仍未逐一视觉检查，没有运行书中训练。累计 276 个唯一路径：214 full_text_read、52 non_tutorial、10 duplicate。

主要审校点包括 Q/K/V 列向量约定与转置、因果掩码不能填 0、WGAN 的 Lipschitz 含义、DANN 梯度方向、MAML 元目标、持续学习 BWT/GEM 公式，以及历史 ChatGPT 参数量与训练方法的未知边界。模型压缩要区分参数减少与真实硬件加速；LS-Imagine 的单卡标题不能当完整训练成本，原表也不支持各任务效率全部最优。

下一步继续 math-for-ai 的 518 页 PDF，核对与 Markdown 的缺口、公式和图表；随后访问外部习题并明确无法获取的范围。

## 第九批：数学整书 PDF

math-for-ai 固定提交的 518 页 PDF 全文已逐页通读，131 页重要图表与公式另渲染核对，记录 foundations-009.jsonl。原始清单队列现在为 0；全组 277 个唯一路径，215 full_text_read、52 non_tutorial、10 duplicate，字段/路径/提交/清单校验通过。路径数不等于独立教程数。

PDF 与 Markdown 的缺口不是互补关系：6.4.4 同样缺失；第 391/468 页是第八/十章练习 404；第十一章多页只有公式与图，缺解释文字；多处坏图、原始 TeX 和公式截断。具体错误包括 Gaussian 密度指数少平方、QP 对偶漏负号、函数间隔与几何距离混淆、中心化矩阵 rank 不可能为 N、PPCA 固定后验协方差不能判断单个样本异常。没有把缺页或公式残缺补写为已读内容。

下一步核查 Python Hydro 作业、调试博客及 LeeDL 的 Gradescope/剪枝 Colab。既有 Notebook 输出图片与未列 PDF 图页仍未全部逐图检查，必须保留边界；没有训练、部署或发布。


## 第十批：外部入口核查（2026-09-19）

补读 HW13 所链接的 PyTorch pruning_tutorial 全部 51 cells 文字与代码，记录 foundations-010.jsonl；未执行。另见 foundations-external-access.md。基础组已有 278 个唯一路径记录：216 full_text_read、52 non_tutorial、10 duplicate。本地选定正文/PDF 阅读完成，不代表受限外部题库及所有插图完成。转入前四编知识依赖与两篇电脑/Python 入门正文制作。
