# Dream 研究交接的 root 复核

2026-09-20。作者的17页全文阅读与17个所选源码文件的范围，沿用其逐页台账；本记录不将 root 的抽核计成再次全文阅读。

root 已完整阅读 primary、handoff、freeze、原始算术检查程序和检查结果。63项来源/成果/继承获取清单身份通过；见 diffusion-selective-root-intake.json。没有重跑作者已经通过且未变化的算术程序。

本轮实际回看 Dream v1 物理第4页的全部文字和原图：图2确实把向后错位预测与全注意力结合；式3下方写的权重区间 (0,1] 与紧接着的 1/t 不一致。正文需独立解释正权重，不照抄错误区间。图中的错位不等于因果可见域，适合与 LLaDA 的同位预测并排说明。

固定 HF revision 05334cb9faaf763692dcf9d8737c642be2b2a6ae：实际阅读 generation_utils.py 的347–464行、modeling_dream.py 的379–437行。采样循环每轮重新前向、拼接 logits[:,:1] 与 logits[:,:-1]，origin 与 confidence 分支不同；共同 top-k 取 batch 平均剩余mask数，不能直接支持不同剩余数的行；SDPA硬编码 is_causal=False。没有执行这份上游模块或模型权重。

固定 Git 31f94a60d187e3fd481fee3bbc2c732eb94a879c：实际阅读 fsdp_sft_trainer.py 的735–847行。loss_mask经q_sample改为本次抽中的位置；加权loss除本次mask数，与固定全部目标数的分母不同。原始算术反例给出的1、1.75、4针对明示的两位置常量CE与t=.25，不是Dream模型实测损失；保留该条件。

911/Lab52设计应保留条件分布与独立并行边缘的区别、逐行采样计数、EOS作为训练目标与真正padding的区别。完整微型网络、后向验证、正文与网站验收仍待制作。
