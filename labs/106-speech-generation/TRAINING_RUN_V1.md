# Lab106训练核对v1：已得到的结果与未通过部分

2026-10-17。71364f先冻结TRAINING_ADAPTATION_V1.md（8369B/SHA9643e5434237f627a1bf68f11e0bfaccbf2a571a7f7dcd32682d097380c3932a）和training-inputs-v1.json（5917B/SHA962d7a259969dfabbcad560a3ddd7244968966989a61edbdae91d044beccaddb）。旧原件及actual_results=null保留，实际运行另存。

3ed332全文复核初版程序；首次执行前又去掉负例计算对expected分母的依赖，并让报告使用实际计数。82ab85运行时的training_probe.py为368行18770B/SHAd2800794475beb5ea2e7dcadb19ca00b32b888eb1879ed16e3f8ee0a5f81bbf4，随后在结果目录保存同字节probe-source.py。首跑退出码1，**完整检查没有通过**。

## 已执行并保存

results/training-v1/alignment.json保存两条作者声码表的完整collate结果及逐位置核对。程序仅从SHA已核的源码提取执行TTSDataset.collate_fn、fixed_cross_entropy和ForCausalLMLoss；没有导入Qwen整包或执行其网络/声码器/说话人编码器。这里实际执行了上游的三个独立函数，不能沿用上一批“所有上游代码仅读”的描述。

第一条L5/T3首帧12，正确主预测状态11、12、13、14；第二条L4/T1首帧11，正确主预测状态10、11。原脚本先传labels[1:]，默认因果损失再移位，实际监督状态分别提前到10…13和9…10。本文说的是固定调用图与小张量结果，不报告Qwen训练的真实质量损失。

四帧共60个残差目标，默认损失再次移位后只有56个，并把各head对应的下一组标签错位。作者构造的“正确类别logit=6”材料使直接CE很低，而二次移位后的CE明显变大；精确数值在alignment.json。真实声码0仍是类别，-100才是不监督。

另用因果前缀求和作反例：改变当前帧一个残差分量，前一行状态变化0，当前行状态变化7。它说明同帧状态可能包含待预测目标，不是Qwen隐藏状态的实测。4→3学习投影的小矩阵检查通过；投影后mask使遮挡位置和输入梯度为零，仅在投影前mask会残留bias。

single-process.json保存两头作者网络的三个优化窗口：全局计数[7,6]、[1,0]、[0,0]，前两窗口更新，第三窗口跳过。它是float64 CPU网络的实际梯度/参数/AdamW/scheduler记录；未和成功的DDP运行比较。负例计算曾在启动DDP前执行，但因首跑异常，主report没有保存其完整结果，因此不另报其差值或验收计数。

## 分布式与恢复没有通过

82ab85在创建ProcessGroupGloo时失败：makeDeviceForHostname(): unsupported gloo device。两个rank的failure.json及父report.json保留原错误。尚未进入DDP包装、梯度同步、检查点保存或恢复比较；没有生成rank检查点，不称两进程梯度等价或恢复成功。

c6e4d8分别在三个新子进程中，以默认、TCP、UV设置调用ProcessGroupGloo.create_device(hostname='127.0.0.1')，均失败。只影响子进程环境变量，没有修改系统设置。证据在research/speech-generation-gloo-preflight-v1.json。这是实际设备创建失败；is_gloo_available=True不足以证明当前安装可以通信。

为定位范围，dac510实际读固定PyTorch2.9.1的GlooDeviceFactory.cpp全文和common_distributed.py的create_device条目；前者把错误归于创建不出device，后者给本地回环入口。源码描述不替代当前二进制能力。旧Lab72也保留过同类初始化失败，此次没有重跑它。

只读的WSL清单命令一度仍活跃，后以72f08b取消并确认终态；e85f0c确认没有遗留wsl.exe。没有据未返回的清单断言WSL存在或不存在。1161c2确认应用附带Python没有Torch；未替换现有安装、下载另一套Torch或改变实验判据。

真正DDP和恢复检查仍须在具备可用通信后端的独立执行环境运行同一冻结材料及完整程序，保存到新目录。不能用单进程手算平均或改小测试替代该门槛；也无需为继续写D设计反复启动已确认不可用的后端。Windows本批环境诊断只进入维护资料，不写进读者正文。

## 复现与下一步

training_probe.py需要training-inputs-v1.json列出的四个固定源码快照；它们在.references中，不随仓库提交。来源URL见research/reading/multimodal-speech-generation-training-primary-v1.jsonl；按指定版本下载并核bytes/SHA，不能换当前main。程序只执行collator与两个loss函数，其余源码用于身份核对和阅读依据。已安装的Torch版本也应记录，迁移运行不抹掉原失败。

```powershell
python -X utf8 labs/106-speech-generation/training_probe.py --out labs/106-speech-generation/results/my-training-check
```

已有目录、Lab results外目录及-O必须先拒绝。真正适配器仍待把已确定的投影、直接CE和前一行状态接到真实talker/depth模块，并核模板、参数冻结、设备/精度与完整恢复。D最终材料、资源矩阵和真实双工路线继续，不把这一源码核对称完整D或1610验收。

27f752启动的三个CLI保护检查在eed020终态成功：已有目录、外部目录、-O均退出2且在训练前拒绝，原七个产物SHA不变；收据speech-generation-training-cli-v1.json为2980B/SHAb8461cea64c25a6d36fe0bc6cdc218515d3e2084cb219787157ae87f61a6dc1c。此结果不改变首跑分布式失败。
