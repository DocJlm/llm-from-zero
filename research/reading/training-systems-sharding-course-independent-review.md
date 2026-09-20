# 1211 候选独立技术审读

2026-09-21，审读者 `/root/olmo_lab_review`。仅写本记录，候选、原研究、设计、docs、labs、Git均未修改。结论：主体状态/通信公式、六题算术、固定设计对应关系与接口边界未发现实质错误；**练习6的“共同错误”例子需要明确错位对象**，否则一致置换可能本来就是正确数值实现。该点已告知root并获采纳，待root后续修订；本记录不追认尚未看到的修后版本。

## 一、审读身份与实际范围

候选 `training-systems-sharding-course-candidate.md`：52140 B，作者行数876，SHA256 `196222a899785bdb71b107704dff180ee9143341096a3e2cac380995e945da26`。本轮按1–300、301–600、601–文件末三段完整读取，含frontmatter、10节、全部代码/公式/6题详解及深入details。审查结束再读字节确认身份未变。

本次完整读取以下本地研究/维护文件。它们包含前人原始资料阅读成果；**不把阅读这些笔记写成自己重读ZeRO24页、FSDP2整篇教程或整库**。

| 文件，均在research/reading | B | SHA256 |
| --- | ---: | --- |
| training-systems-sharding-course-author-check.md | 8886 | c1322890ac3e9573048ee8c1e7472cc36a0809cc113951aa4b9ec2945bc93ae2 |
| training-systems-sharding-course-handoff.md | 3314 | 163f66c69697901cdf89aefa21c7cbc13c6adef5a18ac78163f9793b99e4ace6 |
| training-systems-sharding-notes.md | 15470 | 5b4e00dde8bb69fa62372808217f4244ccf5e166116562adea0dd1ea29fd4b64 |
| training-systems-sharding-design.md | 11628 | 156502acc83e61b87af75f8246ee304f81aacc760e45be9d1514597de2ef5963 |
| training-systems-sharding-design.json | 4290 | 464f734272f17e2c9ec519762aee550d30c52f3e1909cd2ecdf855c228540ef8 |
| training-systems-sharding-reading.md | 8552 | 5b811d0e83b076c940f8646126e79464846e82550111cd18b237465bf06aaf42 |
| training-systems-sharding-offload-checkpoint-notes.md | 20719 | 2f8740f613ae27606cfa873c92d6f91d39fc70885793d209f66c851fa6166b13 |

### 本人本次额外定点阅读的固定原源码

统一commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。本次读取精确范围如下；未运行源代码，不称完整文件审计。路径均相对 `.references/training-systems-sharding/`。

| 原件 | 本次范围 | B / SHA256 |
| --- | --- | --- |
| pytorch-2.8/fully_shard.py | 46–250，含完整主合同/方法 | 30118 / 901220efd8b6ea015eebd468a689a8edcf5023cfcc3694159d892950261d8e15 |
| pytorch-2.8/_fsdp_state.py | 153–203，lazy root及共享状态初始化 | 17794 / 46c55a0b88c364534d8032a14a139a0017a00ddfed1c6b5ffe43cd6a16b3474b |
| offload-checkpoint/torch/distributed/fsdp/_fully_shard/_fsdp_param.py | 258–393、591–598，分片/padding/共享替换 | 41522 / 12e459491589b623158627846f837175eae353e685f691875b5eb6b7884896e1 |
| 同上目录_fsdp_collectives.py | 508–547、605–661，D2H条件/梯度除数 | 26800 / 3bf079219682d1a9439b81754af65e87f69157ec69f20f065e5565519f7093d9 |
| 同上目录_fsdp_api.py | 58–75，CPUOffloadPolicy完整类 | 3347 / 649484198fd0dba028f25a9f732b59bd7570aaf24082c8d70f056dea3caf89dc |
| offload-checkpoint/torch/distributed/checkpoint/state_dict.py | 92–137、536–644、1351–1378，选项/模型加载/helper/组合尾段 | 56348 / 73fec3c203647ff1721a83eb522a9fbc24cd16633b2d883ae24fa3236c7e4ef8 |

