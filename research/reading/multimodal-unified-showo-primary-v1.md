# Show-o v7与原版实现采用记录

2026-10-18；用于1617第5节，不代表完整章/实验/全书验收。当前goal实际active，上轮Janus和本轮Show-o都属progress。

## 原文与版本

[Show-o 2408.12528v7](https://arxiv.org/abs/2408.12528v7)，2025-09-08修订、ICLR2025，25页全部文字和110dpi Poppler页图实际阅读，含所有参考文献、附录A—K、样图与失败图。PDF7856136B/SHA256 `b4d94e69c904e408ee2597c9adad047a3f038be855690b6389375d4c7af9306c`。逐页具体观察在`multimodal-unified-showo-paper-v1.jsonl`，c58b0f汇总落盘。参考文献列表不提升所引论文阅读状态，Transfusion仍未通读。

[固定源码c17244dacbba21e1c40be24bb257298c4f6dee28](https://github.com/showlab/Show-o/tree/c17244dacbba21e1c40be24bb257298c4f6dee28)，2025-01-23，原版Show-o在2024-12注意力修复、ICLR接受之后，Show-o2之前。它不是与v7全部训练/视频结果严格对应的复现环境。GitHub当前主README已有Show-o2，只作版本发现，不混读为旧实现。

获取16文件加补取`training/utils.py`，共17，均核Git blob SHA；12文件全文、2234物理行（含重复许可/配置/说明），4文件部分读，`training/omni_attention.py`未读。部分：phi229—335/1071—1110；models/training_utils1—230；train1—100/461—620；inference_t2i1—155/274至登记末行。确切范围见代码JSONL，不能声称完整训练器/模型/VQ内部/仓库已读。README仅文字，嵌图未另读。许可证Apache2全文已读，模型及上游数据许可没有据此自动确认。

ab3090组合输出截断，prompting随后用5d8e88的1—240、eeb1d3的241—450、8aad00的451—末尾补齐；其余文件只登记实际可见范围。首次memory rg无命中令复合命令退出1，不是项目检查失败；没有相关记忆引用。两个下载session56492/38202分别8b3d30/3e12ec正常完成，无待poll任务。

## 影响正文和实验的发现

原版默认图像先LFQ离散编码，mask预测不是连续高斯去噪。256/512分辨率分别256/1024图码，码本8192，配置联合槽位50295+10+8192+1。生成offset50305/MASK58497来自配置；实际Phi/MAGVIT/Show-o模型仓库资产本批未冻结，完整实验前仍要核实际tokenizer长度与资产身份。

训练图像同位置分类、文字错位一位；Showo.forward的图像loss切片包含SOI/EOI，CE分母除masked图码还有边界。训练对整个联合词表，生成只截图码列。三任务先各自mean再合并，第二阶段系数1/.1/1，不等全局有效token平均。参数label_smoothing未传入CE；训练utils的loss_weight在所读调用中未使用。

文字因果、图像本块双向的论文规则不能由任意同名helper保证。predict_next使图像行看全文，在单图末尾文生图适用；套交错序列会漏未来。lvg逐块开放在原创例中符合独立oracle。for_mmu取首个EOI作批次边界，不能未经验证称变长多图通用。普通prompt返回padding mask有静态构造疑点，实际已读训练入口改用4D函数；未将疑点扩大为整链实际缺陷。

生成采样对类别logit不除temperature；temperature用于log confidence加Gumbel的排序且累计衰减。T4初始1轨迹.75/.375/.09375/0。训练mask数量round至少1，采样mask数量floor再限幅至少1；论文写ceil，记成版本差异。严格小于阈值在零温度并列例中可能少于目标数量。最终返回sampled_ids，工作input_ids可仍带MASK。CFG=(1+w)cond-w*uncond，对应Janus s=1+w。

`training/utils.py`的noise_type分支用非空字符串真值作if，配置random_replace仍会走mask，却可能改变labels；这是静态采用疑点，默认采用mask分支，不宣称该随机替换路径正确。未执行此损坏函数。Phi局部可见强制use_cache=False；不把轮数比1024/50=20.48说成端到端加速。

原版README明确内部RefinedWeb处理依赖，混合生成/tokenizer训练当时仍待发布；论文内部高质量数据与后加视频展示不能直接作为此快照可完全复现的能力。

## 数学和数字核查

论文第17页式6的Bayes后验形式保留，但后一句反向条件独立不能由前向Markov推出。原创纯遮罩链a1=1/5、a2=1/2，给定x0=A、x2=M时x1后验(2/3,0,1/3)，边缘化均匀A/B后则(1/3,1/3,1/3)。正文用独立推导解释条件，未照抄错误结论。

第17—18页按明示K个真实码+1个MASK解读，式8的omega=1-alpha-beta、nu=beta/(K+1)，非MASK行和为1-beta/(K+1)。原创K2/alpha.1/beta.2得到14/15；按式7乘积则47/50，两者也不同。保留印刷原式，不自行改作者文件。默认纯MASK beta0时是合法行随机矩阵，正文采用原创三状态纯遮罩例。附录B全部读过，但没有宣称所有边界条件或实际采样器与ELBO严格等价；p(xT)=q(xT)等假设单独记录。

表3的.68-.37=.31，附近正文写约.24；六个印刷分项均值.6816667只是舍入值核算。表4MMMU25.1→25.0是“全部指标一致提升”的例外；表5CLIP路线多项联合训练负作用、离散MMMU25.1<28.1均保留。35M/FID与2B/512理解结果、val/test及CLIP变体不能拼成同一预算。

## 实际有限执行

先保存`unified-showo-mechanism-spec-v1.md`及输入，再写脚本。706b14首次9组全过，e609e6与5d8e88读回结果。Python3.13.7/torch2.9.1+cpu、1线程，未安装依赖、无权重/数据集/完整模型/optimizer/GPU/W&B。

与前几批纯原创检查不同，本批确实由AST提取3个源文件的9个已读函数定义并隔离执行：采样log/Gumbel/topk/cosine、3个attention helper、Showo.forward/t2i_generate。原件与Apache2来源保留.references，跟踪脚本不复制其实现。图像循环的self由原创固定logit评分器提供，4步和1步合计5次评分调用，不是模型训练或图像输出；原始函数体未修改，报告保存提取行段/SHA。损失检查只对原创logit叶子求梯度，无参数更新。

本批候选第5节16小节作者f11471/7f5a93全文读回；0d700b补明零温度并列、round措辞、全词表训练/图码采样概率范围并复读，静态v7通过。旧v6保留，前1—4节54820正文字节不变。下一步Transfusion连续潜变量目标，再完整训练/评价/Lab113、题解交互和全章验收。
