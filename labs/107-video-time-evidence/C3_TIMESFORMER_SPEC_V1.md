# C3：TimeSformer有限实现合同

固定上游a5ef29a7b7264baff199a30b3306ac27de901133。只检查小尺寸CPU张量与作者标量优化器，不下载预训练权重，不做视频语义测评、训练收敛或多GPU实跑。

原vit的Mlp/Attention/Block/PatchEmbed/VisionTransformer类体通过AST原样加载；不执行自动下载的包装类或仓库导入。使用真实einops0.8.1隔离wheel与已有Torch，工具旧torch._six的Iterable仅映射到collections.abc。所有DropPath概率为0，不用替身实现。有限样例的Identity归一化、零/恒等投影、带编号CLS是作者指定条件，不能当成发布模型的默认参数。

13例：T01实际Conv2d与BT/N轴；T02完整小核心前向的空间/时间插值和NT顺序；T03在pos_drop后人为写不同CLS编号，核x[:B]来源，并以T02默认相同CLS对照；T04实际初始化遍历是否包含ModuleList及所有temporal_fc是否置零；T05/T06原divided/joint Block的均值注意力数值；T07真实前向二维插值与原加载器插值语句的一维结果；T08原decoder索引/采样函数；T09原TestMeter.update_stats与softmax均值对照；T10原训练更新分支在10微批/累积8的标量SGD结果；T11原日志样本数表达式在Tensor与list输入的差别；O01同训练分支遇未使用参数None梯度的指定异常；O02原pickle.dump语句实际保存两份labels。

参考由标准库独立计算，实际值不得回填冻结JSON。Torch双精度核对容差atol1e-10、rtol1e-10；整数/形状/布尔/字符串精确。T01/T02坐标像素是作者编码数字，不是RGB图片。T05/T06的Q/K零、V/输出恒等，保证可手算；MLP零、dropout0、归一化Identity。T10是一个标量参数、目标1、loss=(w-1)^2/2、SGD lr0.1，无动量；O01另有一个未参与loss的参数。

本批只取得einops纯Pythonwheel并解到忽略目录，系统环境不安装新包；缺包不是用模拟轴操作代替原实现的理由。依赖源代码未通读，不计论文阅读。运行前先冻结四材料；首轮结果写新目录，任何失败保存并先确认终态，不以改期望掩盖失败。C3不是原2021环境、完整训练入口或预训练效果复现，D仍承担完整推理/训练实验设计。
