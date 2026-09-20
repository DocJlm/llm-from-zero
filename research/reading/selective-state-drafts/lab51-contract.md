# Lab51 与 910：实现前固定的接口和输入合同

2026-09-20。实现前合同；root已阅读全文并批准按该fixture实现。数组/数学条件保持原提案，fixture状态字段改为approved_fixed_input。实际实现/运行结果另记，不将本合同改写为结果。冻结研究材料保持不动。路径限于Lab51与selective-state-drafts/新的lab记录，不改docs或Lab50。

## 1. 范围与真实输入

遵循已核研究的A到F路线：两维固定递推/卷积；输入相关系数反例；分块与文档边界；稳定/放大及精确ZOH差异；SSD三路；参数导数与fast state。无选择性复制训练、随机模型质量、GPU或速度比较。局部卷积、门、norm、投影语言模型均不在本Lab模型范围。

已保存 `labs/51-selective-state/fixture.json`。核心是CPU/float64/单线程，b=2、T=7、H=2、P=3、N=2；非对称带正负数的X/B/C，a在(0,1)，H0非零；所有数组显式列出，不在运行时随机生成。补充独立尺寸检查仅用seed5101并记录输入。

为让“参数改变必须拒绝旧state”有真实数学意义，模型保留一个极小的静态可微参数 `write_gain[H,N]`，每步有效B为 `B*write_gain`，其他a/B/C仍是给定的动态系数。该参数改变会改变过去写入的state。它仅用来解释共享参数与快状态，不冒充完整Mamba系数网络；把gain设全1便回到论文的裸SSD式。三路和独立oracle均核其完整梯度。

状态布局 `[b,H,P,N]`，更新 `S_t=a_t*S_prev+X_t[:,None]*(B_t*write_gain)[None,:]`，读出 `Y_t[p]=Σ_n S_t[p,n]*C_t[n]`。a是已经离散的乘法衰减，不是log a；不在核心中再做exp或乘Δ。ZOH与代码简化是另一个独立标量算例。

## 2. 数据位置、文档、a=0与空块

doc=[[31,31,-1,32,32,32,32],[41,41,42,42,-1,42,42]]；有效位共12个，分别每成员6个。padding输出0、state与当前文档不动、物理cursor前进；padding数组值有限且故意较大，改变它们不得影响有效输出。有效doc必须非负，pad必须-1，同一成员的文档不得离开后重现。

非零H0属于成员的首文档31/41。首个有效token读取这份H0；进入另一个文档先清state，再当前衰减/写入/读出。doc重置和a=0不同：前者全head重置并更新文档身份；后者只把指定head旧state贡献清零，当前写入仍存在。

主对照块计划为 `[3,3,1]`，同时测[7]、[2,0,4,1]和带首尾空块的逐token计划。零长块合法：返回shape `[b,0,H,P]` 空输出与未改state/身份/cursor，不制造新文档或新的梯度切断。负块长、块总和与T不符拒绝。T=0的整段也合法，用显式空维维持shape，返回原initial state。

精确a=0单独将b0,t4,h1替换为0；三路必须处理，不能靠log(0)后的prefix差。所有实现直接使用连乘/递推；本Lab不做log域长序列数值稳定算法。零a的前向/因果路径检查完整，但梯度主fixture避开边界，中心差分不越过[0,1]合同；零a导数如验证用解析/右差分单列，不混入中心差分最大误差。

## 3. 三路独立实现与标量oracle

计划公共接口 `run_recurrent / run_dense / run_chunked(X,a,B,C,write_gain,initial_state,doc,valid,initial_doc,chunk_plan=None)`，返回Y与final state及文档metadata。dtype必须float64、CPU；形状严格按fixture，输入有限，a属于[0,1]。数学函数可接可微叶张量，不隐式detach，不in-place覆盖待反传state。

- recurrent：每token outer product写入并读出，不调用dense或chunked。
- dense：枚举同文档有效j≤i，直接连乘有效时间段的a形成因果M，再乘X；初态贡献单加。末state也从展开式独立计算，不借recurrent收尾。
- chunked：按物理块、成员/文档的有效子段拆分；每段算块内矩阵输出、零初态块末摘要、用进入段的state补输出/更新末态。跨块真正顺序递推，不构造块数平方矩阵；尾块不足Q合法。该路线可以有内部小块矩阵，但不是调用dense整段后切输出。
- 标准库oracle另文件：嵌套标量循环，独立计算参数乘法、递推、目标与中心差分，不import PyTorch机制实现或读取其输出作为输入。固定LTI另有卷积/闭式对照，不能只三份同一循环改名字。

