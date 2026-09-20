# Lab 46：输入怎样通过路由、专家与位置条件

Python3.10+、PyTorch；已验证Python3.12.10/Torch2.8.0+cpu，CPU float64。固定原创3个二维输入、3组2×2专家矩阵、9位置QKV；无需权重、网络、API或GPU。

```sh
python labs/46-llama-routing/checks.py
python labs/46-llama-routing/run_lab.py --output labs/46-llama-routing/results/my-run.json
```

已有PyTorch环境可直接运行；独立环境可用`python -m pip install torch==2.8.0`。脚本支持绝对路径及异cwd运行，输出按调用目录解释、默认拒覆盖，换新文件名保存。

`mechanisms.py`将top-k分数的sigmoid乘到专家输入；对照先输出再乘门（一般不相等）和全专家零输入评估（无bias时相等）。共享分支显式为原创`.25*x`，并非官方shared SwiGLU。保留可微选中分数，示范router一次真实MSE更新；top-k索引在测试点附近不变，对相等分数采用较小专家号优先的实验约定。

位置实验接收绝对位置，比较同块因果、滑窗、全局；提供阶梯式Q倍率，但没有重复实现RoPE或完整iRoPE模型。完整前缀/分段/逐token计算与无Torch的逐元素oracle对照。资源表分别列全层全长预分配、理想同块保留上界、单层KV展开暂存；不测真实GPU内存。

参数账对实际router和专家张量逐项计`numel()`，并按每token实际选中的索引计所用参数集合。d=2、top-1时，E=3/h=2有42个驻留权重、每token使用18个；E=6/h=1有48个驻留权重、每token仍使用18个。router分别有6/12个参数，均已计入。共享`.25*x`无可学习参数。假定每权重2字节时是84/96字节，当前float64张量自身则占336/384字节；这些都不是FLOPs或进程显存峰值。

采用`results/reference-v2.json`，原`reference.json`原样保留，旧版没有专家参数账。新结果保存主要输入、选中索引、形状、计数、更新前后结果及源码SHA；专家矩阵和注意力Q/K/V由固定源码重建，并未全部逐项存入JSON。25项测试覆盖独立scalar oracle、有限差分router梯度、偏置反例、缓存非零起点、未来不可见、温度边界、非法参数、KV元素计数，以及独立标量身份枚举、top-k/批量复用、精度条件与参数反例。输入门输出第一行约[.411795,-.166978]；错误输出门约[.469135,-.192802]。router一步MSE由.072700607降到.072664761。测试不是完整Llama4训练或生产内核验收。

必要固定原始来源见[`sources.json`](sources.json)；机制推导与6道练习见对应实验教程稿。
