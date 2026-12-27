# OLMo 的括号与新增的训练开关

2026-12-27。复核[OLMo 2 的残差公式](../../docs/zh-cn/models/olmo-history.md)和[OLMo 3 的分支归一化](../../docs/zh-cn/models/olmo-3.md)。[程序](olmo-residual-20261227.py)把两端的配置、模块和残差连接共六个文件取入内存，按[固定文件清单](remaining-model-files-20261227.json)检查 Git 对象和 SHA-256。对相关方法做语法树检查，未执行上游代码。[结果](olmo-residual-20261227.json)另含本书的两个纯算术练习。

## 先查 7B 预设选了哪个模块

以没有手动改写模块名的调用为限。[前版配置](https://github.com/allenai/OLMo-core/blob/0589a034f721f13383d4c1a519df9e6880691212/src/olmo_core/nn/transformer/config.py#L988-L1005)的 3 代 7B 预设复用第 730 行开始的 2 代 7B 预设。后者通过 `kwargs.pop` 给出默认模块名 `reordered_norm`。第 1175 行的构造器传递剩余关键字，第 1723 行用模块名建配置。再查第 256 行的类型选择，落到[这个 forward](https://github.com/allenai/OLMo-core/blob/0589a034f721f13383d4c1a519df9e6880691212/src/olmo_core/nn/transformer/block.py#L300-L309)。

[后版配置](https://github.com/allenai/OLMo-core/blob/adeccd3654097d6b8541f65fce5de53b68551c95/src/olmo_core/nn/transformer/config.py#L1029-L1046)的对应位置为 1029、771、1216、1765、271 行。[后版同一方法](https://github.com/allenai/OLMo-core/blob/adeccd3654097d6b8541f65fce5de53b68551c95/src/olmo_core/nn/transformer/block.py#L312-L321)的语法树与前版相同。先对注意力的输出归一化，再加上输入。第二次加法使用已经更新的隐藏向量。这里没有对其他尺寸、手动覆盖配置或专家模块作统一推断。

拿一对数 (3, 4)，用“第一项乘二”代替注意力。归一化只除以两数平方的平均值的平方根，省去可学习参数与小常数。分支先得到 (6, 4)，均方为 26。两项都除以 √26 再加回 (3, 4)，结果约为 (4.177, 4.784)。把归一化移到分支入口，得到 (4.697, 5.131)。先加出 (9, 8) 再作归一化，得到 (1.057, 0.940)。这样只算一次更新就能看出三种括号的差别。

## 一行选择概率，几次随机抽取

[前版残差连接](https://github.com/allenai/OLMo-core/blob/0589a034f721f13383d4c1a519df9e6880691212/src/olmo_core/nn/residual_stream.py#L13-L19)对分支做普通 dropout，再按系数加回原向量。[后版](https://github.com/allenai/OLMo-core/blob/adeccd3654097d6b8541f65fce5de53b68551c95/src/olmo_core/nn/residual_stream.py#L42-L65)另有按位置指定丢弃率的训练路径。第 44 行把概率扩展到分支张量的形状，第 46 行按元素抽样。训练启用该选项而没有传位置掩码时会报错。更早一层的[配置检查](https://github.com/allenai/OLMo-core/blob/adeccd3654097d6b8541f65fce5de53b68551c95/src/olmo_core/nn/transformer/config.py#L260-L272)会拒绝在非 default 模块上开启此选项。因此两节 7B 课文不需要在原公式里添这个开关。

另取原向量 (3, 4)，分支给出 (2, 4)，保留概率为一半。留下的分量乘二。若每个分量分别抽取，四种等可能输出是 (3, 4)、(3, 12)、(7, 4)、(7, 12)。若整个位置只抽一次，只有第一种和最后一种。两种办法均值都是 (5, 8)，但原向量完全没变的概率分别为四分之一和二分之一。程序穷举的是上述数学模型，没有训练模型或测稳定性。
