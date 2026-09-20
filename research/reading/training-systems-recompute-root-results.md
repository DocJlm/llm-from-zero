# Lab68 首次结果接收

2026-09-20。静态实现和审校先随`8620e88e672d4366955a2a099b51bc18cc1b3f92`推送私有仓库并核远端一致，随后root执行唯一固定入口：

```text
.venv/Scripts/python.exe -B -X utf8 labs/68-activation-recompute/run_lab.py --output labs/68-activation-recompute/results/reference-v1
```

退出码0，工具等待3.35秒，无stdout/stderr。这是整个程序启动/执行/保存/核验的工具墙钟，**不是性能测量**，正文不采用该数字比较速度。未重试、未另做验证前向、Dropout探针或GPU操作。

## 真正完成的量

report的status=complete、complete=true，error=null。原前向、loss、backward、optimizer四类均attempted=2/completed=2；16次有效目标呈现，总region进入3次、Block进入6次。既定8类检查均passed=true，输入/容差/seed没有运行后修改。

root只读JSON中的配置、来源、状态、计数、完整8类checks、两路F集合及全部事件；本次没有另import Torch或解PT。原driver已经对自己写出的3个PT核SHA并weights_only读回；root不把阅读它记录的比较结论称作第二次独立逐Tensor数值计算。

- 两路原logits/loss共2个Tensor全部逐位一致，最大绝对差0。
- 29个参数梯度全部逐位一致，最大绝对差0；包含Embedding参数，不声称保存逐位置boundary_input梯度。
- 一步后的模型/optimizer/buffer共118个Tensor全部逐位一致，最大绝对差0；两路参数均有改变，29份Adam状态step均为1。
- RNG与buffer检查通过。固定模型没有Dropout，不能推广为随机mask或多设备重放验证。
- initial/ordinary/checkpoint自身文件读回比较分别32/244/244个Tensor逐位一致，属于原driver最后一类检查；没有再调用模型。

## F集合与早停

ordinary历史/live均63槽，逻辑载荷34,568 B，60组非空storage容量33,096 B；checkpoint历史/live均15槽，逻辑载荷3,304 B，13组非空storage容量2,856 B。两路dead列表均空；checkpoint空storage列表为[2]，即**一个槽号2**。root看过各组slot与命名别名，非空边界输入和head权重等并没有因外层集合变小就变成不存在。

容量差为30,240 B，但这只是两路各自F时点指定外层packed集合的差额。没有全进程RSS、分配器峰值、GPU显存或性能采样，不写“节省91%显存”等结论；两路地址不跨时刻当同一分配身份。共同初值与证据clone等仍有其它存储。

checkpoint反向事件按保存顺序为region_enter、block0_enter、block0_return、block1_enter；缺block1_return和region_return。它印证提前结束，不能按两个Block入口便推断两层所有计算完整重跑。原前向两路各一个完整region，8个目标的loss各算一次，重算没有新监督目标。

## 文件与版本

report.json为196,263 B，SHA `699d1f7aa538d2f2b2b89a9fedf85614913110af24638f85f96abf22912c4418`。

initial.pt为34,051 B、SHA `0c1f70d4d5461b2dcd27c548f9a4efd9d88df7a1c54a7cc6f510ef1ca5a7db54`；ordinary.pt为203,607 B、SHA `a0adb039fd7b8a50ec864c734d240c108b8c10b447ace78185452f8171cd15da`；checkpoint.pt为203,607 B、SHA `52a2b7eba2f07c2ccbe4a6f9c4df16e1bcf3faac70c09764bbca22bf86d9e110`。另有run-start.json，全部五文件和源身份将汇总到results-freeze.json。

真正执行的config/mechanism/run_lab与执行前8620e88提交相同，原设计与Lab28保持冻结。README在执行后更新结果状态和复现输出目录，原“尚未执行”版本仍在该提交和静态审查SHA表中。环境条件为Python3.12.10、Torch2.8.0+cpu、初始默认FP32再转CPU FP64、intraop1/interop20、deterministic开启；设备标识只保留维护结果，不写读者正文。

独立代理另只读复核文件/JSON/元数据，不再解PT或模型运行。其结论到达后随本结果一批备份；后续1206正文及网站审校不因此额外训练。
