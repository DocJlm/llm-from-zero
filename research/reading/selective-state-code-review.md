# Mamba 官方历史源码：选择性扫描、离散化与 SSD 的有界阅读

日期：2026-09-20。静态阅读；没有导入、运行、安装或修补上游代码。

官方仓库：[state-spaces/mamba](https://github.com/state-spaces/mamba)。核 `refs/tags/v2.2.2` 固定提交 `8ffd905c91d207f5c0cc84fc2a2fb748655094f0`；选择理由是稳定指向同时包含 Mamba-1/2 的历史版本，**不声称就是论文所有实验的训练代码提交**。当前官方入口还包含后续研究，不能用当前默认分支冒充2024年配方。

本地根 `.references/selective-state/repos/mamba/8ffd905c91d207f5c0cc84fc2a2fb748655094f0/`。下载 ZIP SHA-256 `02860e085705a52eb3f10c4d618a45e440e26612eba1b999611f47d0a5863d1a`。全仓65文件已建立身份清单，但只有下列文件/行段计为读过。

## 实际范围与文件身份

以下行号以固定提交为准。部分文件输出附带了少量相邻代码，不把未完成的整段函数算完整审读。

|文件|实际阅读范围|SHA-256|
|---|---|---|
|README.md|全文1–241，含安装、接口、模型表、评测、精度、初始化说明；命令均未执行|`c78a2bfcebbc22ac5746faad9be4c4ef28e86684afd015d4b4c584b04aa018af`|
|mamba_ssm/modules/mamba_simple.py|全文1–294，含init/forward/step/cache|`a17e4c51b582dc0d4d690a649eba521cd0c1ee3dc8f0473a0967cdc9ec0874e3`|
|mamba_ssm/modules/mamba2_simple.py|全文1–199|`db071a9abe29a3b2f3ca08b9e0b8c4d30b8e6a866290b8578c4f8a68c1b7d8fc`|
|mamba_ssm/modules/mamba2.py|全文1–381，含并行参数接口、forward/step/cache；调用的并行库和kernel未因此算已读|`00047ab959febb752c0d95bac138f198478e73c3ae636604e7b3e86db7889aa2`|
|mamba_ssm/modules/ssd_minimal.py|全文1–103，含两个segsum和底部CUDA演示；未执行|`6442a9fe25a6792258df657392ab1fab4dd873ee777d9dd5783cc76030218e07`|
|mamba_ssm/models/config_mamba.py|全文1–18|`2a72c1686f775b56547e39ca4406ba10148d12fd7a791c57ce2ba85126010fcd`|
|mamba_ssm/ops/selective_scan_interface.py|部分：1–210、311–357；SelectiveScanFn、scan_fn/ref和inner_ref完整，MambaInnerFn只读forward前部，未读211–310|`fe606b4c7e81b47bb091cf59dc474aece1112a6ca01eb6f22309090e56030bc4`|
|mamba_ssm/ops/triton/layernorm_gated.py|部分：1–72、373–437；重点完整rms_norm_ref(18–39)、两个norm类和尾部wrapper；未读73–372的kernel/完整autograd|`eb6252e247b90f1c8a75946efbc1a221e0c4da701b6757ddae49f3495cf7a42f`|
|tests/ops/test_selective_scan.py|全文1–247；只检查测试覆盖与实际启用decorator，没有运行|`bca1e9f9daa75271180cd41f64c66936b7439adb7b1f100a3a8c605d35f180c4`|

七份文件全文，两份部分。未审阅 CUDA/Triton selective scan、SSD kernel、并行通信具体实现、LM组装、推理benchmark、generation和其余tests；未追到其他仓库。65个文件下载/哈希不是65个文件通读。仓库清单未包含完整预训练数据和任务配方配置；18行 dataclass 只是模型配置接口，不是300B训练复现方案。

## Mamba-1：先把状态、动态系数、学习参数分开

`mamba_simple.py` 默认：状态N=16、短卷积宽4、expand=2、`dt_rank=ceil(d_model/16)`。令外宽d，内宽D=expand*d，batch b，长T：

- 输入 `[b,T,d]` 经 `in_proj` 得x/z两支，内部排成 `[b,D,T]`。
- x每通道独立做短因果卷积和SiLU；不是跨D混合的全连接卷积。
- `x_proj` 从D输出R+2N，得到低秩Δ中间量 `[b,T,R]`，B/C各 `[b,N,T]`。
- `dt_proj.weight` 把R投到D，加入bias再softplus得Δ `[b,D,T]`；B/C在D通道间共享。
- `A_log[D,N]` 是训练参数，实际连续A为 `-exp(A_log)`；初始第n个取 `-(n+1)`。Δbias通过softplus逆初始化到约0.001–0.1。
- SSM fast state `[b,D,N]`，每输入token更新；局部卷积另有 `[b,D,d_conv]` 缓存。
- 读出后加训练参数 `D_skip[D]*x`，乘 `SiLU(z)`，投回d。这个D_skip不应与通道数D混淆。

负A和正Δ使每个离散衰减 `exp(ΔA)` 在(0,1)；不保证完整模型所有信号/梯度都受控，因为B/C、输入投影、门、层间堆叠仍可放大。Δ/B/C是输入决定的激活，不是每遇见一个token就新增一份优化器参数。

主要投影约 `3*expand*d²`，不是精确总参数。还应加 `D(R+2N)` 的x_proj、`DR+D` 的dt_proj、`DN` 的A_log、D的skip、卷积权重与bias等；是否有线性bias按配置。默认内核缓存与模型权重各算一本账，不能把fast state当优化器状态。

## 核心离散化与论文背景公式不完全相同

`selective_scan_ref`（91–157）实际算：

`a_(b,d,t,n)=exp(Δ_(b,d,t)*A_(d,n))`

`h_(b,d,n,t)=a_(b,d,t,n)*h_(b,d,n,t-1)+Δ_(b,d,t)*B_(b,n,t)*x_(b,d,t)`。

再沿N用C读出。B/C也支持固定 `[D,N]`、动态 `[b,N,T]`、分组 `[b,G,N,T]`；组数必须与通道展开相容。reference先把u/Δ和实B/C转float32，返回输出转回原u dtype，所以不能假定传float64便得到全程float64 oracle。复数B/C按实虚打包转换，最后实部乘2；课程首段只用实数，不无解释带入这个2。

Mamba-1 `step`（237–250）、Mamba-2 `step`（307之后）和minimal的连续→离散调用均确认输入项是 **Δ B x**。精确零阶保持则为 `A^-1(expm1(ΔA)) B x`（标量形式；A=0取连续极限ΔBx）。这不是任意Δ下完全相等的公式。

可复算例：A=-1、B=1、Δ=ln2、旧h=1、x=2。两者衰减同为0.5；精确ZOH写入系数0.5，h新=1.5；实际简化输入系数ln2，h新=0.5+2ln2≈1.886294。论文定理1的sigmoid门值推导属于精确ZOH条件，不能移成官方代码恒等式。小Δ下输入系数一阶近似相近，且B本身可学习，但这不能抹去数学区别。

`selective_scan_fn` 明说返回last_state的梯度**不进入其自定义backward**；forward取了last_state并不意味着能拿它无条件拼接完整跨块反向传播。reference从零状态开始，也没有initial_state参数；不要给读者虚构它支持任意训练续块的合同。教学CPU递推要自己明确非零初态、detach和梯度是否贯通。

`mamba_inner_ref` 名称虽有ref，实际上仍调用causal_conv1d和`selective_scan_fn`，后者依赖CUDA扩展；它不是独立纯PyTorch CPU oracle。不能只看函数名字判断可运行环境。

## Mamba-2：head宽与state宽、parallel projection与门

完整 `Mamba2` 默认N=128、P=64；`Mamba2Simple` 默认N=64、P=128；论文/README举例也有64或128，必须写明采用哪份配置，不归纳成唯一默认。单卡完整SSM内宽D，H=D/P。

共同投影 `z,x,B,C,dt` 来自同一输入，输出维 `2D+2GN+H`；这就是论文所说的并行生成，不是先从x再生成B/C/Δ。卷积作用于拼在一起的x/B/C（D+2GN通道），Δ和z不走这一短卷积。B/C形状 `[b,T,G,N]`，G个组共享给H个heads；Δ `[b,T,H]`；连续A每head一个标量，离散a为exp(ΔA)。

fast state实际 `[b,H,P,N]`，元素数bHPN。增大N增加每head存储，增加P同时改变head数量时要固定D再算，不能仅说“状态N倍”。完整版本还允许 `d_ssm<D`，剩余通道作为门控MLP；首个教学式应先取d_ssm=D，避免无解释省掉额外支路。

默认 `norm_before_gate=False`，依据 `rms_norm_ref` 确认为先 `y*SiLU(z)`，再RMSNorm，再out_proj；不是Norm(y)*gate。完整Mamba2在分组规范下传group_size以服务并行切分；通用RMSNorm也可选另一顺序，读配置才能知道。

完整forward用 `-exp(A_log.float())`，而simplified没有显式float转换；全模型混精、参数存储精度、状态精度分别决定数值行为，不把论文所有精度行为从一个变量dtype推出来。README还指出Δbias重初始化可能破坏专门初值。

完整cache含卷积状态与SSM状态，两者都需要跨token保存，也都需要在独立新序列前重置。cache长度不随已读T增长，是固定层配置下的状态内存陈述，不等价于模型完整理解无限历史。全序列训练激活仍随T增长。

## SSD minimal：公式、维度与实际算法

`ssd_minimal_discrete` 全文核心在34–78，输入X `[b,T,H,P]`、log衰减A `[b,T,H]`、B/C `[b,T,H,N]`，同dtype、T能被block_len整除。虽然函数注释只列Y，实际返回 `(Y, final_state)`；入口initial_states应有 `[b,1,H,P,N]`，返回final为 `[b,H,P,N]`，两者不能不加块轴就直接互传。

底部test以单group的B/C `[b,T,1,N]` 广播到heads，因此接口说明和具体示例有共享group的区别。输入转换明确为 `X=x*dt.unsqueeze(-1)`、`A=A_cont*dt`，B/C保持；不要把已乘dt的X又在递推内乘一次。

两版segsum都计算i≥j时 `Σ_(k=j+1..i) A_k`，对角为0、上三角为-inf。旧版用两个大前缀和相减；新版先构建严格下三角、再cumsum，减少相近大数相减造成的消失。新版仍有矩阵内存/其他累加误差，不是普适精确算法；第2步decay_states仍采用prefix差，不能称全文已无消减误差。

四步与论文相同：块内输出；独立块末state；跨块矩阵求所有真边界state；入口state到块内输出。第3步当前实现有块数平方矩阵，阅读记录已经明确它和线性理论实现不同。

底部 `test_correctness` 固定CUDA、seed42、batch1、T2048、chunk64、总宽2048、P64、N64、float32，构造fused与minimal输出，但此提交函数末尾**没有allclose断言**。本次只读未跑，不能把它的名称写成“官方测试证明通过”。

## 与 CPU 教学复制直接相关的静态问题

不修上游，不扩张成内核审计，仅阻止后续教材照抄错误路径：

- `mamba2_simple.py:168` 的PyTorch Conv1d备用分支没有裁剪到原T。padding=k-1、kernel=k的stride1卷积输出T+k-1，默认k=4时比Δ序列长3。与Mamba-1显式 `[..., :seqlen]` 不同，不能直接当CPU演示。
- `mamba2.py:231` 同一备用分支写 `self.dconv`，初始化属性是 `self.d_conv`；即使只改名字，所写尾切片也不是把输出裁到T。该分支静态不成立，未运行确认错误栈。
- `ssd_minimal.py` 顶层仍导入Triton组合kernel；`selective_scan_interface.py` 顶层导入CUDA扩展。单独数学函数看似可在CPU算，不代表整个模块可直接无依赖import。
- 这些来自固定历史tag，不据此声称当前官方版本仍有同样问题。教程应独立实现小数学oracle，再链接固定源码讲生产实现如何组织，而不是提示初学者修整个GPU仓库。

## 官方测试实际覆盖，不能从注释猜测

`test_selective_scan` 当前启用float32实数、长度128/256/512/1024/2048/4096、动态B/C、组1/2、有D/z/Δbias/softplus/last_state；很多更广dtype/固定B/C选项只是注释。它检查输出、末state和输出loss相关参数梯度，不测试来自末state额外loss的梯度。容差因dtype/变量有区别。

`test_mamba_inner_fn` 启用float32输入、实/复A、长度128、B/C固定/动态，检查前向；末尾多项梯度allclose已注释。不能写成“全精度、所有分支、前后向均已验证”。本任务没有执行这两项或任何其他测试，以上是覆盖阅读，不是测试通过记录。

## 交接边界

代码读到足够支撑910的递推、离散化、选择、shape、SSD四步、状态续接、门/norm解释；不支持对所有GPUkernel正确性/性能、TP/CP可扩展性、所有precision组合给独立认证。未下载权重、未启动模型、未安装上游、未花GPU预算。原文与源码研究已落盘，实验只给设计建议，不修改课程和Lab。