没有在本次新增读取DCP planner/存储后端、DTensor底层通信、完整FSDP实现、现代DeepSpeed或ZeRO原PDF图表。对应历史结论继承已读研究笔记，不冒称独立全文原文复核。

## 二、需具体化：练习6的一致置换并非必然错误

位置：候选860–873行，尤其862题干与867答案。

当前题干称共用的 `pack_by_owner()` “把两个有效坐标的位置交换了”，双方都用它打包、更新、解包，最后差值为零。这里缺少一句：**哪些对象的坐标错配，哪些对象仍按原坐标？**

在本章逐坐标、同超参数的Adam条件下，如果p、m、v、g同时采用同一置换，且解包是其逆置换，完整更新结果应当仍相同。记置换为Π、逐坐标更新为U，便有：

\[
\Pi^{-1} U(\Pi p,\Pi m,\Pi v,\Pi g)=U(p,m,v,g).
\]

这可能违反预先约定的owner布局，但并不自动构成数值更新错误。共享helper对照确实不足以独立证明合同，只是该题所写动作还不能唯一指明被共同掩盖的错误。

**最小建议**：保留教学目标，只把题干改为“候选与参照共用一个按坐标取梯度的helper。它误交换两个梯度不同的有效坐标所取得的g，但p/m/v和输出坐标仍按原顺序；两边共同用错的g更新，最后差值为零”。答案开头对应说明共享的是错误的梯度取址；其余独立参照/逐槽/别名/恢复边界均可保留。

也可以保留pack例子，但须明确只有某一类状态或梯度发生置换、未同步其它坐标身份；不需要新程序、算例扫描或故障注入。root已同意前一种最小改法，候选冻结字节本轮保留。

## 三、主要数学与目标条件核对

以下是纸面代数/小整数核对，不调用13坐标更新、sqrt、AG/RS模拟或模型。

| 核对对象 | 独立判断 |
| --- | --- |
| 五类状态与三阶段 | 2+2+4+4+4=16 B/参数；stage1为4Ψ+12Ψ/P，stage2为2Ψ+14Ψ/P，stage3为16Ψ/P。完整参数/梯度及临时激活排除项明确；共享参数按唯一坐标计。 |
| 有限P例与练习1 | Ψ=1e9、P4的16/7/5.5/4 GB正确；Ψ=8e9、P8的128/44/30/16 GB正确。4x/8x极限与有限P没有混淆，未从16GB静态账断言能训练。 |
| 传输口径 | 单rank发送系数(P−1)/P，AG/RS与收发总和分开；同字宽2次与3次载荷比1.5，不同2/4字宽为4/3。root保留时少一次R参数AG，练习3差(P−1)bR/P正确。均有调用次数/尾片/精度限制，不直接换成秒。 |
| 参数/贡献 | E6+W4+b3=13唯一坐标；两别名误重复E会19。有效8/5、参数槽8/8、padding3、root12/child4槽；每rank贡献6+6+4+3=19、两rank38。 |
| 逻辑目标 | 本例先加E两使用路径，再在rank间等权平均；明确是给定梯度，没有CE或不等token目标，不伪称验证P/N。 |
| Adam | 给定旧step2/m/v不伪称先前执行；新t3、偏差修正分母、epsilon位置、无decay/AMSGrad一致。参照与owner共26坐标更新→26sqrt为计划预算。未执行/重算p′。 |
| 假设载荷峰值 | 基线24/18槽→192/144 B；root+child聚集同时16额外槽；child RS阶段额外root12+input4+output2=18槽；root RS阶段额外childgrad2+input12+output6=20槽。因此指定事件中最大352/304 B。不是实际Python内存/GPU峰值，缓冲视图与排除项明确。 |
| 比较/往返预算 | 13个g+13组p/m/v共52对；保存有效状态39个数。3AG/2RS是集合操作数，不把rank参加数当操作数。只读verify不重跑机制，保存后不再更新，因此未夸称轨迹复现。 |

