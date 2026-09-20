# Kimi Linear 原报告与核心参考实现精读

日期：2026-09-20。任务限原理、证据与课程可用材料，暂不写课程正文。605/606与Lab28保持冻结。本记录不把后续Kimi K3的bounded log-decay等设计倒灌进原始KDA。

## 固定版本与真实阅读范围

- MoonshotAI/Kimi-Linear固定提交：`8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3`。
- 报告：`tech_report.pdf`，28页；SHA256 `74f2523f14f52b8a0ba314f8ca3d96d14a1efff2b12aad191e43dd76cc23bf46`。
- 实际通读：物理1—28页全部文字与28张逐页图像，包括正文、图1—7、p15双栏Listing8、表1—9、126条参考文献目录、贡献者页、附录B两项证明、附录C完整伪代码、附录D。参考文献目录读到不等于126份外链论文已读。
- README全部文字/示例/引用条目已读；README远端图片没有单独下载查看，但报告中的相应架构/性能图已看。README中的`trust_remote_code`示例没有执行。LICENSE未读，不计本批全文。
- 原获取manifest `research/manifests/kimi-primary-kimi-linear.json`只读不改；缓存保持固定提交快照，不把PDF修改为“修正版”。
- 核心参考实现由报告README明确链接的FLA获取，选择`naive.py`在2025-11-01之前最后一次改动提交：`f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641`（2025-10-31 16:12:08Z）。这是本任务按时间选定的发布时期参考提交，不是报告指定的训练代码版本。读取`fla/ops/kda/naive.py`、`fla/layers/kda.py`、`fla/ops/kda/gate.py`和`__init__.py`全部文字。仅这四文件，不冒称FLA全库通读、全kernel审计或实际模型权重实现验证。

## 逐页笔记（全部页的文字与图像均已看）

