# 官方文本逐文件阅读台账

全部范围为实际全文；SHA 是原字节身份。获取时的 acquired_only 状态保留在旧获取清单，下面单独记录完成阅读。

|仓库|文件|实际行范围|SHA256|具体观察|
|---|---|---|---|---|
|source|`README.md`|1–159|`fb22f51e289a472e22f6c16fe0914a8d4b4cd2de6f40a42291204bb121cca183`|论文任务、模型/数据入口、明确与历史依赖绑定；不把当前README当全部原始运行命令。|
|source|`ADAPTIVE_PRETRAINING.md`|1–51|`5034e54a2095c58dbd8029603a08382852c83fc3f1264751235a97161c5540bb`|GPU DAPT max_steps12500/TAPT100epochs示例；多数优化器默认值未覆盖为论文值。|
|source|`DATA_SELECTION.md`|1–169|`f74dcc2da7192634f5ee87fdc871020d83275e6c9e4145468c8e34d8659caa45`|world合并、VAMPIRE训练、分片表示、索引查询；示例dev是train子集，选集不是运行时RAG。|
|source|`environment.yml`|1–10|`de373d18ae4aba7d8050c96ad892e119ea8022097b72fb96e78800e85af3ef33`|Python3.7、pytorch-transformers1.2.0、transformers2.4.1及AllenNLP固定提交；未安装。|
|source|`environments/datasets.py`|1–39|`e8b02cf9104a29456d0eccc40414800a357053e216ff62933a36f38f178f5491`|RCT配置180040旁证表2疑点；Hyper500与原表515不同，配置数不等于数据计数。|
|source|`environments/hyperparameters.py`|1–47|`d33f44b04194e3ae114f5485d6d382b3ac06e863f9b1494582d273001ac8bb53`|SMALL/MINI/BIG分类epoch与调度差别，不能统一当TAPT100epochs。|
|source|`training_config/classifier.jsonnet`|1–181|`63220c758768f787a9e0a98bd1f8b2782486404abcbe7d550bfe9cc663fbefc6`|分类train/dev/test、种子、CLS/tanh与监督目标；max512须与文档长度联系。|
|source|`search_space/classifier.jsonnet`|1–34|`e9fe0dae8c0b431614f1c166daca875446ab82eb056e148caabd6e83d218f4f2`|分类搜索参数与预训练参数分开；没有全部历史搜索日志。|
|source|`scripts/train.py`|1–143|`a6f792553887adb117f2c17b07d28039589dc3426bbd434c04e8cccc29933d17`|多个seed入口、指标选择、train_throttle，默认随机seed并非冻结实验seed全集。|
|source|`scripts/run_language_modeling.py`|1–790|`7c3b7c04966533f759ec97ede043def277a577148251b5f4c21d9cbb32ae27e5`|动态MLM同位置标签/80-10-10、特殊与PAD不计loss、缺显式attention mask、batch均值eval与旧默认优化设置。|
|source|`scripts/tapt_selection/build_index.py`|1–183|`1dacde96626b7b212d0358a7430fcd24a0dfc124326d9f3012ff6c02f717de51`|L2归一化后inner-product索引；row到id映射与候选文件身份必须保留。|
|source|`scripts/tapt_selection/query_index.py`|1–262|`170c3c033ac4d8e76e53a1acf99d2f156629ff8221525bb9868ceb9a026d16c0`|查询也归一化；按文本全局去重，reorder模式另加所有剩余文档。|
|source|`scripts/tapt_selection/run_vampire.py`|1–267|`b01c15c476823caa692ad7925ccfab83954224292ff95632895357a85c92f018`|实际activation0-20*activation1+theta；该分支不调用所建ScalarMix。|
|source|`scripts/tapt_selection/pretokenize.py`|1–72|`7d780ad15a0d0be55265446f425305c2b49da61a9393d780cdb288880a431ce1`|spaCy/scispaCy/transformer/自训分词分支及JSON布局各异，非一个统一token计数。|
|source|`scripts/tapt_selection/train_tokenizer.py`|1–34|`bfaa3ca665ddea567cdb2743e294518cac067b0a0b435af08dfb0e592dd6bf4c`|可选BPE/BBPE/CharBPE/WordPiece并保存config；不意味着更换RoBERTa词表。|
|source|`scripts/tapt_selection/convert_pytorch_to_memmap.py`|1–23|`207e7fd367342b6b4e266ffb2defb9b2bef445debf540cc15071a32d4baaba5c`|embedding和ids都写float32 memmap，随后删输入tensor文件；仅读未执行。|
|source|`scripts/tapt_selection/run_vampire_parallel.sh`|1–8|`329c46c9e788f3ac59e359c56b4545784b5caa6c52b30cb79ed8d078fb0a722e`|旧集群固定路径与batch64分片命令，非现成跨机器复现脚本。|
|source|`scripts/vocab_overlap.py`|1–95|`6dcf97e618de1178409c9b377ecbf93c8606462e2a8199c360070590288f9ea8`|min_df3停用词过滤与Jaccard；没有paper前10K截断，不能称精确复现图2。|
|source|`dont_stop_pretraining/data/dataset_readers/text_classification_json_reader_with_sampling.py`|1–164|`87d8b26ef65fe49e8b55765c2e448b390b4f9c385a169c9571836cb26c1e9654`|逐行text/label与可选reservoir；randint上界最小反例不归因于原论文RCT500。|
|source|`dont_stop_pretraining/models/basic_classifier_with_f1.py`|1–180|`0e97d30652fe201c077c89e6bf5712f5af6f2304d61805fb9f8378ea56971428`|监督CE、每类别F1再平均为macro，与paper Chem/RCT micro口径需具体命令。|
|source|`dont_stop_pretraining/modules/seq2vec_encoders/cls_pooler.py`|1–51|`23529e0d693b52ae2a58a100a44d95a6afb77d44dff78a88c85f0aaa675a29ea`|第0位置表示及维度；当前实例分类不能证明原RCT联合分句实现。|
|source|`mlm_study/README.md`|1–79|`d06e2a7ef0a66df6363fa27e05a9095e377b94b28a3657035a979893595dd500`|HF/Fairseq转换评价入口和采样提示；其指向实现没有随README自动计已读。|
|tpu|`README.md`|1–99|`df7b46fe122929be6e37644a1fd69ff2825c50732284a25877e55125a79da951`|RoBERTa/BERT TPU及预生成数据命令，模型/依赖未下载执行，非逐论文实验冻结配置。|
|tpu|`LICENSE`|1–201|`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`|201行完整Apache-2.0；修改与来源义务，不能扩及其他仓库/数据。|
|tpu|`requirements.txt`|1–3|`0bec18ecc1ae91b3054ae601902e2f3da4f28249d34a40b6709aefce41217e86`|旧依赖入口，未安装；不能自动对应现代transformers语义。|
|tpu|`pretrain.py`|1–130|`98e74392f722ffb03684f40231179257bf0a73910ba27d32824e3b723806935b`|XLA/累积/AdamW/调度、显式inputmask、预生成dataset；保存权重并非完整状态续训。|
|tpu|`utils.py`|1–266|`2f08f1e97874b99ae40b37bb4065f276f40618d6f2ad653585f245a02e814464`|原位MLM标签旧-1忽略值、epoch模数据epoch循环、训练seed不绑定预处理随机数。|
|tpu|`pytorch_transformers_lm_finetuning/pregenerate_training_data.py`|1–369|`c8b51bb8f8cbbe8928aa2ca293f92a239029dbee970add4b976df94d6edf0c1b`|BERT派生目标数量取整/cap、## wholeword与literal MASK；旧NSP字段不等于训练NSP损失。|

合计 28 文件、4109 行；引用的依赖和未获取文件不计入。
