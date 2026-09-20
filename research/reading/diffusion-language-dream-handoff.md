# Dream 原始研究交接

2026-09-20，`/root/olmo_lab_review`。有界研究完成；不代表911章节或Lab52已制作。

## 已完成

- Dream v1论文17页TXT与17页原PNG逐页全部读完，直接核图1—7、表1—2。该版本没有附录，p11—17包含参考文献。不是“下载后标已读”。
- GitHub固定提交 `31f94a60d187e3fd481fee3bbc2c732eb94a879c`：10个所选文件全文、2个大文件的精确范围；固定HF revision `05334cb9faaf763692dcf9d8737c642be2b2a6ae`：5个文本全文，其中采样器464行、模型824行。
- 完成按页观察、来源字节数/SHA、源码行号、技术证据、基准条件、资源限定和911/Lab52设计建议。
- 执行原创标准库数学检查；未执行上游模块、`trust_remote_code`、模型权重、训练、GPU测速或真实生成。

主记录：`research/reading/diffusion-language-dream-primary.md`。

逐页与源码台账：`research/reading/diffusion-language-dream-ledger.json`。

HF获取记录：`research/reading/diffusion-language-dream-hf-acquisition.json`；原始5文本/API元数据位于`.references/diffusion-language/hf-dream/05334cb9faaf763692dcf9d8737c642be2b2a6ae/`，作为上游快照排除提交。

数学程序/输出：`research/diffusion-language-dream-checks.py` / `research/reading/diffusion-language-dream-checks.json`。

## 911最容易写错的几处

1. Dream额外扩散训练约580B token，继承Qwen2.5-7B既有训练；不能据0.6T/2.3T断言总成本四分之一。
2. Dream保留$h_i$预测$i+1$的shift，但注意力是双向；位置对齐与可见域分别解释。
3. CART在这里替换loss权重，没有重新抽mask，也没有在本文证明等价于基础$1/t$ ELBO。公开SFT使用随机mask数分母，不能与固定token分母混写。
4. 完整Dream采样器没有CFG，也没有EOS早停或跨去噪步骤的KV复用；confidence策略不等于原始随机reverse kernel。
5. 原始confidence代码以batch平均mask数决定共同k，不能作为任意不等mask数模板的通用实现。Lab应逐行选择并保留固定位置。
6. README可用上下文说明是2048，config的位置上限131072不等于经验证的128K能力。20GB推理说明和8GPU SFT示例都不是本项目的资源实测保证。
7. 图4初始化消融是1B/200B token，规划速度图限定Countdown且缺完整硬件/batch信息，不能泛化7B总效率或所有任务加速。

## 实际数学检查

所有检查通过，完整数值保存在JSON：

- CART六位置、$p=.1$，masked权重`.13645/.1355/.13145`；全mask权重全0。
- 两目标CE`.7/1.3`、$t=.25$：固定token分母期望1；随机mask分母（空mask记0）期望1.75；条件于非空mask期望4。
- shift映射`[0,0,1,2,3]`与右侧可见信息的极简全注意力算例。
- 7个待生成位置、4步、eps=.001，标量floor转移数`[1,1,2,3]`。
- 剩余mask数`[1,3]`、共同最后k=2的不等batch索引反例；这不是运行上游模型。
- 00/11各半的精确分布中，同时独立抽两个正确边缘产生非法联合的概率1/2。
- 根据固定config/已读模块定义算出7,615,616,512参数；BF16权重14.185GiB。算术账，不是分配张量或显存测量。

## 尚未做、交给root

911正文、Lab52小网络/完整反向过程实验、配图、公式渲染、浏览器验收及与LLaDA研究的整合均未在本子任务完成。理论引用的被引论文、Dream-Coder/DreamOn也不计作已全文阅读。原论文获取manifest与旧研究稿没有修改。

最终身份见 `research/reading/diffusion-language-dream-freeze.json`；其中分别列来源与本批研究输出。此记录之后只运行最终身份核验/生成freeze，然后暂停写入，供root审阅与备份；没有commit/push/deploy。
