from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights'
p=L/'check-model.py';(D/'check-model-before-padding-probe.py').write_bytes(p.read_bytes());s=p.read_text(encoding='utf8')
s=s.replace("'command':['python','-B','X','utf8'","'command':['python','-B','-X','utf8'")
needle="    # Diagnostic update, serialization, then one identical next update on two branches."
extra="""    pad_old=torch.zeros_like(pad_new);pad_old[:,:old.shape[1]]=old
    final_padded=infer(model,padded);padded_grad=grad(group_objective(final_padded,pad_old,adv,padded[3],groups,method='cispo',normalization='token',group_size=2),model)
    padded_grad_error=maxdiff(full,padded_grad);assert padded_grad_error<2e-6;report['padding']['max_parameter_gradient_error']=padded_grad_error
"""
assert needle in s;s=s.replace(needle,extra+needle);p.write_text(s,encoding='utf8')
p=L/'training-design.json';c=json.loads(p.read_bytes());c['status']='data_tiny_model_and_loss_core_implemented_full_training_pipeline_not_implemented';c['model']['RMS_epsilon']=1e-5;c['model']['RoPE_base']=10000;c['implementation_scope']={'data':True,'tiny_decoder_and_four_losses':True,'fixed_synthetic_batch_checkpoint_diagnostic':True,'online_sampler_SFT_RL_trainer':False,'full_training_checkpoint_and_DDP_entry':False};p.write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
s=(R/'research/minimax-m1-primary-v1/experiment-design.md').read_text(encoding='utf8')
old='这是原创教学设计，不复现456B模型。已执行的是[标准库算术](check-cispo.py)；本文件的小型神经网络、数据生成器、训练器、checkpoint及分布式入口尚未实现，没有训练成绩。后续Lab137应按本设计实现并保留实际失败，不把下面的计划数写成运行日志。'
new='这是原创教学设计，不复现456B模型。已实现[标准库算术](run.py)、[世界与奖励规则](task_data.py)、[数据导出](build-data.py)、[398976参数模型与四种损失](toy_model.py)。[CPU检查](check-model.py)用合成教师回答做梯度与固定batch恢复诊断。在线采样器、完整SFT/RL训练循环、采样进度恢复和分布式入口尚未实现，没有12组训练成绩；下面的计划数仍是设计。'
assert old in s;s=s.replace(old,new).replace('PAD与prompt均不进回答分母。','填充位置与prompt均不进回答分母；模型主动输出PAD编号仍是一个有效采样动作，但完整回答的格式判为无效。ANS后只接受无多余前导零的1—3位十进制数字。EOS/长度停止字段必须与捕获序列一致，损坏记录拒绝计分。')
s=s.replace('训练器实现后，先用8个世界、group2、长度8检查：','模型核心已用四个世界、group2的合成回答做有界检查；完整训练器实现后，还须用8个世界、group2、长度8进一步检查：')
s=s.replace('当前位置的权重', '当前位置的权重')
(L/'training-design.md').write_text(s,encoding='utf8')
(D/'verification-history.md').write_text('# 实际检查经过\n\n- 初次模型检查通过：19次前向/196次反向/3次诊断优化器调用。溯源命令漏写-X的连字符；保留原源码及v1产物，修正后新增填充梯度一致性检查再跑v2。不是重新调参数来改变训练结论。\n- 这些模型调用使用合成教师控制回答，没有在线策略采样；三个更新调用是同一固定batch的连续/恢复分支，不是三次RL训练。\n',encoding='utf8')
print('prepared final model probe and implemented-scope design')
