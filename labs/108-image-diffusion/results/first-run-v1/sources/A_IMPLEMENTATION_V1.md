# A1实现边界与首次执行办法

本说明补充已冻结的A_SPEC，不修改原输入或期待。代码均为本项目原创Python标准库计算；不导入作者TensorFlow源码。`schema.py`只解析/校验，`core.py`只计算，`verify.py`读取已完成的实际结果与解析参照比较，`run.py`负责一次性保存。

- 标量/矩阵用binary64；累积alpha通过log1p构建，方差通过expm1保持小值精度。数据原件保留字符串分数；实际结果为JSON正常双精度往返数值，不把数值round成期待。
- 时间t为1…T，干净边界0只用于内部系数。`cross_time_covariance`要求两个严格递增时间；`stationary_gaussian_reverse`和`noise_loss_weight`要求t≥2，用于指定中间步问题。marginal的path_noise可省略，但本版A1参照是完整12例固定字段，不能通过删参照字段弱化检查。
- `reverse_mean_clip`同时报告未clip/clip的均值，新增噪声采用tilde-beta且首步mask为0。这是给定数值的合同，不是所有模型的统一采样器。`noise_loss_weight`只接受clip=false，两个方差选择为posterior/beta，另返回方差KL常数。
- A10用erf/erfc计算区间概率，正侧使用生存函数差以减少尾部相减损失；全部bin均保存。极端合法浮点参数可能有下溢0值，`underflow_bins`据实列出，不改成正数；指定均值0/标准差1例必须全部正且和为1。任何非有限计算结果保存为计算错误，不能写非法JSON。
- 图像显示是独立副本，先clip，再缩放至0…255、向下取整。计算数组不变；计算器记录前后比较，运行器另深拷贝核查输入不变。
- 文件级JSON拒绝重复键、NaN/Infinity、1e999等转换溢出、超过1MiB。每种op精确字段、参照字段和类型在创建输出前完成校验。17条预期拒绝在此阶段只调用输入校验，不调用计算器；保存其稳定错误码和输入SHA。正常case失败不会阻止其他正常case留下实际结果。
- 输出含原输入/参照副本、六个实现/合同源副本、12逐例实际计算和比较、拒绝及错误报告、环境时间和文件身份。已存在的路径或符号链接一律拒绝，无覆盖/删除行为。数学比较之外，A05另用联合高斯协方差/创新式核后验，A09做四个中心有限差分，A12比较均值路线与噪声权重路线。

首次运行命令（执行结果以results与研究接收记录为准）：

```powershell
python -X utf8 labs/108-image-diffusion/run.py --out labs/108-image-diffusion/results/first-run-v1
```

成功需要12正常/17拒绝全部符合参照。不会启动随机采样或训练；A完成也不等于B/C/D完整实验或扩散模型质量已验证。
