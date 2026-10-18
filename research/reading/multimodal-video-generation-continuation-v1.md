# 1616第5节：续接、重建引导与自生成历史

2026-10-18。本批接在父提交 `d92704e78ea8cd46ab0e8b1424aad85d6562f172` 后，Goal active。新增候选5.1—5.16；已有1—4节的64038正文bytes原样。整章、完整B/C/D、六份答案、交互和正式页仍未完成。本记录是采用与作者审读记录，不是独立审阅。

## 实际阅读范围

VDM 2204.03458v2第4页文字与页图、旧A06证据通过e48198复核，未重复增加论文通读信用，旧A没有重跑。采用的是式7的Bayes score分解与式8的各向同性重建近似；alpha/sigma端点另处理，不把近似包装成精确条件采样。

[Self Forcing v2](https://arxiv.org/abs/2506.08009v2)，2025-11-10版本，全19页文字和渲染页图实际读过，含图表、算法、附录与参考页。PDF 3902279B，SHA256 `4374996e5afedccea389065da9371662f7ba04ec8e635aa4eacb3e1781043169`。逐页观察与图片/文本身份在[self-forcing-paper ledger](multimodal-video-generation-self-forcing-paper-v1.jsonl)，获取记录在[primary manifest](../manifests/multimodal-video-generation-self-forcing-primary-v1.json)。51ad45读1—3页、ca89be读4—6、cd5e02读7—9、f29bba读10—12、3f68c8读13—15、1d40ec读16—17、d9d7e6读18—19；没有播放嵌入视频，也不把参考文献列表算作引用论文的阅读。

[官方仓库固定提交](https://github.com/guandeh17/Self-Forcing/tree/33593df3e81fa3ec10239271dd2c100facac6de1) 日期2025-09-12，早于论文v2。所读代码不能声称就是v2所有实验的逐项实现。实际9文件1811行，其中8个完整文件；唯一部分阅读的 `wan/modules/causal_model.py` 是1—346行，包含完整自注意力类和RoPE函数，未读到完整Wan主体。详细范围、具体观察、工具和SHA在[code ledger](multimodal-video-generation-self-forcing-code-v1.json)。下载快照仍仅在.references中，manifest中的not_read保留获取时状态，由独立阅读台账补充。

[发现记录](../manifests/multimodal-video-generation-continuation-discovery-v1.json)区分项目文字页、仓库入口与论文正文。Diffusion Forcing 2407.01392v4只读元数据/摘要，未下载或阅读PDF；正文中的TF/DF/SF对照依据已读Self Forcing的具体讨论，不扩张为DF原文通读。Wan报告、外部注意力内核、T5/VAE主体、引用的新长视频论文仍不在本批全文信用内。Datawhale本批新增0。

## 影响讲解的核对结果

1. 正确保存重叠帧只解决索引，重叠完全相同仍可停止运动。必须分别记录接缝、后续动作和长期内容保持。
2. 已知区域的噪声边缘正确，不等于选定了正确跨噪声级条件路径；两者在高斯例子中有不同均值和方差。
3. 准确条件均值需要真实条件密度的score。VDM的各向同性方差近似一般改变修正方向/幅度；冻结权重仍能对输入求梯度，detach输出则会切断路径。
4. 可微低分辨率条件的梯度必须穿过观测算子转置与去噪Jacobian；像素条件用于latent模型时还要核解码器。
5. 自生成历史改变前向输入；随机退出、no_grad和cache detach改变反向图。不能把Self Forcing称作完整跨块BPTT，也不能声称随机退出训练与全步推理逐项同分布。TF在条件分布理想时仍满足正确链式分解。
6. 论文第16页的前向系数、数据预测表达与噪声端记号存在不一致；正文明确采用实际代码的线性flow：`x_sigma=(1-sigma)*clean+sigma*noise`，`flow=noise-clean`，`clean=x_sigma-sigma*flow`。没有静默纠正作者印刷公式。
7. shift5的1000档表排除精确0，context_noise=0最近邻查询仍取得非零sigma。所读训练路径add_noise再刷新cache，推理直接用预测clean刷新，不能因参数名相同就断言数值恒等。
8. 同一current_start的多次去噪覆写当前槽，新块溢出才驱逐；缓存存储位置变化不能重置全局RoPE时间。原代码的完整attention GPU内核未运行。
9. rolling KV的首图latent退出窗口需要训练可见性适配。论文同时承认长时退化；吞吐、首帧延迟和质量必须分开。作者chunk17FPS/.69s与frame8.9FPS/.45s均非本项目性能。
10. 所读推理入口预分配整段output、循环结束统一VAE解码，因此它本身不能证明全流程恒定内存或边生成边播放。训练代码的cuda与分布式广播也不能当成CPU直接可运行入口。

## R首次有限运行

[预先规格](../../labs/112-video-generation/R_CONTINUATION_SPEC_V1.md)、[输入](../../labs/112-video-generation/r-inputs-v1.json)和脚本先落盘，820038首次执行，f134fc逐项读回；[完整报告](../../labs/112-video-generation/results/r-continuation-first-v1/report.json)八项均通过。Python3.13.7、PyTorch2.9.1+cpu、CPU单线程。实际使用tiny autograd；优化器更新0、预训练模型0、完整管线0、GPU0。没有视频质量实测或训练曲线。

| 检查 | 实际结果与边界 |
| --- | --- |
| R01 | 新三维Gaussian准确均值773/2269≈.340679，条件方差2979/9076；各向同性RG≈.231375，无条件重建≈.127410。输入autograd/显式矩阵/中心差分一致；detach后无输入图。旧二维A06未重跑 |
| R02 | 下采样误差.25，四维输入梯度[.5,.5,.25,.25]，alpha.8/wr1修正[−.2,−.2,−.1,−.1] |
| R03 | 条件均值35/32、方差63/256；独立边缘重抽8/5、9/25，精确有理数 |
| R04 | 4块×5帧、重叠2，去重后14位置；零重叠误差却出现3个违反+1运动的新位移 |
| R05 | L=.8/1/1.2，新增误差.1，10步为.4463129088/1/2.5958682112；原创标量递推，不是实际质量曲线 |
| R06 | 原scheduler四档约1/.9375/5÷6/.625；clean2/noise−1混合.125，flow−3转换恢复2；查询0取得sigma≈.00498008，重新加噪为1.985059745 |
| R07 | 原cache+RoPE，1层1头6维2槽；同位覆写，最终V首坐标[3,4]、global_end4/local_end2，global RoPE及softmax值符合手算。外部attention改用作者CPU核，恒等投影，无QK norm；不是完整Wan |
| R08 | 三步标量rollout前向都8、loss32；完整参数梯度96、detach历史后32。作者类比，不是SF实际训练梯度复现 |

R06/R07实际提取3个来源文件的4个AST定义，完整文件与节点身份在报告，许可原字节另存[Apache全文](../../labs/112-video-generation/LICENSE-SELF-FORCING-APACHE-2.0.txt)，修改范围见[UPSTREAM_NOTICE](../../labs/112-video-generation/UPSTREAM_NOTICE.md)。其余R项为原创数学机制检查。

首轮stderr有一条非致命PyTorch建议：`To copy construct from a tensor, it is recommended to use sourceTensor.detach().clone() ... rather than torch.tensor(sourceTensor).` 出处为本地脚本第51行辅助构造。该警告不在原report字段中，本记录与接收收据明确保存其发生，不将首轮描述为零警告，也没有修改冻结输入/脚本/报告或重跑八项来消除它。

## 作者复读与下一步

cee76f读全部新元数据及5.1—5.8，59763f读5.9—5.16。把5.9“十步以前的一般形式”改为适用于任意K的“递推K步的一般形式”，c2088b读回。2baf21严格检查通过：候选92232B、SHA `35732a5d9f5bbf7ec2fa71f413e9474ddb2a56edbbbcba3944793b4e4315e867`，5节64小节，336公式/85显示/6表/27来源，零渲染警告。已有64038正文bytes一致，没有正式页build/browser。

下一步第6节串起已采用实现的源码路径与读者接口，处理C合同已有输入/帧数/patch/CFG/条件scale/权重身份问题；第7节需要实际采用FVD/VBench等评价资料时再阅读全文与必要代码，不把SF引用列表当阅读；第8节以及完整B/C/D模型、训练、采样、恢复、资源设计继续。保持family-v2素材与旧失败证据，完整B/C/D设计不要求默认下载权重或跑全训练。

随后六题解、交互、正式1616与全章验收；统一理解生成、多模态收束、第17编、模型家族、论文/博客、逐篇Datawhale和整书验收范围仍保留。正式站点目前240内容+7导航，1616未接入；完整首版前保持PRIVATE。180bb2核仓库PRIVATE，无新16xx子代理授权或独立审阅信用。HANDOFF历史后缀保持，implementation-log仅追加。
