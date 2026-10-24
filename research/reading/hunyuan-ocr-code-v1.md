# 混元OCR采用源码：图像位置与并行草稿

2026-10-24，父580efe5d，Goal active。上一批原文研究已实际落盘并私有推送，本轮继续采用源码和小CPU合同；正式333内容+7导航未改。Lab150完整设计/代码和视觉OCR正式页仍待完成。

## 阅读与版本

固定OCR仓库1ef4179e、HF tencent/HunyuanOCR 47644ecc、Transformers50e35cc0。19份文件全文、旧modeling一份按三个范围部分读，22条阅读事件/20个唯一文件，详[hunyuan-ocr-code-files-v1.jsonl](hunyuan-ocr-code-files-v1.jsonl)。新增39缓存文件不代表39份全文阅读；生成版modeling全文与modular未读分开，不给重复或外链论文/Datawhale信用。

原生训练入口实际从transformers导入HunYuanVL，不用仓库那份旧modeling。环境没有升级：torch2.9.1+cpu、transformers4.57.3、tokenizers0.22.1。核读新的固定源码和执行选定方法，不等于在此环境完整加载新版框架或发布模型。

## 已核机制及其教学用途

1. 图像构造器的legacy max_pixels覆盖旧size值；当前1.5得到4096²像素预算。16×16块按行主序排列，2×2 stride卷积/GELU/1×1卷积/线性做学习压缩，配前后RMS。行分隔与图首尾也占序列：2048²对应4,162占位，4096²为16,514，不能只数合并后的64²/128²网格。学习位置网格的max_image_size2048不是此路径的输入硬上限。
2. 图像宽/高/图序号与文本轴各有含义，行末分隔也有坐标。原生方法在整个batch递增图序号；单独与第二批行位置不同，不能直接说原生批处理与按样本打包位置完全一样。
3. 原生[recomposition_frequencies](https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/models/hunyuan_vl/modeling_hunyuan_vl.py#L161)对每段长度乘2，仓库旧版重复分段列表。head128/四段16的实际CPU对照：四轴相同输出一致，空间轴不同最大差1.837；旧版符合独立成对旋转，当前原生选定Python路径不保持旋转前范数。只界定这两个版本的所测方法，未量化完整模型质量或替代kernel表现。原创教学模型将明确配对约定，不暗改后冒称原版等价。
4. 块预测的anchor输入是真实已知词元，其余是mask；只能读同样本anchor之前目标状态，同块查询互见，其他块隔离。同位置标签不左移，锚点/越界/-100处不监督。有效项乘指数距离权重，accuracy分母不乘该衰减。配置目标层1/8/15/22需在hidden_states数组中加1。
5. 当前scratch源码拷贝目标末层，和指南的随机初始化描述不同；continue入口没给初始检查点才会随机。完整模型与部署引擎的接受/缓存尚未实跑，因此不从论文“保分布”推导本书已有随机推理复现。

## 实际CPU范围

三组结果分别是[geometry-contracts-v1.json](../hunyuan-ocr-code-v1/geometry-contracts-v1.json)、[rope-layout-v1.json](../hunyuan-ocr-code-v1/rope-layout-v1.json)、[draft-contracts-v1.json](../hunyuan-ocr-code-v1/draft-contracts-v1.json)。

- 30项几何/打包检查，含逐像素行主序、两套patchify、显式逐单元格卷积参考、位置与左padding；121个packed因果位置对逐一核对。
- 3个RoPE布局对照，分别为同轴文本、不同空间轴、第二图轴。数学参考按旋转坐标对独立枚举。
- 8项草稿合同，6块24槽/816query-key组合对照标签、位置、权重和两个mask；未来标签反事实、按样本抽锚点、空标签、误传4D mask、实际driver的加权CE/梯度及无Flex分支。

总计2次顶层小patch embedding、2次小merger、6次求导、0优化更新。另2次source driver由透明目标/草稿替身承接，只验证控制流/损失；不是2次实际神经草稿推理。AST只提取已审阅方法，构造器后台是参数捕获器，Flex是枚举其谓词；未运行完整图像resize/分词器/HF模型/GPU内核。全部修改说明在各结果JSON，不把合同数量当识别质量或性能成绩。

## 保留的真实边界

Packed collator嵌套features只取第一包；超长首样本截断token却保留全像素。计数脚本实际读图，缺图回退文本计数；计数缓存仅按stem文件存在复用，无内容/模型/像素配置指纹。原创数据预算必须显式拒绝这些情况，不能默默丢例后算准确率。

当前draft入口没给dataset传model_config，却使用要求position_ids的collator；collator给4D mask，draft构造器要求cu_seqlens，诊断误传时得到0槽。Flex不可用时，已有dense mask也没有传给draft。加上原生类命名与脚本旧访问路径不同，官方全套命令的可运行性在本批仍未证明。这些是采用边界，不把修完上游全部训练系统当作制作前提。

采用决定详[adoption-contract.md](../hunyuan-ocr-code-v1/adoption-contract.md)，直接下一步详[adoption-next.md](../hunyuan-ocr-code-v1/adoption-next.md)。评分/后处理、必要RL分母与完整训练入口其余部分仍待读；之后完成候选正文、原创Lab150完整设计与实现，再正式集成。

旧2714缓存（包含上一批162）、65历史源码、五旧Lab、20候选锁、145正式源及51本地张量保持。没有上游权重下载、依赖安装、GPU/推理API、新代理或云费用；没有浏览器/预览，旧B听核与1503–1514审阅授权未扩大。完整多模态/其他家族/Datawhale/整书验收与公开发布继续，当前仅私有备份。
