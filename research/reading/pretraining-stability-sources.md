# 805/806 与 Lab39：资料与作者核查

2026-09-20，亚洲/上海日期。实际阅读、下载快照和实验复算分别记录；本批没有新增整本教程或整篇论文的通读计数。

## 本轮实际采用的一手范围

### Smol Training Playbook

固定仓库 `HuggingFaceTB/smol-training-playbook` 的提交 `179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9`，既有只读快照 `.references/smollm-primary/playbook-article.mdx`，SHA256 `d07650af9aace18e478f9193167dc89d53d474ad9a40a1011ae1233a4fe3060b`。

既往全文记录在 `smollm-playbook-notes.md`，本次直接复读正文第2890–3055行：Fix and Restart vs. Fix on the Fly、训练尖峰与处理、Mid-Training、Stage 2/3、Long Context Extension，以及随后总结/后训练入口文字。范围包括内嵌组件声明，但本次未打开iframe曲线/HtmlEmbed图，也未阅读这些段落引用的PaLM、OLMo2、BLOOM、ProLong、HELMET、YaRN等论文；不能把链接算已读。

采用的教学判断：

- 参数初始状态错误与中途可恢复波动需要不同处置；恢复最后检查点不能自动修好从起点延续的错误。
- 某批与参数状态的组合可能导致尖峰，不能单凭尖峰宣判该文档质量。
- 多阶段训练需披露比例、阶段预算、学习率及长短任务评价，阶段名称本身并不说明监督目标。
- 训练到64k与推理外推到128k是不同条件。Lab39只讲这种证据区分，没有复现该长度，也没有复制其曲线或大模型数字。

没有沿用原文“没人用FP16训练”这类过宽措辞；未采用需要另读原始报告才能确认的具体因果结论。正文将Playbook当工程经验来源，本书8528参数实验单独报告。

### PyTorch 2.8 裁剪 API 与实现

URL：<https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html>。实际读API签名、概念说明、参数和返回值全部主体（网页提取行66–95），没有把站点导航和链接目标计成阅读。快照路径/SHA在 `pretraining-stability-source-snapshots.json`。

另直接读本地安装源 `torch/nn/utils/clip_grad.py` 第145–244行，并核对固定源码提交 `a1cb3cc05d46d198467bebbb6e8fba50a325d4e7` 的相同范围。官方raw文件SHA为 `534f39d7308c6ab4fa9e5994a177803abe958ce53d5681e66049a9917e0115c1`；安装文件SHA为 `6b03f538003d9efbb37135c270b75ddda383557b6825814fafeef183051e93cc`。两者字节不同，但读取为统一换行UTF-8文本后完全相同，差异不涉及实现。

实际核查：全局梯度范数、原地缩放、返回裁剪前范数、非有限范数报错；`max_norm/(total_norm+1e-6)` 再夹到最大1。3-4-5手算与真实PyTorch输出相对照。只把普通无动量/无衰减SGD写成更新范数上界；对AdamW记录真实参数变化。

### PyTorch 2.8 AdamW

URL：<https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html>。本轮读更新公式与构造参数主体（网页提取68–128），`load_state_dict`说明/示例（140–178），`state_dict`及`zero_grad`所需说明；没有声称所有钩子API全文已读，也未把文档所链AdamW原论文标为已读。

核查：解耦衰减在参数上单独执行，历史一阶/二阶统计不含该衰减项；偏差修正和epsilon位置；优化器状态与模型参数是两个恢复对象。本Lab学习率是由阶段定义和成功步数直接计算，不使用LRScheduler对象，因此不存在遗漏LRScheduler对象状态但伪称已保存的问题。

独立复算器从第59步的参数、Adam状态及原文目标计算整批梯度，再按公式求第60步参数；没有调用`optimizer.step()`来生成该独立期望值。之后再按生产路径运行最后一步，严格比较完整状态。

### 既有本书原创接口

