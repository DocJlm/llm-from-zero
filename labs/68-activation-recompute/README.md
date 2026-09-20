# Lab68：把一段中间结果留到反向时重算

状态：**首次固定对照已完成，8类检查通过。** 参考结果保存在 `results/reference-v1/`；总共两次更新、16次有效目标呈现，没有重试或额外验证前向。设计为`research/reading/training-systems-recompute-design.md`，执行与只读审查范围见`research/reading/training-systems-recompute-root-results.md`。

这个实验继续使用Lab28的1936参数小解码器和两条已见教学符号序列，只检查一次更新的机制，不是新盲测，也不评价语言能力。旧Lab32已经做过梯度累积；这里不再增加累积路径。

## 两条路径有什么不同

输入都是`[2,4]`，8个有效目标，没有PAD。Embedding先产生`boundary_input`，两个原Transformer Block组成同一个region；final norm、输出head和平均交叉熵在region之外。

普通路径直接调用region。另一条调用：

```python
with set_checkpoint_early_stop(True):
    block_output = checkpoint(
        region, boundary_input,
        use_reentrant=False,
        preserve_rng_state=True,
        determinism_check="default",
        debug=False,
    )
```

这里使用PyTorch2.8的non-reentrant接口；`early_stop`通过专门上下文设置，不能当成本版checkpoint函数的关键字。默认`context_fn`保持不变，没开AMP、compile或自定义上下文。

两路共享同一独立模型初值和初始化后的CPU RNG；checkpoint路径不会从普通路径更新后的参数开始。构造、load模型与optimizer、核buffer后，最后恢复CPU RNG。没有Dropout、BatchNorm、自建generator或随计算改变的数值闭包。

每条路径只有一次原forward、loss、backward和AdamW.step。总计2次更新、16个有效目标；checkpoint反向里可能额外进入region，但不会因此多算一份监督目标或optimizer更新。没有验证forward、有限差分、采样、Profiler或计时。

## 先看数值，再看保存方式

代码比较现有两次更新得到的全部logits、平均loss、所有29个参数梯度、一步后的参数和AdamW状态。浮点比较固定`rtol=1e-10, atol=1e-12`，另报告逐位相等情况；非浮点状态和RNG精确比较，不看结果后调容差。

全部参数梯度包含token/position Embedding。这里没有对整数token编号求导，也没有对`boundary_input`调用retain_grad，**不声称逐位置边界输入梯度已经实测**。比较没有新增模型前向或求导请求。

checkpoint的default determinism_check主要查shape、dtype、device及保存结构，不逐值核对输出或梯度，所以“没报错”不足以证明正确。一步参数发生变化也不说明训练效果变好：这里没有更新后再测loss。

## 外层保存槽不是整个内存

两路都在原forward和loss外层使用saved_tensors_hooks。pack返回`tensor.detach()`，图持有这个packed对象，观察器只留元信息和弱引用；不原地修改，不为观察clone数据。unpack返回原packed。

F时点固定为loss已经产生、外层hook上下文已退出、尚未backward或clone输出证据。观察F后释放临时引用，才保存logits/loss副本。两路在F都持有boundary_input、block_output、logits、loss，不让某一路额外留一长串内部激活。

记录分开看：

- pack历史槽数和`numel×element_size`载荷和：可能反复涉及同一存储，也可能有包装对象已死亡。
- F时还能通过弱引用访问的槽、其逻辑载荷和：这是单一时点的可达集合。
- F时按device、storage地址、storage容量去重的集合：同一底层存储只计一次，同时标明它是否也由参数、buffer、输入或命名输出持有。

容量为0的管理tensor仍占一个记录槽，但0地址不证明不同空对象共享了数据。地址不跨路径或时刻当分配身份；dead包装对象也不证明所有storage别名消失。

**只有最内层hooks生效。** checkpoint区域内部用自己的holder/重算hooks，外层观察器看不到全部内部保存和重算临时量；它看到的是区域外操作及输入保存器交给外层的边界/管理tensor。外层集合减小不能直接解释成同样数量的内存被释放：一些权重和buffer仍由model持有。