| 物理页 | 实际内容与知识点 | 教学观察/证据边界 |
|---|---|---|
| 1 | 摘要、图1；48B总量/3B激活；1.4T公平比较；MMLU-Pro51.0、RULER128k84.3；图1b说1M时TPOT1.84ms对11.48ms，标6.3倍 | 图1叙述放大batch收益，不能同p13 batch1图混合；11.48/1.84约6.24，显示值已舍入 |
| 2 | 从有限RNN状态容量引出channel-wise forget gate；3:1 KDA/全局MLA | “outperforms across scenarios”是作者整体表述，具体任务有例外，后文表格优先 |
| 3 | 记号S为dk×dv；LA累加kvᵀ；Delta为重构平方损失一次SGD；GDN标量遗忘 | 把fast state的逐token更新与训练慢权重区分；γi→j在本页明确定义含i、j两个端点 |
| 4 | 式1先Dα衰减再delta修正；式2展开；WY式3—5与UT式6—8 | 式1是核查锚点。式3的H求和上限写t不是r；γ区间与后续比值式疑有端点不一致，见勘误部分 |
| 5 | 式9跨块状态+块内因果项；图2 KDA约2倍DPLR kernel；QKV shortconv/Swish，QK L2Norm，dk=dv128，低秩门 | 图2 batch1/16heads是kernel上下文，不是48B模型端到端加速；图中没有完整设备复现配置 |
| 6 | 图3 Pre-Norm残差、MoE；3KDA后1MLA；headwise RMSNorm后sigmoid输出门；MLA使用NoPE | NoPE仅指MLA不另加显式位置编码；KDA递推和卷积仍携带顺序。低秩forget/output gate非同一个门 |
| 7 | 图4回文、MQAR、64独立栈；2层2头、每头128、至多20k步；4种LR网格；长度256—2048、固定1024收敛 | 报告展示选出的最佳训练准确率曲线；不能说独立held-out泛化曲线。回文输入/输出例有教师强制与忽略位置 |
| 8 | 表1混合比与门/卷积消融；3:1训练/验证PPL9.23/5.65，1:1为9.29/5.66，7:1为9.23/5.70；swish门9.43/5.81 | 训练/验证分布不同，不能将5.65<9.23当泄漏证据。16层16头的小scale消融，不是每个48B配方都重训完整消融 |
| 9 | 表2五规模MoE：激活653M—1.7B（排除embedding）；16—24层/头，38.8B—128B tokens；图5拟合约1.16倍计算效率 | 8/64专家、Muon、4k上下文；1.16是compute-optimal曲线的拟合比较，不是任意硬件wall time。主实验提高稀疏度到48B/3B，首层dense |
| 10 | 基准与temperature1、Avg@k、PPL式多选评测；1.4T共用数据/MuonClip/WSD/32M token batch/lr1.1e-3；发布5.7T；SFT多阶段和RL/PTX/TIS | 内部LMHarness派生评测框架与数据配方不全部公开；精度导致rollout/train策略差异的处理属于训练细节，不等于本批复现 |
| 11 | 表3base、表4SFT均1.4T；多任务提升，也有EvalPlus、LiveBench、MATH500例外 | base EvalPlus GDN-H63.1>KDA60.2；SFT LiveBench46.4/45.7>KDA45.2，EvalPlus62.6/62.5>KDA61.0。不能写“每项都最高” |
| 12 | 表5 128k：KDA平均54.5，MLA52.2，GDN-H51.2，KDA-RoPE51.8；图6数学RL轨迹 | LongBenchV2、Frames、LongCodeArena Commit不是KDA最佳。图6未标清横轴单位，不能编成某个token或GPU小时效率；没有多seed误差条 |
| 13 | 图7 batch=1，1M prefill2.9倍、decode标2.2倍；§6.1类比可学习位置的式11/12 | RoPE的逐步旋转与绝对旋转在文字中混用jθ记号；Eq12索引与KDA门顺序需谨慎，不能原样教学 |
| 14 | 表6机制并列；DPLR对应D=diagα、a=βk、b=k⊙α；KDA是受约束DPLR | 表6 KDA行把D和delta相乘顺序调换，非标量D下一般不相等。类比不等于任意DPLR都可无损压成KDA |
| 15 | Listing8a/8b概略伪码对比：4种块内相互作用变2种，跨块少3个matmul；Eq13/14复杂度 | 8b有未定义v_i、缺beta参与等，不是可直接执行代码。主要采用附录C与FLA。FLOPs式只算注意力core，不能当整模型训练FLOPs |
| 16 | 表7用状态更新目标统一机制；KDA是在已衰减状态上做重构SGD；每head128×128常量state | p16文字称batch1在1M约2.3倍，与图7标2.2不完全一致；6.3倍此处称theoretical、放大batch相关；混合模型仍有MLA线性增长cache |
| 17 | 线性/稀疏注意力路径、有限状态与检索的取舍，NSA/MoBA/DSA讨论 | 对其他模型的简述及“表达上界更强”不是本报告全部证明；不据此替代各模型原文，不扩张审计 |
| 18 | headwise/sequence/intra-layer与layerwise混合；规则3:1的系统便利，NoPE讨论与结论 | 原因拆成表示与系统两部分；不是只用PPL就能证明推理基础设施简单 |
| 19 | 参考文献1—25：WY、GLA相关、Mamba2、FlashAttention、MoBA等入口 | 只读目录，不把目录当外部论文通读 |
| 20 | 参考文献26—53：negative eigenvalues、Chinchilla、Comba、UT、线性Transformer、K2等 | UT引用Joffrain2006、WY引用Bischof/VanLoan1987；本次没有通读这两本身 |
| 21 | 参考文献54—79：Moonlight/Muon、MoBA、RWKV7、门控Attention等 | Gated Attention是输出门资料入口；不将其全部实验并入本篇阅读 |
| 22 | 参考文献80—106：Qwen3-Next、fast weights、K1.5、RoFormer、复杂度等 | 可追原始来源；目录自身有格式/编号疑点，不用作模型架构事实唯一证据 |
| 23 | 参考文献107—126：GDN、Delta并行、FLA、GLA、TIS、RMSNorm等 | 选读FLA核心代码是为核本篇递推，而非全开源系统复现 |
| 24 | 附录A贡献者及标记说明、四个机构脚注 | 非算法页，仍实际读看；不据作者署名推断未经公开的职责 |
| 25 | 附录B命题1：P矩阵WY展开、逐步归纳式16/17 | 归纳最后一步把−k_r w_rᵀ并入含γr→r的和；依p3定义γr→r=αr而非1，因此需修正区间记法 |
| 26 | 命题2：H矩阵、u递推、式18/19和归纳 | 同样端点问题；正确比值Γr/Γi在i=r时为1，可与式6/9及代码统一 |
| 27 | 附录C完整58行PyTorch式chunk伪码；对数累计g、下三角UT、pseudo-value、state递推 | g是logα而非α；q另乘dk^-1/2；要求T整除C，末state不返回，实际工程接口另核FLA |
| 28 | 附录D表8/9发布5.7T模型与Moonlight：激活均3B但总参数48B对16B；RULER1M94.8 | 这是发布模型整体对比，含3倍总参数/稀疏度及配方差别，不能隔离为只换KDA造成；Moonlight长任务“-”是未评测不是0分 |

