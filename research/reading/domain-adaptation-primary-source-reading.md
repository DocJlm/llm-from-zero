# Don't Stop Pretraining 官方实现阅读与复用边界

研究者 `/root/olmo_lab_review`，2026-09-20。全文阅读所选 **22 个主仓库文本 + 6 个 TPU 仓库文本**，不声称读完两个仓库所有文件或依赖。原始文本在 `.references/domain-adaptation-primary/`，不提交；文件级行范围、SHA256、Git blob SHA1 和观察见 `research/manifests/domain-adaptation-primary-reading.json`。所有上游代码只读，没有执行。

主仓库固定为 [allenai/dont-stop-pretraining@266269f](https://github.com/allenai/dont-stop-pretraining/tree/266269faca8645482eef2e710d916607ea2c71d2)。其树共 45 文件，所选 22 文件之外的 checkpoint 插件、转换脚本和独立 MLM study 实现等没有全文阅读。TPU 固定为 [allenai/tpu_pretrain@10e8f26](https://github.com/allenai/tpu_pretrain/tree/10e8f262b9a28d3bef51a103ce6f7003e8bc19a9)，树共 14 文件。本篇附录脚注与主 README 的连字符地址 `tpu-pretrain` 不可达，表 13 的下划线地址 `tpu_pretrain` 可达，据此定位；没有用第三方复现替换。

## GPU 示例：目标在哪里，loss 又是怎样汇总的

[run_language_modeling.py L182–214](https://github.com/allenai/dont-stop-pretraining/blob/266269faca8645482eef2e710d916607ea2c71d2/scripts/run_language_modeling.py#L182) 是动态 MLM：clone 原输入为 labels，special/PAD 不抽作目标，未选位置写 `-100`；选中位置 80% 换 mask、其余再以 0.5 概率换随机 token，合起来是选中位置的 10%；剩下 10% 保持原输入。标签留在原位置，不是 causal next-token shift。这里随机采样的位置数可为零，不能声称每句都保证有目标。

L69–108 的 block 数据路径把连续文本切块并丢不足整块尾部，L110–128 是逐行编码；所以“文件一行”和“更新中一条序列”不是永远同一单位。L223–227 做动态 padding；L340 的模型调用没有传 `attention_mask`。排除 PAD 的 loss 和排除对 PAD 的 attention 是两个问题，不应把这份示例直接教成两者都已经处理完整。它也不能据此证明论文 TPU 训练有同样问题：另一实现明确传 input mask。

[L440–456](https://github.com/allenai/dont-stop-pretraining/blob/266269faca8645482eef2e710d916607ea2c71d2/scripts/run_language_modeling.py#L440) 评估每次重新抽 mask，并把每 batch loss 等权平均，再取 exp。若各 batch 有效目标数不同，这不等于按所有目标 token 的总 NLL/总目标数汇总；新实验比较 before/after 时应固定评价文本与掩码、明确分母。MLM `exp(loss)` 的名字也不能直接当 AR 序列 perplexity 的定义。

参数默认 `weight_decay=0`、epsilon `1e-8`、warmup `0`（L558–571），示例文档并未把这些都改成原文配置；其 AdamW 调用没有显式传论文的 beta2。不能说照 README 默认运行即完整重放原论文。`global_step > max_steps` 的停止条件（L397/L400）也表明在仍有 batch 时存在多一次更新的可能。这里记录源代码事实，不启动旧依赖补跑大训练，也不把潜在差异归咎于论文未公开的实际运行。

## TPU：预生成 mask 和每 epoch 重新随机不是一回事

[pretrain.py](https://github.com/allenai/tpu_pretrain/blob/10e8f262b9a28d3bef51a103ce6f7003e8bc19a9/pretrain.py) 全文 130 行：XLA 并行、梯度累积、AdamW、线性调度、按 epoch 保存模型权重。训练接收 `input_mask`，不使用 batch 里的 NSP 标签；存在旧 BERT 数据字段并不表示 RoBERTa 增加 NSP 损失。

[utils.py L173–208](https://github.com/allenai/tpu_pretrain/blob/10e8f262b9a28d3bef51a103ce6f7003e8bc19a9/utils.py#L173) 将有效 MLM 标签填回原位置，其他位置用旧版约定的 `-1`；不要把它自动改读为现代 `-100`。`PregeneratedDataset` 用 `epoch % num_data_epochs` 选择数据文件，预生成文件少于训练 epoch 会重复这些 mask。训练 100 epochs 本身不能证明准备了 100 组新掩码。训练初始化有固定随机种子入口，独立 pregenerator 没有同样的 seed 参数，不能由训练 seed 推断全部预处理随机过程已绑定。

[pregenerate_training_data.py L108–174](https://github.com/allenai/tpu_pretrain/blob/10e8f262b9a28d3bef51a103ce6f7003e8bc19a9/pytorch_transformers_lm_finetuning/pregenerate_training_data.py#L108) 是 BERT 派生规则：排除 CLS/SEP 候选，但目标数按 `min(cap,max(1,round(len(tokens)*p)))` 计算；不等于 GPU 逐位置 Bernoulli。whole-word 分组用 `##` 规则，不能直接声称对应 RoBERTa byte-level BPE 的完整单词。替换分支写死字符串 `[MASK]`，不是 `tokenizer.mask_token`。本次未加载 tokenizer/旧 transformers，不猜它在未公开实际训练命令中的 token id，也不声称原论文因此错误；未来移植要按真实分词器核验。

TPU 的默认 epsilon 也是 `1e-8`，可由参数覆盖；原文写 `1e-6`。仓库例命令不是逐实验冻结命令。仅保存权重也不能自动保证 optimizer、scheduler、RNG 的精确续训。以上足以说明历史复用需要版本/目标/掩码检查，不需要扩大为全仓库审计。

## 分类器与种子：报告指标不能只看变量名

`environments/datasets.py`、`hyperparameters.py`、classifier/search_space jsonnet、`scripts/train.py`、reader、classifier、CLS pooler 均全文读完。配置明确 train/dev/test 路径、Python/NumPy/PyTorch 种子及监督 cross-entropy；`cls_pooler.py` 取位置 0。源 reader 每行读一个 text/label，当前 classifier 每实例给一个类别；论文说 RCT 用一个长序列同时预测多句角色，当前选定配置不能完整证明原 RCT 的打包实现。

[basic_classifier_with_f1.py L165–180](https://github.com/allenai/dont-stop-pretraining/blob/266269faca8645482eef2e710d916607ea2c71d2/dont_stop_pretraining/models/basic_classifier_with_f1.py#L165) 的 `f1` 是逐类别 F1 平均，即 macro；原文 ChemProt/RCT 报 micro。代码另报 accuracy、训练入口可选 metric，但没有本篇所有历史实验的命令清单，故不能称默认 `+f1` 与所有论文指标相同。当前 `dataset_size` 的 RCT `180040` 能旁证原表笔误，不能代替真实数据行数清点。

reader 可选 `train_throttle` 的 reservoir 抽样 L117 用 `np.random.randint(0,index)`，上界不含 index。两条样本保留一条时，第二条必替第一条；标准均匀 reservoir 此时应各有 1/2。原创脚本穷举这个索引边界，**没有导入执行旧 AllenNLP**。该可选入口默认不启用，原文没有说 RCT-500 就由这段产生；不能把反例写成原论文少样本结果失效。将来需要均匀子样本时使用独立验证过的采样方式。

## 数据选择：向量归一化、去重和文档布局

[build_index.py L158–181](https://github.com/allenai/dont-stop-pretraining/blob/266269faca8645482eef2e710d916607ea2c71d2/scripts/tapt_selection/build_index.py#L158) 的 index metric 是 inner product，添加前归一化；query 同样归一化后搜索（L172–186），所以意图为余弦最近邻。矩阵行索引经 ids 映射回文本，不能假设它恰是原文档 id。`--output_file` 正常路径 L244–262 按文本 `set` 去重；`--reorder_macro` 会把剩下全部文档接入，是另一个模式，不能当固定大小选集。

`run_vampire.py` L175–177 实际把 encoder_layer_0、`-20 × encoder_layer_1`、theta 三组 activation 相加。虽然类里建立了 ScalarMix，该分支没有使用它；不应教成 softmax 权重的 ScalarMix，也不能只称 theta。DATA_SELECTION 的命令切到另一个 VAMPIRE 仓库运行 `scripts.run_vampire`；本次没取得/读那个仓库，因此当前复制文件不够恢复论文的精确 embedding 配方。可安全教授的是“用共享空间选择训练文本”的方法及本仓库归一化/去重流程。

`DATA_SELECTION.md` L90–95 说划 train/dev，但示例 `cp world.tok world.tok.train; shuf ... world.tok > ...dev` 实际使 dev 是 train 的子集。此为示例布局边界，不能据此声称论文所有 VAMPIRE 运行使用了重叠 dev；新实验应真的划出互斥开发集，并始终避免目标 test 进入候选/查询/表示训练。

`pretokenize.py`、`train_tokenizer.py`、`convert_pytorch_to_memmap.py`、`run_vampire_parallel.sh` 也全文读完：分别涉及分词分支、候选 tokenizer 训练、embedding/ids 转 memmap、固定集群路径。memmap 脚本在写后删除原 tensor 文件，ids 也用 float32；仅用于理解已有管线，未执行文件转换。Shell 示例运行路径不是跨设备通用命令。

## 词汇诊断与依赖/许可

`vocab_overlap.py` 是 `CountVectorizer(min_df=3, stop_words='english')`，按交集/并集算 Jaccard；没有显式前 10K 词截断。论文图 2 的描述是前 10K 词，不能把当前脚本默认输出就说成已复现图。原创小集合例子展示 Jaccard 与“各自词表多少百分比”分母不同，没有重新统计领域语料。

主环境是 Python 3.7、旧 `pytorch-transformers/transformers` 与特定 AllenNLP 版本；mlm_study README 还指向 Fairseq 转换/评价管线。本次只读此 README，没读其转换/validate 脚本、模型内部与依赖实现，也没安装运行，因此不作这些外部组件的可靠性承诺。

主仓库固定树未见顶层 LICENSE 文件；不因 GitHub 可见推断可任意复制全部源码。TPU `LICENSE` 201 行全文读完，确为 Apache-2.0；个别文件另有其历史版权头。研究采用原创算术、方法说明和精确链接，未将上游源码搬入课程实验。来源数据授权仍须分别核对，代码许可不代替数据许可。
