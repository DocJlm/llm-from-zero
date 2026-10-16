# 1610/D：训练目标、有效分母与恢复接点

2026-10-17。5124b3核父4fbceba47524599fab9fbf2153413cc4737f633d=origin/main且工作树洁净，上一批是已提交的前端成果。本批推进D08/D09必要核查；不扩大成整个模型仓库审计。

## 固定资料与实际范围

6d2b1a下载transformers v4.57.3提交47b0e478f324b54f177ea7998a0791870fdd0324和PyTorch v2.9.1提交d38164a545b4a4e4e0cf73ce67173f70574890b6的选定源码；dac510补Gloo工厂和官方测试入口。十个缓存文件及SHA见同名manifest。

新全文文字两份：DDP设计说明、GlooDeviceFactory.cpp。DDP说明自己标明设计基于v1.4；嵌入两图没有查看，不能称完整图文审阅或所有细节代表2.9.1。采纳平均梯度/no_sync等行为另以固定distributed.py条目和实际运行范围限定。

四源码仅局部阅读：loss_utils.py的1—115、140—169；modeling_utils.py的2080—2089与5755—5772；distributed.py所选设备/平均/no_sync条目；common_distributed.py504—516。两个commit JSON只读SHA和版本定位。Context7检索虽指定2.9.1，返回部分main片段，因此以下载的固定版本文本为采用依据。网页只作为官方入口，不把搜索结果当包已执行。

既有Qwen dataset.py和sft_12hz.py全文复核（636079），不新增唯一全文。modeling_qwen3_tts.py增加/复核若干范围（fb13cb、eb822e、e42b7b），仍不是2299行全读；完整区间在JSONL。Qwen论文与Datawhale本批新增全文0。

## 改变设计的发现

1. 固定transformers的ForConditionalGeneration映射到ForCausalLMLoss，默认在内部右补ignore后取labels[...,1:]。Qwen脚本对主目标已切labels[:,1:]，depth helper的15个logits也已有明确逐组目标，不能再交此默认移位。采用labels=None取logits，然后对已配好的目标直接CE。
2. 主序列当前帧输入含16个真实声码之和；原脚本按codec_mask[:,:-1]取当前行状态，depth会得到包括当前目标的条件。采用codec_mask[:,1:]指向预测该帧的前一行，并对样本/帧顺序作显式核对。不能仅因两个张量行数相同就认为对齐正确。
3. 文字投影含bias，要在投影之后mask。Auto语言提示与显式语言提示长度不同，speaker位置6不是跨语言通则；初版协议限制Auto并明确后续扩展条件，而非默默忽略输入language字段。
4. 两项loss有各自有效数；窗口分母跨rank与微批汇总。原生DDP平均梯度时，微批反传乘world size且不再除累积次数；全空窗口一致跳过更新，短末窗按真实分母。真实Accelerator/AMP路径须另核隐式缩放，不能叠加两套规则。
5. 训练检查点与推理导出分开；完整优化器、scheduler/scaler、每rank RNG与下一个数据游标不能从只含权重的目录补猜。

## 实际运行及限制

71364f冻结训练适配合同/作者输入；3ed332全文读程序，82ab85执行前修正负例分母与实际结果字段。首次脚本d2800794…运行退出1：独立源码collator/loss和作者投影/因果小张量通过，单进程三窗口结果保存；Gloo初始化失败，两个rank均留错误。不是所有上游都未执行：实际执行了三个选定源码函数，但没有Qwen网络/权重/音频/训练。

c6e4d8默认/TCP/UV三个create_device预检均失败，不再盲试同一后端。72f08b取消只读WSL清单后已终态，e85f0c无遗留wsl.exe；1161c2附带Python无Torch，不推断不存在其他系统环境，也未安装替代库。DDP梯度、恢复、GPU及真实模型均未验收；完整失败与后续门槛见TRAINING_RUN_V1.md。已有A1/A2/B/C/前端结果保持，不为恢复重跑。
