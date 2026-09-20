# Lab35：MLA压缩计算与AttnRes深度来源

原创小张量CPU实验，24项针对性检查。无权重下载、上游模型导入、GPU、API或完整模型训练。仅检查指定公式、数据流和条件资源量。

## 运行

```text
python -m pip install -r labs/35-kimi-k3/requirements.txt
python labs/35-kimi-k3/run_lab.py
python labs/35-kimi-k3/check_examples.py
```

参考Python3.12.10/PyTorch2.8.0+cpu，主计算float64、单线程。已有兼容环境可省略安装。默认只打印JSON。保存到新目录：

```text
python labs/35-kimi-k3/run_lab.py --out labs/35-kimi-k3/runs/first
```

已有目录被拒绝。实际参考输出为`validation/default/report.json`，含全部输入/结果/条件/环境/代码SHA；测试原始输出为`validation/checks.json`。

## 六个计算对象

1. 两头、三个token的MLA。已过latent归一化接口的C为3×2，共享B为3×1，内容/值每头2维。比较显式展开K/V与吸收K投影、先加权latent再V投影，两条路径都保留共享项、因果mask和query相关sigmoid输出门。
2. 因果隔离、逐前缀重算、前向及输入/投影梯度一致性。标量Python循环独立形成K/V并计算softmax。前缀重算没有实现持久增量缓存或测速。
3. AttnRes来源[S,T,D]，只在S轴softmax。key作RMSNorm，value保持原值；参数查询固定，但权重由输入来源变化。
4. 两个完整decoder层的块管理，使用明确给出的常数子层输出；确认空partial不入源、embedding不重复、末尾不满块保留。在线softmax保存max、exp-sum、未归一化value-sum再合并。
5. Linear与K3门的log范围；简单KDA状态顺序；SiTU坐标界与后续投影放大。未调用FLA或执行BF16核。
6. 指定K3配置的MLA payload：BF16/B1/T1048576时展开1440GiB、条件压缩27GiB。KDA单份递归矩阵明确假设float32则414MiB，排除卷积历史与多个快照等。

## 实际结果

MLA最大分数差1.665334537e-16、概率差5.551115123e-17、乘门输出差1.110223025e-16，逐前缀与整段输出最大差0。AttnRes在线合并差1.110223025e-16。

第一个token的三个深度来源权重约[.593334,.101291,.305376]，第二个约[.137632,.806211,.056156]；零查询分别得到来源均值。两个块最终来源[2,0]/[1,2]/[1,0]，平均为[4/3,2/3]。

A0/z8的16步逆保持率log：Linear128.00537、K3 79.97317；BF16 max的log88.71893。只检查局部范围，未证明所有中间值都安全。交换两个键值写入后状态由[.8,.5]变[1,.25]。SiTU在输入100时为99.93293，后乘500得到49966.46499。

## 实现边界

这是结构接口的算术验证，没有完整Q低秩投影/输入编码、输出投影、视觉模型、MoE路由训练、量化或生产缓存分配器。AttnRes的常数子层输出不是训练轨迹。源代码里NoPE仍保留共享64维支路；真实参考cache展开K192/V128，与理想压缩方案分别计量。K3公开训练NotImplemented/MTP配置0等边界在正文解释，本实验不尝试补造完整训练器。

主要函数要求非空有限CPU float64及明确shape；内部softmax摘要由配套流程传入对应形状。数值容限针对这些小算术，不能泛化到低精度/其他后端。`sources.json`记录固定出处及实际阅读范围，旧研究与根代理实验只读。