## 从一次误差修正理解KDA

每head状态`S`形状`[dk,dv]`，key/query形状`[dk]`，value/output形状`[dv]`。写入`kvᵀ`不是存储一份完整历史KV表，而是改动定长矩阵。模型训练的投影参数是慢权重；这个随上下文变化的S是fast memory。

原始线性累加`S←S+kvᵀ`会不断增强关联。重构目标`0.5||Sᵀk−v||²`的梯度是`k(Sᵀk−v)ᵀ`，所以delta一步为`S←S+βk(v−Sᵀk)ᵀ`。在单位范数key、β=1时，沿该key方向的关联被纠正到v；与key正交的方向不被这个rank-1修改直接改写。

KDA先衰减，再修正：

```
D_r = diag(alpha_r)
S_decay = D_r @ S_previous
error = v_r - S_decay.T @ k_r
S_r = S_decay + beta_r * outer(k_r, error)
o_r = S_r.T @ q_r
```

这等于报告式1 `(I−βkkᵀ)D S + βkvᵀ`。GDN是`D=αI`的特殊情形；KDA让每个key通道有不同衰减。门维度是dk，不是dv；同一key通道对应的整行状态被共同衰减。输出门是之后另一条支路，不应与遗忘门/更新率β混为一个门。

报告与代码Q/K都L2规范化；代码将Q再乘dk^-1/2。理论符号式1没显式写scale，做数值对照必须声明是否吸收到q。beta默认为sigmoid在(0,1)，FLA可选`allow_neg_eigval`将其乘2，但默认False，不能未经模型配置核实写成Kimi Linear发布权重默认启用。

## 明确端点后的chunk/UT推导

以下使用本记录自己定义的Γ消除印刷歧义；不是修改原PDF。单块索引r=1…C，定义通道向量`Γ_r=∏_{s=1}^r α_s`，`Γ_0=1`，因此从写入i以后到r的衰减为`Γ_r/Γ_i=∏_{s=i+1}^r α_s`，在i=r时为1。

将逐步修正展开，可以先求每个位置的辅助向量：

```
c_ri = k_r.T @ diag(Γ_r / Γ_i) @ k_i      (i < r)
w_r = beta_r * (Γ_r * k_r - Σ_{i<r} c_ri * w_i)
u_r = beta_r * (v_r       - Σ_{i<r} c_ri * u_i)
```

`w_r`是dk维，`u_r`是dv维。令`K_plus=Γ⊙K`、`K_minus=K/Γ`，行堆叠为`[C,dk]`；`B=diag(beta)`；`L=StrictTril(B K_plus K_minusᵀ)`，则：

```
M = (I + L)^(-1) B
W = M K_plus
U = M V
```

这里`I+L`为单位下三角矩阵，可用前代法求解，不需要构建一般稠密逆。UT形式把逐位置的辅助向量递推转为块内三角求解与矩阵乘法。令块初态S0，则伪value `E=U−W S0`，状态和整块输出为：

```
S_end = diag(Γ_C) S0 + ((Γ_C / Γ) ⊙ K).T @ E
O = (Γ ⊙ Q) S0 + Tril((Γ ⊙ Q)(K/Γ).T) @ E
```

`M[C,C]`、`W[C,dk]`、`U/E[C,dv]`，输出`O[C,dv]`。块内输出用含对角线Tril，辅助递推用不含对角线StrictTril；两者角色不同。块内是并行矩阵算术，块间仍传递S，不是一次神奇地去掉所有序列依赖。

显式Γ/倒数只适合数值温和的小例子。真实长序列连乘会下溢；原报告使用log-domain累计与secondary chunking，不能用教学公式的朴素实现直接替代高效kernel。

## 已定位的原文不一致

下列第1、2项已由独立CPU小矩阵反例核实；第3—5项是原式/伪码的静态审读疑点，没有宣称实际GPU kernel使用这些错误写法。正确的递推式、附录C和固定FLA参考实现可以互相核对。