结果只称“F时外层packed可达存储集合”，不称全部激活、CPU RSS、分配器allocated/reserved或GPU峰值。不追踪反向峰值，不为估峰扩展旧Lab66，不根据字节差写速度或MFU成绩。两路差额如实记录，没有必须下降某个比例的门槛。

## 为什么记录进入和返回

region和各Block只追加不含Tensor的进入/正常返回标记，区分原forward和backward期间的重算。日志的长度和值不参与Tensor计算或分支选择。

early_stop可能在所需Tensor已重建后提前结束，因此额外进入不等于完整再跑一遍函数，尾部返回标记可以缺失。两路原forward共4个Block进入，重算最多再进入2个；最多3次region进入、6次Block进入。实际日志必须保留，不把次数当FLOPs或时间。

无Dropout的结果不能验证随机mask重放；`preserve_rng_state=True`也不回滚任意Python对象、NumPy或模块buffer。课程用固定mask的符号导数解释该边界，不另跑随机种子或第三条路径。

## 运行这份对照

要求Python **3.12**、PyTorch **2.8.0+cpu**。参考结果采用固定配置；你可以把自己的复现写进另一个全新目录：

```bash
python -B -X utf8 labs/68-activation-recompute/run_lab.py --output labs/68-activation-recompute/results/reproduction-v1
```

输出目录必须不存在。CLI没有改变seed、模型、精度、两路更新数或GPU的参数。原decoder、封版设计与固定config启动前核SHA，源码身份保存前后核对。环境/CPU标识只保存在维护结果中。

成功时保存`initial.pt`、`ordinary.pt`、`checkpoint.pt`的原始Tensor证据，以及`run-start.json`和`report.json`。这些证据包含共同初态、原输出、反向后的状态与更新后状态；读回只限本次自己创建且SHA匹配的文件，使用weights_only=True，没有外部pickle或训练续跑入口。

## 失败怎么记录

每个阶段有attempted/completed、当前阶段和已完成数组；外层槽、进入/返回标记直接追加到driver共享记录。普通异常发生时仍尝试保存此前完成的证据和成功文件身份，不重新执行forward、backward或更新。每个文件只尝试保存一次，部分写入不被静默覆盖成成功。

`completed`表示对应调用完整返回。若optimizer.step中途抛错，attempted=1、completed=0，**不能据此断言参数完全没有变化**；部分参数或optimizer状态可能已被修改，错误记录会明确这种未知，也不会自动重试。backward中途异常同样不等于梯度从未写入。

若数值更新完成而保存失败，完成数仍照录；已经保存的文件保留。进程强杀、断电或磁盘不可写时不保证完整保存。

最终8类检查使用已有证据：身份/输入/初态、有限调用、输出/loss、全部参数梯度、一步参数/optimizer、RNG/buffer、同点外层槽/别名、保存身份/可读性。首次固定执行全部通过；它们不覆盖本页已说明的随机算子、多设备和真实峰值边界。

## 参考结果怎样读

| F时点的外层观察 | 普通路径 | checkpoint路径 |
| --- | ---: | ---: |
| 历史pack槽 | 63 | 15 |
| 此时仍可达的packed槽 | 63 | 15 |
| 槽逻辑载荷合计/byte | 34,568 | 3,304 |
| 非空storage组数 | 60 | 13 |
| 同时点去重storage容量/byte | 33,096 | 2,856 |

checkpoint的槽号2是一个容量为0的管理槽，仍属于15个槽之一。这里两组集合容量的差额30,240 byte，不是释放的总内存，更不是峰值节省：外层hooks看不到全部内部保存，部分storage还由参数或边界张量持有。

已保存的数值比较显示，两路原输出/loss（2个Tensor）、29个参数梯度、一步后模型/optimizer/buffer（118个Tensor）逐位相同，最大绝对差为0。两路均实际更新参数，Adam状态的step均为1；没有测更新后的新loss，所以不据此判断语言能力是否改善。

普通路径只在原前向进入region；checkpoint路径在反向再进入一次，Block 0完整返回，Block 1进入后没有正常返回标记，region尾部也没有。这是本次early-stop轨迹，不能写成“额外完整执行了两层的所有运算”。完整事件、槽元信息、比较结论及文件SHA均保留在report.json中。
