# Model soups 固定源码与小算术

2026-09-20，官方 `mlfoundations/model-soups` 提交 `d5398f181ea51c5cd9d95ebacc6ea7132bb108ec`（2024-07-14）。root全文读13文件、1514行，精确名单在 `research/manifests/merging-primary-source.json`。另对索引与三份结果JSONL做结构化全量分析，不将数字文件解析称为自然语言教程通读。未安装原环境、导入上游模块、下载任何模型/图片数据或运行上游训练。

## 按文件的实际观察

- `main.py`：NUM_MODELS=72，从已保存权重评价、均匀平均、greedy到画图。greedy按ImageNet2p排候选、明确从第一名开始，接受条件是严格`>`，论文Algorithm1印`≥`。已接受k份模型加第k+1份时权重为k/(k+1)与1/(k+1)，不是每次各0.5。uniform是逐份累加v/72。两者逐key做算术，未提供任意异构权重的名称/语义/别名/整数buffer全面验证。结果文件只存最终准确率，没有保存完整accepted列表供精确重放。默认路径与输出在cwd，重复步骤删除旧结果，不能直接复用为本书保留历史的运行方式。
- `utils.py`：ModelWrapper删CLIP语言transformer，只做图像encoder、归一化和分类头；get_model_from_sd复用并修改base_model、float32、cuda、DataParallel。因此这份代码不是可直接用于CPU因果语言模型合并的通用库。ImageNet2p从train_loader取26k留出图片，检查某索引的路径，其他集可能用logit/label投影与自定义accuracy；OOD不能只按一个普通argmax函数理解。返回准确率单位0–1，图表转百分数需明确。
- `learned_bylayer.py`：作者注释明示更少测试。代码为每个参数tensor一行72个softmax系数，不是含多个参数的语义层统一一行；另有自由标量beta，代码不约束其为正。先按sd.items顺序构paramslist，再按named_parameters名字装回，依赖具体checkpoint顺序与buffer情况。所有候选参数标requires_grad却放在普通tuple/list，优化器只管注册参数，原候选梯度可能额外分配并积累，不能宣称教师权重完全不产生梯度。实际lr0.05/epochs5/WD0，论文附录I写lr0.1/3epochs且开头还写single pass，三者需要分开。CPU保存全部模型、每batch合成参数后搬GPU，注释490GB RAM/40GB GPU只是作者一次环境，不是算法普适门槛。没有执行该旧实现验证运行稳定性。
- `README.md`：五步流程可跳过已有评价直接画保存结果；画图不是重新复现训练。明确finetune是最小例子，缺rand-aug/mixup/LP-FT。ensemble另分支，本轮未取该分支，不能把主分支当ensemble实现完整读完。CIFAR10外部Colab仅入口，未读。
- `finetune.py`：最小CLIP分类微调默认8epochs/batch256，和论文通常10/512不同；无seed显式设置。ImageNet98p用于训练，每epoch在官方ImageNet val上评价，只存state_dict，不含优化器/游标和完整恢复。未证明完整72候选配方都由这段脚本产生。默认preprocess来自CLIP评价变换，--timm-aug另选；不添加现代训练默认项来假称原实现已有。
- `wise-ft-example.py`：明确原起点与微调终点按alpha插值，默认0.75，三个权重依次评价。原注释ImageNet86.0与ImageNet-R87.4属于示例历史数值；本轮没有运行，不当作本书实测。没有任意alpha范围验证，负alpha将是外推。
- `datasets/imagenet.py`：固定索引文件是cwd相对路径，ImageNet98p用1-index掩码，ImageNet2p用index掩码、确定性SubsetSampler；Shuffled版给learned训练随机顺序。与目录排序相关，不能把单个np文件脱离固定数据布局就称同一划分。默认读取val_in_folder否则val。完整文件已读，但其余OOD元数据映射未全文读。
- `datasets/common.py`：SubsetSampler保持索引序，ImageFolderWithPaths返回原图路径以便外部数据集特殊评价。读取的是源码，不含图片读取或训练运行。
- `zeroshot.py`：文本模板先编码、每模板归一化、均值后再归一化，转置并乘100成为分类头；类别名字和template列表是坐标语义的一部分。未读模板列表/所有类别列表，不把通用head合并讲成换一个模型名就兼容。
- `environment.md`/`environment.yml`：Python3.6、Torch1.7.1、CUDA11，yml含Linux构建串和作者机器prefix；md固定CLIP commit，而yml clip==1.0本身不足以表达那个Git身份。没有执行这些安装。
- `datasets.md`：ImageNet及五类shift获取入口/目录布局，链接可随时间变化；未下载其数据。可运行本书缩小实验不需要这些原论文数据。
- `LICENSE`：MIT Copyright2023 mlfoundations；若直接改编代码，应保留许可与来源，本轮只做阅读及原创机制演示。

## 实际检查

`merging-primary-source-probe.py`检查17源码/数据文件的物理SHA256与固定Git blob。第一次把Windows CRLF工作副本直接算Git blob导致main.py断言失败，在任何报告写入前停止；原脚本保存在`merging-primary-source-probe-before-crlf-fix.py`。现从固定Git对象取canonical bytes，并只允许工作副本与对象相同或单纯CRLF转换，分别保存两者身份，不改上游快照。

修补后实际通过：13全文源码身份、4结构化文件、greedy AST比较符；索引长1,281,167，留出26,000，训练1,255,167，float64二值数组。结果JSONL共72个不同模型名，第一条是model_0初始化；按留出指标最佳model_43，ImageNet80.386、五shift均值47.9671965；uniform79.972/51.5760908；greedy81.026/50.8634652。这些是**仓库已有数字的复算**，并非本轮模型实测，且OOD小数与论文Table3显示值并不完全一致；未获得原因，不能擅自统一改成相等或称完全复现。hparam_info.json未全文阅读，未据此计72次独立微调训练。

原创算术：三种alpha用Fraction精确核K.2三角核积分与三次函数插值误差；CE标量反例实证K.3按印刷的ensemble梯度是上界（实际差−0.379885，ensemble切线−0.268941、soup切线−0.5）。两个隐藏单元置换后函数相同，直接平均参数函数却变0；这显示坐标问题，并不声称复现论文模型的失败率。实际PyTorch绑定参数例初值2/目标6，逐别名in-place平均两次得5，正确一次平均得4；out-of-place后加载保留4。LoRA两组乘积均为1，分别平均因子却得0；不能把adapter因子平均误称相同权重增量的平均。

没有调用完整Transformer、GPU、训练过程或计时，所有新数字都是上述构造机制或保存数据的算术。论文正文/附录的具体疑点与全部图表观察见同目录`merging-primary-model-soups-root.md`。
