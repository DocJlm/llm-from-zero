# Lab70首次真实结果与保存复核

2026-09-20。执行来源已先私有push `fac8ea6c0d342c0cedb1f2bf130bbcfb2c01d7cc`。root与独立代码审查完整接收固定实现后，唯一执行 `.venv/Scripts/python.exe -B -X utf8 labs/70-attention-tiles/run_lab.py --output labs/70-attention-tiles/results/reference-v1`，退出0。整个CLI约0.51秒只是工具进程耗时，不是算法benchmark。

## 实际发生与结果

报告status=complete；dense前向8、tiled前向6、Jacobian反向1、rebuild反向1，attempted/completed均一致。十组具名检查通过。没有额外完整前向、自动求导、优化器、随机或GPU；差分的六次F已包含于14F。分块反向内部8个score/8个exp被如实记录，没有伪称不重算。

root直接读保存的五行O/LSE、十组检查/三差分详细值、16次调用统计。全部调用记录合计120次score、136次exp、56次log；这些是Python辅助函数计数，不是GPU指令数。Bc3的逻辑块最多6槽、Bc2最多4槽，保留日志和稠密P另占空间，不当内存峰值。

三个差分绝对误差依次4.846734125152352e-12、2.8279600883251987e-12、6.089573290068984e-13，均低于预定对应门限；不由三坐标推广所有38个都做过差分。38个解析梯度两路径全部通过比较，五合法集合、四种空/非空合并转换与末行最大值变化检查通过。真实保存值被用于正式页表格，表中只按六位小数呈现，没有重新执行算法生成一份“干净结果”。

## 保存只读核验

从另一个cwd `C:/Users/___________/Desktop`，用同一Python、脚本和结果目录绝对路径执行一次 `--verify`，退出0：numeric_replay=false，new_forward_calls=0、new_backward_calls=0、checks=10。report SHA `19af49263b965ff2235e856d2346aaa9fe41d4e9b0ac5f4ec2993274f3ad2b5e`。该CLI只读JSON/SHA并作保存值算术，不导入机制或调用exp。

root另用独立标准库文件读取核三生成来源+四设计的字节/SHA均一致，读取两反向保存数组的差，不调用算法。独立结果review由第二人另作，只读结果，不重跑。README只在首次结果后修改当前状态；它未列作生成来源，数值源码、config和设计未改。拒覆盖、-O、异常保留分支已有静态审读，未再加动态故障矩阵。

四结果身份由现有artifacts与后续results-freeze保存：report 121141字节；source_manifest 1464字节；原config1535字节；artifacts567字节。这个范围不验证GPU编译、吞吐、显存或模型质量。首次没有失败或自动重试，原始结果文件保持原字节。
