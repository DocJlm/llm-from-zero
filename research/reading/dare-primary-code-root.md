# DARE / MergeLM 固定源码阅读

2026-09-20，root。官方仓库 [MergeLM](https://github.com/yule-BUAA/MergeLM)，提交 `6d49ad96fd69c92013654b837041b868aa806564`（2024-05-05）。17个Python/README文件均已获取并与Git对象逐一核对；8文件全文、2文件部分，共1759行实际阅读，逐文件身份/行范围见 `research/manifests/dare-primary-code.json`。没有运行任何上游代码，未下载权重或数据。没有把Fisher/RegMean主体、各decoder任务的后处理算作通读。

完整阅读：README、mask_weights_utils.py、task_vector.py、merge_llms_instruct_math_code.py、merge_plms_glue.py、utils/utils.py、glue_data_loader.py、customized_trainers.py。部分：merging_methods.py 1—81及371—641，inference_llms_instruct_math_code.py 1—148。前者包含平均/任务增量、RegMean末尾、完整TIES和分发/写回；没有据零散Fisher开头补算完整。首次批量显示超过输出预算而被截断，之后分别读需要的完整范围。

## 掩码真正作用在哪里

`mask_weights_utils.py`按 `named_parameters()` 收集权重；delta模式先逐名减基座，再对每个参数张量单独采Bernoulli掩码，最后加回基座。它不是删网络模块，不处理任意state_dict buffer，也没有省去最终稠密基座。Torch默认参数枚举会涉及共享参数去重语义；这里没加载真实带别名模型，不声称验证所有tie情况。

随机策略在每个张量上调用 `bernoulli(full_like(..., p))`，m=1表示丢弃。`use_rescale`开启且p不等于1时才除以1−p。函数允许p=1并返回全零增量，这是代码端点约定，不能把无偏性证明扩展到这个端点。

两条CLI的`--use_weight_rescale`默认False；README的DARE示例明确带旗标，不带就变DropOnly。不能从内部函数默认True误读命令行默认。

幅值策略按**每个张量**flatten之后第floor(Np)小绝对值作阈值，删`abs<=threshold`。注释“all parameters in model”不准确；小张量floor(Np)=0会使kthvalue(0)失败，并列幅值也可能删超出目标数量。课程自己的稳健实现要定义p=0、p=1、ties、空张量等条件，不直接复制这段历史实现。

`merging_models`先修改或深拷贝来源模型，再调用所选合并法。Decoder入口`models_use_deepcopy=False`，会原地改输入来源；encoder超参搜索传True，避免下一组实验继续稀疏上一组结果。两者均在每次合并开始seed0，进入多个来源模型循环后**没有每个来源重新seed**，因此不能把它解释成所有模型共用同一张掩码。不同候选重设seed不等于统计独立的多种seed实验。

## 权重、词表与模型身份

TaskVector按基座参数名减微调参数，没有验证实际基座文件哈希；同名且广播可行也不保证模型来源正确。加法只检查需要的键存在，不做完整token语义/形状同一性审计。Decoder主程序固定三种13B同Llama2来源，并断言映射中的基座名称相同。这只是有限白名单约定，不是通用身份校验器。

`smart_tokenizer_and_embedding_resize`假定vocab_size=32000，再添加pad并用原embedding均值初始化新行，处理70B特殊pad案例。相同vocab_size不能证明token到id完全一致；此代码也没有逐token映射比较。它给不同任务分别保存tokenizer与同一合并权重，说明模板/分词行为仍需随任务验证，不是权重相加自动统一聊天模板。

合并时基座和多个来源都在CPU加载，另有delta与输出暂存；GPU-free只说此算术可以在CPU做，内存不是零。脚本随后用vLLM实际生成、README甚至要求按模型数分配GPU。保存后评测完成还会删临时模型目录；课程持久化流程不能直接照搬为“合并结果永久保存”。没有执行这些保存/删除行为。

README固定环境为Torch2.0.1/Transformers4.33.1/datasets2.13.1/vLLM0.1.4。仓库未提供已见许可证文件，未复制源码到课程。README包含历史排行榜/措辞，正式论文更晚：例如README用.005幅值例，正文讨论.002，不拼成通用阈值。

## TIES实现与实际可调用范围

merging_methods.py先将每个delta字典按名字排序，flatten成全模型向量。trim的k=floor(N*drop)，保留`abs>=第k小`：无并列、N4/drop.5时仍留3个元素，不是精确保留2个；k=0同样没有专门保护。符号是各模型修剪增量**数值之和**的sign，不是模型票数多数。零和坐标回填所有坐标sign和的sign；全局再平局时仍0。

Disjoint mean只平均严格正/负且与选定sign一致的非零来源项，分母不是总模型数。没有保留项时分母clamp1，输出0。最后按lambda加回基座。

该方法虽在核心文件实现，但decoder CLI的两个choices只接受平均/任务增量（外加mask封装），且调用传param_value_mask_rate=None。README也只承诺decoder两方法。不能用这条命令声称复现正式论文后来新增的decoder TIES结果；核心实现与可直接执行入口要分开。

## 超参选择：原文说法与这份脚本的差别

GLUEDataLoader确实把原train用固定seed0拆90/10，并返回原validation（MNLI matched）作test。但**模型合并搜索脚本没有使用拆出的val_dataset选合并参数**：

1. merge_plms_glue.py 156—175行将test_dataset给来源Trainer的eval_dataset。
2. 98—119行只评最后一个target任务，把这个eval_dataset交给合并模型的评价器。
3. 208—319行在每个lambda等候选上取相同target metric最大值，保存该最大值及参数，未另走保留test重测。
4. CustomizedTrainer仅覆盖compute_loss，没有自行替换evaluate的数据集。

所以固定脚本把报告中的test集合用于选参，不能把它说成无泄漏的独立测试成绩。这个源码观察不证明论文全部数字一定由该版本生成；正文与实现的对应运行日志尚缺。课程实验要在validation选配方，最后一次test，不能复制这一选择流程。

另一差别：正式表5写九个drop率.1到.9；固定脚本mask搜索仅.1/.3/.5/.7/.9五档，而且先从之前的普通merge结果读取最佳lambda等，再仅搜索drop，并非所有超参联合网格。搜索是每个有向源—目标任务组合分别进行，只评target，所以不能把单个最好值当所有任务共用一套部署权重的成绩。

Decoder脚本把用户给定参数直接跑GSM8K_test/MATH_test与其他任务，没有独立验证搜索逻辑；纸面decoder选参split仍留未知，不能反向捏造流程。AlpacaEval需外部chatgpt_fn判分，HumanEval/MBPP生成后另用各工具测功能，本次仅读入口，不运行模型生成、API裁判或生成代码。

## 原创数值检查

按事先保存的 `dare-primary-mechanism-plan.md` 执行19个分项，全部通过。精确有理数枚举delta=[1,−2]：p=.5时逐坐标方差[1,4]，固定x=[2,3]输出均值−4、方差40；p=.9方差变[9,36]及360。没有模型质量含义。

base−1/delta1例的权重均值0但ReLU期望.5，限制非线性外推。保留一项增量后完整[4,3]仍稠密。两相反增量合并时独立mask方差.5、共享mask方差0，说明协方差条件需要明确。幅值确定性删法[1,3]→[0,6]不满足同一无偏性。Torch原语分别验证k=0拒绝、并列删超量、TIES包含阈值等小边界。

AST条目只钉住源码条件/参数/数据流定位；结合上述完整手读才形成结论，没有把AST节点存在当端到端结果。默认脚本不写文件，给新output才保存且拒覆盖。保存结果见 `dare-primary-mechanism-check.json`。未运行论文合并、训练、模型任务或GPU，不捏造性能复现。
