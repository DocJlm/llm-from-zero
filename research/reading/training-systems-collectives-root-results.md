# Lab71首次固定模拟与保存核验

2026-09-20。源代码先随私有提交2337ad9备份；README根说明及独立静态审查再push ca8286a1764f6f97320993aa372858e840189c03，远端一致后首次执行。root编写并审读三份生成文件，独立代码审查的两项失败sink与SHA笔误已在首次运行前修复，没有数值试跑。

## 实际执行

唯一生成命令：`.venv/Scripts/python.exe -B -X utf8 labs/71-distributed-collectives/run_lab.py --output labs/71-distributed-collectives/results/reference-v1`，退出0。status complete；1次模拟、61远程消息、7份ring快照、16项检查通过。七算法与元数据检查各attempted=completed=1，没有真实collective、训练更新、随机或计时。不能将工具进程用时当通信性能。

随后在另一个cwd `C:/Users/___________/Desktop`，以脚本/Python/结果目录绝对路径唯一调用`--verify`，退出0：new_simulations=0、real_collectives=0、checks=16；report SHA `abd87826edf4ad7d245bc00cca73852f6bcf9f7f822d66c342d59c5e8410bc17`。只读验证没有导入算法或生成新消息，没有拒覆盖/-O/故障注入扩测。

root直接读取实际report全部顶层元信息、八调用、16检查、四拒绝及七phase输出。ring中点[15]/[26]/[37]/[48]，终点四份[15,26,37,48]；broadcast取root2原数组，reduce非根null为未保证结果标记。变长16配对包括零，结果[100,300]/[210,310]/[120,121,420]/[230]；子组映射[1,3]及每坐标来源明确，未仅凭world同值判定。所有输出有原始(rank,coordinate)来源。

world均值的Fraction为15/4、13/2、37/4、12；子组15/2、13、37/2、24；全局目标均值2，错误rank均值1。它们来自固定元数据算术，不是自动求导得到的新训练梯度。四拒绝均new_messages=0。

## 保存身份与边界

四结果：report.json 97801B（SHA见上）；source_manifest.json 1198B SHA fa9b1926d6bc7cfc95a01b2e4a4c38596cd2fcc2d3e18853abcd35bb2b88981c；config.json 3342B SHA 2f3f4677bfdedd50e00c3f1b8a2f305a310d257ea81a7a8cd2ef56feec52365b；artifacts.json 562B SHA45bf2b1b8b1ad342447b06740eabc20ee9bc43b30f6e5f2ea322f23d66b8047a。源/设计身份由来源清单绑定，最终独立结果审查与freeze另记录。

现行README只在此次成功后补实际状态，未改mechanisms/run/config或原结果包；静态作者检查仍保留首次执行前时态。正式页添加实际结果读取入口，保留真实Gloo与GPU为设计。没有将Python逻辑载荷当物理网络包、带宽或后端正确性证据。独立结果review只读核对，不再执行模拟。
