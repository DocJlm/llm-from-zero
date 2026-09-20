# Lab69首次固定运行与只读接收

2026-09-20。唯一正式命令为 `.venv/Scripts/python.exe -B -X utf8 labs/69-kernel-tiles/run_lab.py --output labs/69-kernel-tiles/results/reference-v1`，退出0。执行源已在 `e93296211bbb439b927fb76cf15876807f511e3e` 私有备份；没有重试、预演、GPU、Torch/Triton导入、训练、反向、随机数或计时样本。工具记录的进程耗时不作为机制benchmark。

实际三候选、三独立参照全部完成；63个有效输出各恰写一次；S候选/参照各15次math.exp，总30，attempted与completed一致。V/S/M具名检查分别5/11/11，总27项均通过，另有driver成功预算条件。V/M整数解析对照通过；S所有输出有限、非负、首行均匀，后两行相等，三行fsum均为1.0。M最后输出210。

root未再次调用机制、参照或exp。实际只读JSON，核每个逐组文件与report内对应group对象完全相等，检查run-start与V/S/M四文件的保存身份，以及报告中四份生成源的当前字节身份；均吻合。后续README只更新结果状态和读者新目录命令，执行时README字节保留在原Git提交/报告身份，不能用后来的README替代。

报告记录V26次输入读取/13输出，S15/15，M108/35；单位为逻辑元素访问，不称GPU事务或实际DRAM字节。结构核对包括S的program/逻辑行列/真实stride/值，M末组高度、K零填充、加载环绕与未环绕输出所有权。数值相同不能代替这些检查。

| 结果文件 | 字节 | SHA256 |
| --- | ---: | --- |
| report.json | 93120 | 2bf2de9abe77f183a2b0da0724aa3dfe78e1f304bc5a8315ec61f8fedf994603 |
| run-start.json | 3107 | 0d212d5dfb673bd8ce4e335d70fb2bcbb703eeb4cefb7f692be17a65fc0a95ff |
| V.json | 6856 | cdd8d9363db260b9de171e1dae994672fe8d853397d1c5593cb8b2884a3ae77a |
| S.json | 11400 | ea13a19e5f300f7bfb26898cc9e5e1050115a2b977bd8adcdd5c2cbe772f6028 |
| M.json | 54257 | 8cd3b200282242bf2dabda7c170c3588d938d7ae3b634cd368db0614d1b06b5b |

本次支持固定CPU索引与前向算术机制。不能据此推断一般shape、FP16/TF32乘法、GPU编译与并行竞争、内存峰值、吞吐或训练加速。拒覆盖、异常保存等分支做了静态审查，未新增故障探针；不把正常首次成功推广为所有失败分支都已动态验证。