独立浮点对照需记录输出与末state最大绝对/相对误差，容差随float64短算例设1e-10级；恢复同一实现可要求数值严格一致，跨实现只要求合理容差。非法输入实际抛错检查，不吞异常假成功。

## 4. 完整梯度与因果检查

目标固定 `0.5*sum_valid((Y-target)^2)/(12*2*3)`，target=(1+2*b-t+h-2*p)/10；分母72，padding不入目标。所有X/a/B/C/H0/write_gain坐标分别设可微叶，三路比较完整梯度，再用标准库oracle逐坐标中心差分h=1e-6核验，涵盖参数乘法链式法则。padding坐标梯度应为0。

内存分块不detach；完整前向与分块的全部叶梯度匹配。因果/文档独立性以改变未来、其他成员、其他head、旧文档和padding的输入检查不允许的输出路径；选定输出做autograd验证禁路径精确零，并保留允许路径非零对照。无需为已有充分检查再做大规模训练。

另做原F的标量参数：a=1/4，x=(2,-1)，L=1/8，dL/da=-1；若展示稳定参数化a=exp(-exp(w)*Δ)，给完整链式因子，不能把dL/da叫dL/dw。选择性平方B_t=x_t的反例需让B由X重新生成，不能把它detach后误演示线性。

## 5. 状态保存、恢复和参数身份

保存只发生在显式 `--output-dir` 且新目录；默认运行不写文件；目录已存在拒绝覆盖。脚本从自身路径定位fixture，异cwd可用。计划在cursor4保存：第一成员已进入doc32，第二成员已在doc42，剩下padding/新写入/尾块。

JSON包括schema/core数学版本、实现文件SHA清单、完整fixture SHA、输入数组规范化SHA、参数字典规范化SHA、dtype与shape、cursor、current_doc、seen_doc_ids、每文档有效计数、数值state、初始文档/状态身份，以及payload完整性SHA。没有训练/optimizer/RNG状态，因为本Lab无训练且正式输入固定。

加载时先校schema/数学版本、源码身份、全部输入身份、**实际write_gain数值的参数SHA**、dtype/shape/有限值、cursor范围，再由已处理前缀重建预期文档/seen/计数核对。payload校验防文件损坏，不称安全认证。修改参数、输入、数据顺序、dtype、游标/metadata、源码或任一state值而未匹配摘要均拒绝；不能只改显示model_id骗过。

模型参数改变后的旧state拒绝复用，不能声称仅用新参数处理后缀就等于从头重算。若想继续同一序列，state身份必须与此前参数一致；若想换参数，则重新计算前缀。

**JSON只恢复数值前向，不恢复保存前autograd图。** 加载后state为普通数值，不带前缀图；验证续算输出与连续计算一致，并明确其梯度只到后缀新图。内存state贯通梯度与磁盘state断图各有显式检查，不把两种“恢复”合写为无条件等价。可要求`require_graph=True`的磁盘加载直接拒绝，以防误用。

这份state不包含局部Conv1d历史，本模型也根本没有局部卷积；不能用它声称完整Mamba推理缓存恢复。课程讲真实block需同时保存/清卷积cache，来源已有固定代码定位。

## 6. 交付与正文

待root确认后新增独立mechanisms/oracle/check/run/verify_saved、README、依赖、正式新目录输出；结果和源码SHA记录到新的selective-state-lab记录。验证器独立重读保存材料，用oracle核输出/末state/摘要身份，不只调用主脚本一次。

910草稿保存在 `research/reading/selective-state-drafts/selective-state-spaces.md`；从A手算展开，接B非线性、ZOH区别、Mamba1/2 shape、SSD三路与资源边界，含6题详解。先修909和308，衔接909“外积记忆/读出”但不抄其输入和内容。所有来源以已冻结primary/代码范围为准，MQAR总预算矛盾和GPU完整条件缺失保持明确边界。

本文件与fixture目前只是实现前提案，不列测试通过数、不写训练效果、不把预期输出冒充实际输出。root确认前不写实现。