- Lab28 `decoder.py`：本轮读取配置/注意力/FFN/block/decoder/参数公式相关第1–214行，旧SHA `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。未改旧文件。
- Lab30 `train.py`：复用既往作者整包记录，本轮回看数据、锚点、collate、采样器、评价、更新与保存恢复的前约474行，SHA `4dc8bde705c8cc052e82add39a83e74c1a1ebe2b538d9d32e695fe0b89316be4`。不将这次选择性回看记成全文件新通读。
- Lab32 `training_upgrade.py`：复用既往作者整包记录，本轮核前480行中的Config、PortableDecoder、有效目标、显式位置、CPU设备、流与Trainer更新/保存/恢复，SHA `58e22a4a699bdf60017322d576499c679c8c408d8b7a82b003744e334d52d43e`。只加载模型，不修改原CPU float32/GPU接口。
- Python/Torch安装条件沿用已核的PyTorch官方2.8 previous-versions章节和 `data-mixture-packing-source-identities.json` 中实际范围；本次没有重新安装依赖，也不虚增完整页面阅读。

## 固定计划与实际运行

`pretraining-stability-design.md`、Lab39的`data.json`和`plan.json`先于首次新训练保存。计划固定一个seed、两种峰值学习率、40/80/60步预算、重放比例及末步比较；没有根据开发结果换seed、增大学习率制造失败、延长训练或挑最佳点。实现额外对两个继续训练分支、两个后端都做磁盘恢复核对，扩展的是验证覆盖，不改变训练方案。

正式输出目录 `labs/39-pretraining-stability/outputs/cpu-two-backends-20260920/`。CPU单线程，Python3.12.10/Torch2.8.0+cpu；float64与float32分别沿同后端共同起点分支。24篇原创、147词表、8528参数；32目标/更新、microbatch7、窗口32。无网络模型、云费用、GPU或长上下文运行。

正式CSV有560个更新。运行过程另做四次23→60状态恢复，共148次重复更新，属于同轨迹验证，不能计成四个额外训练成果。后续验证器也真实复算这些状态；预算表仅描述正式方案的目标曝光，并非计费硬件总耗时。

核心SHA：主程序 `e5fb293d18ce7da531b8d3e8896d25d88a82a79d1434595c050b503b5f6d258f`；报告 `0adefdd2650314f5f1b638f13d02ca7d24658b1898027f0733d4b6bd6625df16`；原始数据 `3fbd59133bfe4bad1d8c589059d43ce7f399fa1fc720e020b175200b122b4e8a`；计划 `094f7dea64647af489f036d329b1cfb612c0810558ec68dd49d77bd2d86b0e69`。

## 独立复算与一次验证器调整

22组行为/数值检查全部通过。4个正文Python块分别在仓库外临时目录、独立Python进程运行；同一临时工作目录下也运行完整`check_examples.py`和`verify_saved.py`。所有输入按脚本定位，拒覆盖探针从外部目录运行且正式报告SHA保持不变。没有把仅能触发参数解析错误算成功的异cwd运行。

独立验证器从原文重建目标、用不同评价batch和logsumexp公式检查十个末步分数、重算560行CSV调度/预算、检查四次真实磁盘恢复。最后一步AdamW复算中，float64最大误差约2.96e-15；float32为7.86e-7和1.17e-6。

最初float32阈值设为3e-7，复算报错。检查发现独立整批logsumexp与生产microbatch CE舍入不同，经Adam坐标缩放后差异放大；将独立期望参数比较阈值改为2e-6，并保留具体误差。仅更改验证器的比较容差和说明，未改训练源码、数据、计划、正式权重或日志。同代码路径的23+37恢复仍要求模型、optimizer、RNG、游标和全部history逐项严格相等，不以该容差放宽续训保证。

验证器复用了本书模型定义与PyTorch autograd，不声称是另框架完整反向传播。故障注入覆盖前向loss NaN、step前梯度Inf、step后参数Inf；通过tiny全状态快照回滚，包括Adam状态。没有注入优化器内部自然溢出或真实硬件损坏，正文没有对此给全局可靠性保证。

## 作者正文与练习核算

逐段读完805/806全部正文、README和12题解答。4个正文代码块实际执行；数学检查38处通过静态KaTeX。容器计数只证明12个折叠解答成对存在，不证明答案正确。

人工逐项核算：有效分母160/32=5而非0.5；(3,4)裁剪与SGD更新；第21步0.002865；前后故障区别；高LR单seed边界；batch翻倍1280→2560与160→320；精确续训/新阶段；重放曝光960/960与固定新曝光所需120步；392/99约3.959596且输入UNK仍在；四文档保持范围；算术最终答案不能证明解释；32→128注意力元素16倍不是设备性能倍率。

末检将805“NLL较低等于平均概率较高”改为“平均对数概率较高”，避免把几何与算术平均混同。其余数值逐项对正式报告；生成错误文本原样保留。

## 尚未做/不作的结论

root负责移入docs、原创结果图、全站构建/手机/深色/搜索/导航；本作者未运行共享build。没有多seed置信区间、测试集能力结论、真实长上下文或GPU速度/显存数据。没有SFT/LoRA/RL或教师生成数据集。先验词表含新域字符种类、开发旧域一个UNK、同模板材料和曝光差异均为正文明确边界。