1. **p3区间定义 vs p4/25/26 WY式**：p3写γi→j=∏k=i…j αk，包含i；但p25/26末步要求γr→r=1，冲突。修正为`∏_{s=i+1}^r α_s`或`Γr/Γi`后与p4式6/p5式9/附录C一致。甚至单步r=1就能给反例，不依赖大规模训练。
2. **p14表6 KDA顺序**：表写`D(I−kkᵀ)`，式1、表7和FLA是`(I−βkkᵀ)D`。表6省略β虽有caption说明，调换非标量D顺序却一般不等价。
3. **p13式12索引**：外和索引i、括号末却用k_j/v_j，且写入β_i未明确；其表达适合作为机制类比，教学应从式1独立展开，保留时间有序的转移乘积与写入β。
4. **p13 RoPE说明**：若每步R_j已经取角jθ，则累乘角度是Σjθ，不是(t−i)θ；需要区分固定单步旋转R(θ)与绝对R(tθ)。常用R(tθ)ᵀR(iθ)得到角(i−t)θ，符号取决于约定。课程不照抄这里混用的记号。
5. **p15 Listing8**：KDA的`v_i`未定义/未使用pseudo-value、Aqk未按块索引、beta未显式体现；DPLR部分有gkc名字等疑点。把它视为算子数量对照草图，完整公式核查使用p27与FLA`naive.py`。
6. **吞吐叙述**：p13图7batch1标2.2×，p16文字写2.3×；p1图1约6.3×明确涉及更大batch，p16称理论；报告未给足硬件型号/各长度batch/精度/并行完整表，本记录不补造。

## FLA发布时期四份代码通读

`naive.py`（SHA `07032850f9bf0b7275fb0bd550e12f18bcaeb50add46361156eb439434526d07`）：两个函数全部读。递推输入`[B,T,H,K]`，g为logα；内部分别float32计算，S为`[B,H,K,V]`；先`S*=exp(g)`再用已衰减S预测value并做delta correction。chunk版assert长度整除chunk；UT左乘beta行、解完再右乘beta列；支持initial_state和可选final_state。Q默认缩放K^-0.5。可对照参考公式，不等于Triton实现已运行。

`fla/layers/kda.py`（SHA `535e6903c8dc0a7ff48ed136b876e1d1f2fec21268a7ec7cf8f31c0c9ec95b46`）：全部读。Q/K/V各线性后短卷积（默认核4、silu）、核内QK L2规范化；forget低秩两线性、beta独立sigmoid；output低秩投影进入headwise fused RMSNorm + sigmoid；缓存包含conv_state与recurrent_state。默认head128、value expansion1；支持GVA是库泛化功能，不当作发布模型配置。q_len≤64自动转recurrent且训练要求chunk，是这份实现条件。padding mask仅二维0/1，不接受任意TxT mask。

`gate.py`（SHA `db2db891ff4f4285ec9a23042010c7d272083ab5ae68e5d330c06c1b26842b28`）：全部读，包括PyTorch参照、Triton前后向、wrapper和autograd。原门为`logα=-exp(A_log)*softplus(f(x)+dt_bias)`。`A_log`每head、dt_bias每key通道。softplus threshold20是大正数时线性近似阈值，不是log-decay下界；负logdecay仍可无界变小。没有bounded log-decay clamp。没有执行此文件（会导入Triton和FLA），未检查它调用的辅助op或每个底层kernel。

`__init__.py`（SHA `1787164aef2b04eff0622f23770efa7dd6b8583c934da9e77608e429d45af9b2`）：只是导出chunk/fused_recurrent；不因此把被导出实现标成已读。具体获取范围与时间在`research/manifests/kimi-linear-fla-reference.json`。

## 架构、训练和证据怎样用于课程

KDA压缩状态负责大多数token混合，周期性MLA保存精确历史读取途径；3:1是表1在所试尺度、质量与代价之间的选点，不是普遍最优常数。全局MLA不使用RoPE，位置顺序仍由KDA递推、门和卷积引入。层间混合简化统一调度，是选择layerwise而非headwise的工程动机。

主对照使用共同1.4T训练token、48B总参数/3B激活、4k训练窗口、MuonClip/WSD和共同长上下文阶段。发布5.7T结果另看附录D。表3/4/5每行评测形式不同，Avg@64不等于一次采样pass@1；不要把带推理采样预算的数字混在一列比较。RL图显示作者这组数学设置的轨迹，不构成所有任务、所有seed和长期Agent的普遍优势。

现有资料能支持“有限状态为什么需要遗忘与纠错”“端点正确的chunk三角求解”“混合模型质量/资源取舍”“如何读ablation和识别公平对照条件”这些章节。不需要照原报告目录组织课程，也不把合成任务最佳训练曲线当独立泛化证据。

## 资源核算边界

