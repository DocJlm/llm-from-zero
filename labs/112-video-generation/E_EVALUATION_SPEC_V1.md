# E：视频评价的有限机制与源码检查（预先规格v1）

本规格先于第一次执行落盘。九组检查只用解析分布、人工特征、人工光流和人工检测标签，CPU运行；不读取真实生成视频，不下载/加载I3D、DINO、CLIP、RAFT、AMT、GRiT、MUSIQ权重，不执行VBench全入口、投稿包装或分布式通信。不能将数值称为模型的FVD/VBench实测。

来源固定为Vchitect/VBench提交`fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490`，完整文件身份由研究manifest校验。按白名单提取原AST定义，不改函数体，不执行模块级导入/入口。每次执行记下来源完整文件、定义范围和SHA；环境用当前Python、NumPy、PyTorch CPU与OpenCV，实际版本进入报告。

| ID | 独立预期与判据 | 实际执行范围 |
| --- | --- | --- |
| E01 | 一维均值0/1、方差1/4的高斯平方W2为2；零均值、协方差diag(4,1)与[[2,1],[1,2]]结果为9−2√(10+4√3)；两种不同离散分布的均值方差均0/1可给0 | 原创对称PSD平方根与显式ddof=0矩估计；不调用TF-GAN/I3D |
| E02 | 参考[-1,1]、生成[1,-1]全体矩距离0，单元素批次的均值平方差平均4；条件逐一互换也可整体0而条件误差4 | 原创标量分布反例；单元素批次用退化总体方差0，只说明非线性汇总，非推荐实际FVD样本数 |
| E03 | 三帧恒定得1，黑白黑得0；单帧原函数NaN，保存RuntimeWarning，读者入口应拒绝T<2 | 原mae_seq/calculate_mae/cal_score；get_frames替换为人工uint8 RGB数组，实际cv2.absdiff；无解码与静态过滤模型 |
| E04 | 20×20人工流有20点幅度10，其余0，top5%均值10；256²、T16阈值6需4对越阈，恰好6不通过；T2原count_num=0使[0]也True | 原DynamicDegree的get_score/set_params/check_move，绑定到空对象；跳过构造器和RAFT |
| E05 | 两帧e1,e1得1；四帧e1,e2,e1,e2得1/6；单进程原汇总3/8，模拟world_size>1分支为7/12；e1,−e1经负余弦截断得0 | 原subject_consistency及compute包装；恒等特征模型/变换、内存帧、torch.hub.load受控替代；模拟gather已有记录，无DINO/MPI/GPU |
| E06 | 8个人工标签帧仅1红球1蓝球符合，颜色条件分数1/2，覆盖2/8，全帧成功1/8；另一段零覆盖被原包装排除，全零覆盖原函数ZeroDivisionError | 原check_generate/color，load_video与检测输出替换；不运行GRiT |
| E07 | 全部原始维度取各区间中点，Q=S=total=1/2；Q=1/S=0总分4/5；只将dynamic归一值1/2→1，总分增加2/65；原归一化不截断；读者拒绝缺失维度/非有限值 | 原四个纯分数函数与常量赋值；不执行submission/解压/上传 |
| E08 | 补充材料A4四个subject点，Spearman=4/5；Pearson四舍五入到4位=.9651，与表中标作rho值相符 | 原创相关系数计算，使用表中已舍入数值；不是重跑人类标注，不推断作者内部代码 |
| E09 | 原middle采样vlen3取8得到[0,1,2,2,2,2,2,2]；16取4为[1,5,9,13]；12/20fps按round(fps/8)取步长2，实际等距速率6/10 | 原get_frame_indices；动态fps间隔另作公式计算，未调用视频解码。读者预检拒绝空、单帧、非有限或非正fps、未覆盖任务，不把49/8=6.125秒报成原短视频标准套件 |

原创适配`e_evaluation_interfaces_v1.py`提供透明的矩距离和有限值/覆盖预检；它不是上游修复，也不将全部失败样本自动变成0分。缺失、拒绝、生成失败、解码失败、指标异常和静态过滤排除需要分别保存，并同时给原任务分母与有效分母。

执行命令：`python -X utf8 labs/112-video-generation/e_evaluation_probe.py --output labs/112-video-generation/results/e-evaluation-first-v1`。输出目录必须不存在。脚本先保存输入身份，逐项捕获异常，最后写报告；所有失败原样保留。九组结束后只有失败项或新问题才需要限定复核，不能抹去首轮报告。旧A/C/R检查均不重跑。

论文依据：FVD arXiv1812.01717v2的高斯拟合距离、CVPR2024 VBench正文和补充材料。当前2026代码快照不等于论文发表时的精确历史实现。完整提示列表、所有第三方网络、VBench++/2.0论文及长视频管线不在本批阅读或执行范围。
