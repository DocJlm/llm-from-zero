# TIES 固定源码与原创小算例

2026-09-20。官方仓库 prateeky2806/ties-merging，固定提交 44e7891fc84f3de7e4caa52664cd864ca3715e91。12个已选文件从固定raw地址取得，每个内容以Git blob SHA核对；下载位置/全部SHA见 code-acquisition manifest。以下范围已实际逐行阅读，非只搜索函数名。

固定核心链接：[merge_utils.py](https://github.com/prateeky2806/ties-merging/blob/44e7891fc84f3de7e4caa52664cd864ca3715e91/src/utils/merge_utils.py)、[入口与lambda循环](https://github.com/prateeky2806/ties-merging/blob/44e7891fc84f3de7e4caa52664cd864ca3715e91/src/ties_merging.py)、[最小Notebook](https://github.com/prateeky2806/ties-merging/blob/44e7891fc84f3de7e4caa52664cd864ca3715e91/src/ties_minimal.ipynb)。

## 逐文件范围

- README.md 1–130：训练、推理、T5/IA3合并命令，默认验证集、topk20_mass_dis-mean、lambda扫描0.8–2.5。原文用混合shell示例语法，不照搬成Windows初学者命令。文件末尾bibtex围栏未结束，属于上游排版；本项目不移植。
- LICENSE.txt 1–14：BSD-3-Clause，Salesforce 2022。requirements.txt 1–14：transformers4.24.0、datasets2.8.0等历史依赖；本次不安装。
- configs/ia3_base.json 1–35，ia3_base_fs.json 1–33，t5_base.json/t5_large.json 各1–23：全部字段已读。T5有效batch256×4或64×16=1024，maxlen128/lr1e-4/bf16/no scheduler，length_normalization=false。IA3公开base配置却为batch8×16=128、eval16、patience5、maxlen512，与论文p23描述的有效batch16/eval32/patience10不同；可能命令行覆盖，所选公开配置不能直接认定产生论文所有结果。fewshot配置batch16×16=256，勿与“每任务32个样本”混为batch。
- src/utils/merge_utils.py 1–680：全部读；核心定位及边界如下。
- src/ties_merging.py 1–365：全部读，lambda解析60–73、载入/路线76–318、CLI321–365。默认split validation，README也用validation；每个lambda保存到不同目录并调用推理，不在此函数直接做最佳选择。未读全部inference内部，因此不宣称完整评测管线审计。
- src/model/merge.py 1–223：全部读。基础mean/sum、task_vector、正交增量、convex/robust旧基线；此文件不是topk/elect/disjoint的核心入口。没有运行模型加载路径。
- src/data/dataset_mixtures.py 1–187：全部读。T0 heldout明确11项；T5_MIXTURE在33行先定义10项，34行覆盖为七项，与正文任务清单一致。模板-2按数据×模板扩展，random.seed(0)的局部实现会改变全局random状态；本次只用于读懂其数据组织，不扩训练器审计。
- src/ties_minimal.ipynb：全部16个cells的文字、代码和已存文本输出已读；3个末尾空cell、无图片输出。没有执行模型下载cells。对应功能cell2/state dict、cell4/载入、cell5/任务向量、cell7/四个核心函数、cell9/TIES、cells11–12/TA。

## 算法到源码

merge_utils.py 38–66按key排序后展平/还原，79–101比较key与逐Tensor值。比较key不证明实际语义对齐；相同架构、tokenizer、初始化/权重身份与共享参数别名仍需确认。

122–142的topk_values_mask输入主线为矩阵[T,D]：每行一个任务增量，D是全局被纳入展平的坐标数。K>1才除100；rank=D−int(D*K)，找到第rank小的绝对值，保留abs>=阈值。因此它不是精确保留int(D*K)项的排序截断：无绝对值重复且rank有效时通常多留1项；边界相等可留更多。K=0仍留最大项，K=1/100产生rank0异常；一维分支随后mean(dim=1)也会越界。原论文图跳过k0，主配方k20，不据这些边界否定其报告主实验。

310–342先逐坐标sign(sum)，再把0用sign(所有坐标已选符号之和)替换。后者是全坐标正负方向的多数，并非再次统计这一坐标的任务票。345–364用where(sign>0, Tensor>0, Tensor<0)，所以全局仍平票时剩余sign0走负值分支。全零坐标没有负值，分母clamp1而分子0，输出0。单个精确[2,−2]坐标则输出−2，这由代码确定，论文简写并未唯一规定。

360–364平均分母为实际保留下来的非零同号任务数，每坐标不同。不能用总任务数n；不能把被trim后的零也计入。412–455的主组合为topk→resolve_sign(mass)→disjoint_merge(dis-mean)；其他normfrac/std/max路线不是论文最终默认配方。

478–499的IA3底座是全1门控参数，task_vector=微调门控−1，不是全零增量以外的另一套完整语言模型。544–570的T5底座从传入state_dict读取，去掉两个共享embedding别名，再展平与减底座。主程序296行为base+lambda*delta，缩放的不是整个base。

Notebook cell4实际取裸HF模型字典（shared.weight/encoder.embed_tokens.weight等），cell5却用带transformer.前缀的remove_keys；cell2补回别名也检查带前缀的shared.weight。静态看本例没有删掉所说的两项共享别名，重复坐标会影响全局topk和全局平票回填。主加载器使用包装模型的带前缀key，不能把Notebook问题推成主实验也有同样错误。cell4用差值sum==0检查相等也不是逐项相等的充分条件。未加载真实权重确认这一路径，标为从源码和声明key推出的最小示例风险。

## 原创算术与实际结果

research/ties-primary-arithmetic.py 是固定小整数/Fraction算例，默认只stdout，不写文件；--output仅独占创建新文件。没有训练、数据下载、模型权重或网络调用。

标准库独立实现列级筛选和分母，再从已读官方文件AST仅抽取topk_values_mask/resolve_zero_signs/resolve_sign/disjoint_merge四个函数定义，以现有Torch CPU执行；没有导入整个上游模块、网络模型或上游main。该探针是检查实际函数边界，不是重新训练论文模型。报告中28条具名断言是机制检查，非28个独立模型实验。

- 增量[4,−1,−1]两票负、一票正，但mass选正，输出4。
- 三任务[[4,0,−2],[2,3,−4],[0,0,1]]，选符号[+, +, −]，分母[2,1,2]，输出[3,3,−3]。直接三任务平均为[2,1,−5/3]，明显不同。
- [2,−2]精确平票时，若另一坐标正选举，则本坐标输出2；若另一坐标负选举则输出−2；若全局亦平，固定实现输出−2。说明平票补规则可以让原本不同坐标发生联系。
- [1,2,3,4]、K=.5或50实际保留[0,2,3,4]，而本项目明确声明的精确数量/索引打平替代为[0,0,3,4]。abs并列[1,−2,2,−2]保留三个2；全零mask密度1而非零密度0。
- K0保留4，K1/100的kthvalue异常和一维mean异常均实际捕获、原样保存。它们是期望的上游边界失败，没有伪装修复成通过。
- 共同参数坐标置换/任务顺序置换在固定无舍入误差小例下保持结果；不同模型各自打乱坐标不属于此性质。两个隐藏单元互换的同一线性函数y=x，直接平均两组参数得y=x/2，说明函数等价不等于坐标可直接平均。
- base=[10,−2,7]、delta=[3,3,−3]、lambda=.5，正确结果[11.5,−.5,5.5]，不同于把整组base+delta乘.5。
- 论文印刷表格独立均值：Table9无验证TA七列73.942857；Table14 TA六列33.283333。只核印刷单元格算术，不恢复作者未舍入测量。

## 后续课程/实验取舍

适合1009的是三列例子和明确的trim/平票规则，而非搬整个工具项目。若本书实现精确保留floor(D*k)、绝对值相等按索引、平票留零，应明确它是为教学固定的边界，不称逐位复刻此官方实现。选择lambda须预先分好开发/最终评测数据，并报告单任务退化；参数稀疏的任务增量并不自动意味着密集模型推理FLOPs下降。

未覆盖：全部训练器/数据reader/评分器、其他论文的merging实现、未选代码/资产、外链模型卡、真实checkpoint合并/精度/运行成本。没有据README默认命令断言论文每个实验均按同一配置运行。root转述的MergeLM/DARE现象属于协作线索，本包未读取其仓库，不计本包直接证据。
