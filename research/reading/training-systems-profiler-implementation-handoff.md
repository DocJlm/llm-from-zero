# Lab67静态实现交接

2026-09-20。已按封版设计落盘Lab67，仅完成静态检查。**尚未导入Torch或执行实验，0次模型更新、0次trace/计时采集。** README仍明确“尚未执行”。root接收静态实现与独立意见后负责唯一固定执行；作者没有试跑CLI，连`--help`也未通过实验入口运行。

## 新文件与固定身份

| 路径 | bytes | SHA256 |
| --- | ---: | --- |
| `labs/67-training-profiling/config.json` | 1289 | `59093ef303a0220332bffc1a3b4ccf84825889b96ef87f79ecbb9f01bfff261d` |
| `labs/67-training-profiling/workload.py` | 6169 | `79877512854921b407918a6ab686afdf84a555b0a8a65ba44432e8577da39deb` |
| `labs/67-training-profiling/run_lab.py` | 23447 | `42e5c530ea6a0adb63f0c986489af2cecfab39826e7298aa8bd9fc824b450862` |
| `labs/67-training-profiling/README.md` | 6777 | `edc92d2c12c27dab134212bc5b30a5bf2f73726d43379a33aa5b17aaa5dd2e29` |

旧源与设计不改：Lab28 decoder SHA `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`；profiler-design SHA `f266cbe03893bda73967f6a497e9b4562156f6c9959542904acaa43e9c46793e`。固定config和这两依赖在CLI启动时核SHA，生成源码身份写入run-start与Tensor状态；结束时再查源是否改变。

实际检查记录为`research/reading/training-systems-profiler-implementation-check.md`。两源码共567行，AST/内存compile通过，未import或exec；2种输入形状和30更新/360目标仅做配置算术核对。没有运行结果可标通过，不应将这份交接称数值冻结。

## 实现结构

- `workload.py`：固定Lab28定义加载、模型/批次、同一个update、独立Tensor快照、恢复与精确状态比较。
- `run_lab.py`：显式3+10计时分支、恢复S3的两步Profiler分支、原始事件/聚合保存、8类有限检查和异常保存。
- `config.json`：T4/T8、seed、CPU float64、初始化/AdamW/Profiler选项和预算。没有参数搜索或autorange。
- `README.md`：未执行状态、读者入口、测量边界、恢复与失败条件。

目前目录无results，后续唯一固定入口为：

```bash
python -B -X utf8 labs/67-training-profiling/run_lab.py --output labs/67-training-profiling/results/reference-v1
```

要求Python3.12、Torch2.8.0+cpu，输出目录必须全新。活动/Kineto检测只在实际CLI中发生；缺失支持保存失败报告，不改模式重试。入口不接受GPU、外部状态文件、重复次数或超参覆盖。

## root/KL的补充已经落实

所有模型/optimizer张量先detach+clone，容器递归复制，不让state_dict浅引用跟着训练改变。诊断构造/load后最后恢复CPU RNG，再核S3。每次更新先完成计数和S4/S5标签再p.step；S5数值副本只在profile窗口完全关闭后保存，活动trace内不复制checkpoint。

回调导出失败保留此前更新数、raw ns、已有事件和成功文件，不补跑；原始父/直接子事件全部保留thread/node/is_async、起止/total/self。实际Python/Torch/OS/CPU标识/线程只在维护结果里，不放教材设备描述。

普通计时包含更新函数内很小的共享计数/空上下文成本，并在局部logits/loss清理、函数返回之后结束。没有计时内loss.item。第2个计时样本后的S5保存虽在区间外，仍可能扰动后续缓存，README未宣称完美稳态。

## 实施边界

预算固定两shape总30次forward/backward/step、360目标呈现；普通计时20次，profile正式捕获2次。没有复制Lab66观察器或数据，没有模型能力/质量评估。最终S3/S5检查使用已经产生的原始Tensor，不再跑模型。

运行时成功应有7个内部Tensor状态文件、2份原始trace、run-start与含全部事件/聚合/原始ns的report。失败可能只有部分产物，report如实给当前阶段和已完成量；强杀或磁盘失败不承诺完整保存。当前尚未验证8类运行检查、窗口/trace格式、S5一致性、性能或CPU Kineto能力。root应按固定输入执行，机械失败照录，不能看结果后扩预算追指标。

本轮没有Git、docs/catalog、旧实验、旧封版文件或上游缓存改动。
