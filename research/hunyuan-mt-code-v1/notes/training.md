# SFT入口实际阅读与边界

实际全文：train/README.md、requirements.txt；DeepSpeed train.py(564行)/train_dense.py(360行)、四个启动shell、三份取得的ZeRO JSON；LF两模板、两入口、hy_v3_patches.py、四yaml、dataset_info.json。只读，不执行安装、SSH、训练或上游补丁导入。源码的版权/Apache声明保留在忽略缓存，不向正文拷贝实现。

## 原生SFT链

- train_dense.py：按messages跑官方模板；7B寻找extra_0/eos，1.8B寻找hy_Assistant/placeholder2。labels初始化-100，再将begin..eos设为目标，**包含**assistant分隔符；pad处labels=-100并attention=False。先生成完整序列再截断，无有效目标也会返回。只支持存在的本地权重路径，无路径直接抛错；README“恢复时不要传model_name_or_path”不可不加条件照抄到此入口。data_module没有eval_dataset，不是验证选点的完整教学流程。
- train.py：MoE对助手起点用begin+1，**不包含**assistant标记；is_training=True、默认no_think使think空标记与EOS进入助手监督。缺权重路径会尝试随机HYV3初始化，不是自动取得预训练模型。包含checkpoint key重命名、fused专家拆分、buffer回填、F.linear dtype补丁；未运行DeepSpeed不能宣布兼容验证。min_lr字段说明是比例但实际传min_lr/learning_rate，启动脚本给绝对值；采用实际执行式并标字段注释差异。
- 两类都直接zip起点/终点列表，未验证角色边界配对；字符夹具中若源文本嵌入提前EOS流，可造成全-100。不能把夹具结果当完整BPE tokenizer实测或声称所有真实输入必触发。正常多轮/截断边界需在自己的数据构造时显式断言。
- train_dense.sh/LoRA shell：预训练路径仍占位，4096token/30步演示，full lr1e-5 vsLoRA2e-4；并非README8192硬件表的同一运行。train.sh/LoRA shell MoE分别50/200步、8卡、8192token；数据相对路径example_data.jsonl与tree的train/data/example_data.jsonl需改，不能照粘即可跑。所有NCCL网卡/端口/输出路径为上游例子，未修改机器设置。
- ds_zero2_no_offload.json：ZeRO2、auto batch/accum、仅fp16 false；不是单凭README就证明BF16已由此JSON完整配置。ds_zero3_no_offload.json参数/优化器device none、保存聚合true；offload.json两者cpu、保存聚合false，完整保存/合并与恢复应另验。

## LLaMA-Factory入口

- hy_dense_template.py注册两个模板；注释已承认7B多轮缺第二轮起BOS，不能把“完全一致”用于多轮。1.8B使用助手前缀和efficient_eos；这只是LF注册声明，未运行LF的mask构造。
- hy_v3_template.py固定no_think与空think块、eos slot；stop_words里的hy_eos与当前HF EOS字符串不同，未运行LF改token逻辑，不猜实际停词结果。system/prefix次序的注释与注册组合需随框架版本核，不称已证明完整一致。
- train_hy_dense.py和train_hy_v3.py在每个worker注册模板/补丁，再包装run_sft添加callback并run_exp；仅SFT入口，未见论文RG-OPD、组GRPO、cross-family训练循环。它们存在不证明FCPT全部开源。
- hy_v3_patches.py头部以Transformers5.8.1+内置权重转换为前提删掉旧patch；train/requirements仍写>=5.6.0。原生MoE脚本另保留旧变换路径；这些是不同入口版本边界，未做完整运行兼容结论。router补丁在同dtype做linear后转FP32，sigmoid+bias选专家，再以不加bias的权重归一；与“bias改变最终权重值”不同。
- 四yaml都stage:sft、cutoff4096、save_only_model:false；eval字段注释。dense1.8 full/LoRA各1epoch，MoE各3epoch；LoRA只针对q/k/v/o。dataset_info中hy_v3_demo指../example_data.jsonl，该路径在固定tree无文件；hy_v3_translation与hy_dense_demo则指../data/example_data.jsonl。未把这些演示超参当论文训练量或最低硬件实测。

## 运行证据

check-training.py通过AST直接提取两源文件SFTDataset/collator及Transformers5.6的fixed_cross_entropy/ForCausalLMLoss，避免导入上游Trainer/DeepSpeed副作用。真实HF Jinja与特殊token ID配原创逐字符普通token替身，**未跑完整BPE**。三规模正常助手span、源mask、EOS、多轮、截断空目标、padding与提前EOS流共21项，加因果shift/梯度/空目标loss/版本默认共26组通过。

实际2次纯logits loss调用，1次tensor backward，0神经模型前向/优化更新。全-100默认mean loss非有限值已复现，模型训练前需有效目标检查。保留环境Torch2.9.1+cpu/Transformers4.57.3，没安装要求的2.10/5.6；仅提取的5.6函数在既有Torch上运行，不称整个5.6 Trainer已运行。
