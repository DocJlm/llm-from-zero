# 两报告读齐后的直接接续位置

父提交ae74154e；本批状态以reading-summary.json、同名research/reading笔记和JSONL为准。SeedVL77页与BAGEL37页已经全文阅读，不能继续照旧交接中的“缺33–66/BAGEL0页”重复计数。旧部分阅读检查点不改，最新记录覆盖续作位置。

1. **只接采用所需源码。** 固定Bagel commit`a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f`、HF`5019f57d168e5816e8f3f701b17cc816bb7cf24b`不动。tree.json确认存在`data/data_utils.py`、`data/transforms.py`、`modeling/bagel/modeling_utils.py`、`modeling/bagel/bagel.py`、`modeling/bagel/qwen2_navit.py`、`inferencer.py`、`inference.ipynb`。先核输入两路、2D位置、任务路由、mask/packed sample隔离、图像flow与CFG。只看函数片段就登记行范围；Notebook含markdown和code才算该Notebook读齐，未执行输出不算本次日志。
2. **把文档差异落到真实构造。** config max_latent_size32/shift1、TRAIN完整权重64、论文SFTshift4如何覆盖；nested qk_norm=true而独立LLM配置字段缺失；SigLIP2报告与模型卡SigLIP路径；理解输入378/384/980、VAE latent patch2分别属于什么阶段。若固定代码仍不能消解，保留未知，不强行给唯一答案。
3. **训练/评分只核实际采用路径。** `train/pretrain_unified_navit.py`及`data/dataset_base.py`按标签/噪声/dropout/参数解析/恢复范围读取，配`scripts/train.sh`、`data/configs/example.yaml`。KRIS/RISE仅在正文需要说明评分实现时核`eval/gen/kris/summarize.py`、`eval/gen/rise/gpt_eval.py`及对应run shell；IntelligentBench EVAL仍TBD，不为补“复现完整”另找不明脚本。图37的reason_of_score/reason不一致不能在未找到实际解析器时声称修好。
4. **正式写作复用旧主线。** 模型专题讲SeedVL“看清证据→空间/时间预算→长尾训练”和BAGEL“理解/生成不同表征与损失→跨模态信息流→交错数据/能力演变”；各报告带读保留历史设置、失败例和来源差异。接已有1617课程、Lab113、image-resolution-and-documents、video-time-evidence、visual-evidence-evaluation、checking-model-judges，不重写Janus/Chameleon/Show-o/Transfusion课程。采用前确认现有页面命名和导航，正式页数量本批仍386+7。
5. **增量实验边界。** 上批12组预算/评测算术与本批13组有限核查可选少数进入附件，不能靠增加检查数量代替教学设计。图28同总数不同分项特别适合讲答案/过程双重验证；BAGEL两种14槽mask只与论文图一致，生产代码等价仍待核。CPU→单GPU→多GPU设计见experiment-design-addendum.md；无需实际花云GPU费用。
6. **保留真实状态。** Lab113不要重记B4次optimizer有限检查，不覆盖C1446请求未运行的事实。本批docs与labs均无改动，另复核Lab113 README上一批状态修订的摘要；旧数学检查点105个文件实际为Lab63的45个及Lab64的60个，不是Lab113文件数量。来源273项、旧数学349源/14正式文件/105个Lab63/64文件校验保持。上游快照在.references不提交，研究证据提交；不造新模型曲线、音频试听或独立审阅。
7. **发布门不变。** 持续私有commit/push；其余Seed分支、家族专题、17方向、Datawhale逐篇阅读、全站性能与完整公开终验继续。两论文读齐不等于整家族/全书验收，Goal保持active，完整首版之前不公开仓库或开Pages。

本批未启动浏览器、预览、训练、模型下载或后台作业。旧1503–1514独立审阅授权和Lab114试听确认已闭环，本批不据此启动范围外代理或虚增试听。