我另用标准库只读解析design.json和正文表格，通过正则与`ast.literal_eval`提取11行分子数组/分母（3状态+8贡献行），与设计逐项完全相同。**这只是输入字面比较，没有求梯度或执行更新**。文件与SHA核验也仅为读字节。

## 四、采用接口与实验边界

- 参数打包组≠ProcessGroup的修订已存在236行，各组可共用mesh/ranks，root不是rank0。候选比旧notes中的笼统“通信组”更清楚。
- 固定fully_shard明确bottom-up排除已管理子参数；root默认None在lazy init时保留、child默认重分片。候选没有把所有组都写成前向后释放。非零维整除、dim0尾片及有效view与padding底层区分与所读代码一致。
- 原始参数、BF16临时计算与FP32主副本分账没有重复加master。本文没有拿FP64无master小模拟当ZeRO16Ψ论文账实测。
- FSDP2默认归约平均与AVG/SUM+分次缩放区分正确，未错误套固定ReduceOp；不等目标仍指向1210。
- CPUOffloadPolicy、pinned条件、新grad异步D2H/已有grad阻塞累加与所读代码一致；候选没有说optimizer所有状态都被pin，也没有称其吞吐已验证。反向event等待细节继承完整研究笔记，本次未另外重读finalize函数。
- 完整CPU字典只有rank0最终持有、所有相关rank仍参加聚齐；仅writer执行torch.save的结构适当，明确不是故障一致性/原子保存协议。导出中设备暂存和训练offload开关分开。
- `get_optimizer_state_dict`可能初始化状态的静态提醒准确；读取的helper在已有state或任意grad存在时提前返回，否则临时零grad/零lr step。组合set的空模型字典门控明确写为固定版本路径，未伪造hang/报错实测；不扩成库bug清单。
- 引用ZeRO当时stage2+ZeRO-R实测而非已训练1T，与继承研究一致。未将版本化文档等同不可变代码commit。13坐标部分保持纯设计语气，没有预填数值、吞吐或显存结果。

## 五、六题逐项判断与剩余工作

1. 理想状态字节与容量结论：正确，条件充分。
2. 尾片/padding/共享唯一坐标：正确；没有把填充当moment或参数。
3. root聚集字节差与时间区别：正确，环形口径已限定。
4. 两rank四路径贡献先相加再平均得到0：正确；零梯度仍可因既有m更新，表述用“可能/通常”，未宣称所有beta或零lr均改变参数。
5. 聚齐参与者与唯一writer、权重导出与续训：正确，代码是结构片段，前提明确。
6. 独立参照与保存边界方向正确；应按第二节具体化错误坐标关系后闭环。

本次0Torch import、0模型/fixture/CLI、0autograd/训练/通信/worker、0sqrt或数值更新；未执行五个正文代码片段，未重复作者已通过的123公式渲染/AST或网站检查。数学阅读不等于整套框架API运行验收。页面构建、移动端、交互仍由root承担。

建议完成练习6最小文字修订后进入整合；没有要求新增实验、重做冻结研究或修改13坐标设计。候选身份仍为首节原SHA，修后全文差异可另以此记录追加闭环，不改历史事实。

## 六、root修订闭环：练习6

2026-09-21，仅读 `git show 078dc8a:research/reading/training-systems-sharding-course-candidate.md` 与当前候选的完整字节差异。旧稿52140 B/SHA `196222a899785bdb71b107704dff180ee9143341096a3e2cac380995e945da26`，新稿52603 B/SHA `0d148e3f9befbb993a6ff39303ddd6dd3f8ebd1c95d7c9ac7ad7f978054e5bcd`。全部diff仅为练习6题干、答案首段及新增一致置换边界段；正文、13坐标设计输入、公式和其他答案无改。

新题干明确0/1坐标取错对方梯度，而参数/moment和回填坐标保持原顺序；新答案指出梯度与状态对应关系错误，同时明确一致置换并逆变换可能保持逐坐标Adam数值正确。这已处理本次唯一需收紧处。此修订为文字合同澄清，没有调用fixture或重算更新。当前独立章审无剩余阻断意见，网站/实际Lab结果仍不在此审查范围。