- 一个KDA head状态为128×128=16384元素。若保存float32，是65536字节=64KiB；若保存2字节精度，是32KiB。精度必须明确，不能只写“状态只有128维”。此外还有卷积缓存；本批没读ShortConvolution底层，避免猜缓存恰好k还是k−1个位置。
- 混合模型不是恒定总缓存：`N_KDA * H * dk * dv * b_state + N_MLA * T * d_cache * b_cache + 卷积/其他缓存`。MLA latent cache维度和是否另含RoPE支路需看具体模型；本模型NoPE理论上省去单独位置支路，但本批未取发布模型config，不填总层数/头数/latent rank。
- 当3/4层替换成定长状态，T很大时对全MLA缓存的节省可接近75%；有限T时还要计KDA状态与卷积，因此不是总显存减少75%。权重48B全部仍需存储或显式offload/并行；3B激活不是仅需装入3B权重。
- p15 Eq13 per head注意力core为`6T dh²+3T C dh+T C²`，取C64；full attention主项`2T²dh`。不含全部QKV/output投影、MoE、通信、优化器和完整backward开销，也不能直接换算GPU小时。
- 保留1/4全局attention后，固定比例混合的渐近prefill仍含O(T²)项；KDA单层线性不代表整个混合模型整体变成严格O(T)。decode虽KDA状态定长，MLA部分仍随T读取cache。kernel算术、batch1延迟和提高batch后的吞吐分别报告。

## 原创CPU复算：实际结果

脚本`research/reading/kimi-linear-evidence.py`只使用已安装PyTorch，在CPU/float64/单线程下计算；没有导入或执行FLA文件，没有模型权重或模型训练。`kimi-linear-evidence.json`保存全输入、全输出、32项实际检查及条件资源算术。复验：

```powershell
.venv/Scripts/python.exe research/reading/kimi-linear-evidence.py
```

- 六个位置、dk=2、dv=3、非零初始S，逐步误差修正与显式`(I−βkkᵀ)D`转移形式一致。UT分别取chunk=1、2、3、4、6，输出和最终S与逐步式一致，最大绝对误差4.440892098500626e−16；chunk4的末尾2位置单独处理。原FLA参考chunk函数要求整除，本例允许不等长末块，是原创包装条件差别。
- 中断三步后带S继续，与连续六步相同；更改后三步Q/V不会改变前三步输出，更改确实影响后半段。alpha变成标量时退化为GDN；beta=0只剩衰减；单位key、alpha=1、beta=1能精确改写沿key方向的value，同时保留正交方向。
- 对衰减后的S求重构平方损失，autograd梯度与`k(Sᵀk−v)ᵀ`相同，一次真实fast-state SGD与KDA误差修正一致。这里更新的是上下文状态，不是投影权重；不能写成已经训练Kimi模型。
- 取`S0=[[1,2],[3,4]]`、`k=[1,1]/√2`、`alpha=[0.5,0.8]`、beta=0.6、v=[2,−1]，正确顺序与表6调换顺序得到的S最大差0.36；换成标量alpha的控制例差0。按p3的含起点区间直接套p25单步WY式，转移矩阵最大差0.12；改用`Γr/Γi`后与递推转移相同。
- 原gate令`A_log=0`、输入100，可得到logalpha=−100。softplus的threshold20只选择数值计算分支，不是将logalpha夹到−20。脚本另取`exp(−1001)/exp(−1000)`，因两项均下溢得到NaN，而先作log差得到exp(−1)。这个例子说明朴素连乘/比值为什么不适合真实长序列，没有测量生产kernel的稳定性。
- 假设四层中三层KDA、每层16头、每头128×128 float32状态，余下一层MLA每token保存512个2字节元素。4k时这四层cache由16MiB变7MiB，节省56.25%；1,048,576 token时由4GiB变1GiB+3MiB，节省74.9267578125%。这些维度专为算术例子设定，并非发布48B配置或HF cache实测，未包括卷积cache/权重/临时buffer。
- 将报告core公式代入dh128、C64，KDA为126976T、full为256T²，代数相等点T=496。这不是GPU速度分界点；真实耗时还受kernel启动、带宽、并行、投影和其他模块影响。

本批证据足以支撑方法推导和端点勘误；报告训练结果与加速曲线仍是作者报告值，没有被这个算术脚本复现。

## 尚未进行的工作

尚未运行GPU/Triton kernel、下载/加载权重、复现1.4T/5.7T训练或全部评测；未读126条外部论文，不把必要四文件推广成全库已读。没有读取发布权重config，没有假定其中MLA实际cache采用何种layout，也没有核对FLA依赖的ShortConvolution或RMSNorm底层实现。K3的独立HF快照、bounded gate和其他架构变化不属于本记录。

本有界任务的报告/指定核心源码阅读及原创CPU原理核验已完成，可以冻结交接；课程、模型专题或论文带读尚未开始。保留原Datawhale阅读范围的后续队列，本任务不取消该范围。
