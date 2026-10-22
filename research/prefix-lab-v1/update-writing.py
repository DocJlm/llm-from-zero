from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests';old=R/'research/minimax-m2-code-v1'
s=(L/'training-design.md').read_text(encoding='utf8')
s=s.replace('# 后续实验设计：','# 完整实验设计：',1)
s=s.replace('这份设计接[带读候选](paper-candidate.md)与[原创算例](../minimax-m2-primary-v1/check-forge.py)。标准库算例已经执行；下列张量实现、计时、GPU和分布式部分尚未执行。','这份设计接[实验讲解](README.md)与[原创算例](run.py)。请求生成、虚拟队列恢复和有界CPU张量/梯度/五步诊断恢复已实现；计时矩阵、GPU与分布式仍为设计，具体成功范围以相应results.json为准。')
s=s.replace('[Lab137](../../labs/137-cispo-weights/README.md)已固定的','Lab137已固定、由本包task_data.py原样保留的')
s=s.replace('新适配器单独实现任意祖先mask/位置映射，不更改原Lab137产物。','本包prefix_model.py单独实现显式祖先mask/位置映射，不更改原Lab137产物。')
s=s.replace('本批另有14640参数的固定M2源码检查，使用一处明确的4.57.3兼容适配；它与这里398976参数的前缀实验不同，不能复用其8次前向/1次反向作为本实验完成证明。','前批另有14640参数的固定M2源码检查，使用一处明确的4.57.3兼容适配；它与这里398976参数的前缀实验不同。本包使用自身执行证据，不复用前批计数。')
s=s.replace('先一次完整梯度核查，再进行五次固定教师batch的AdamW诊断更新','先FP64与FP32完整梯度核查，再以FP64进行五次固定教师batch的AdamW诊断更新')
s=s.replace('第二次更新后保存模型、Adam、随机状态、请求清单SHA、样本映射和下一步游标；读回后比较剩余三步loss/参数/优化器状态。','第二次更新后保存模型、Adam、随机状态、请求清单SHA、样本映射和下一步游标；读回后比较剩余三步loss/参数/优化器状态。每seed每路径5原步加3重放，共9组、72次优化器调用，最多连续5步，不把重放计作独立训练run。')
s=s.replace('本设计中的已完成部分仍只有前批标准库算例。上述受控请求生成器、张量前缀适配器、诊断更新、计时和DDP入口均待实现；没有完整M2权重、作者Forge源码或实际GPU结果。','已实现受控请求生成器、三条张量路径、两个错误对照、三seed两精度梯度检查、五步FP64诊断更新与恢复，以及虚拟调度器JSON恢复。完整128世界计时矩阵、在线采样/SFT-RL训练循环和DDP入口仍待实现；没有完整M2权重、作者Forge源码或实际GPU结果。数据最大长度40、回答最长16仍在设计64/32上限内。')
(L/'training-design.md').write_text(s,encoding='utf8',newline='\n')
for name in ['model-candidate.md','paper-candidate.md']:
 p=D/name;assert not p.exists();s=(old/name).read_text(encoding='utf8')
 if name=='model-candidate.md':
  s=s.replace('具体推导见[带读](paper-candidate.md)。','具体推导见[带读](paper-candidate.md)，可运行的三路径比较见[Lab138](../../labs/138-prefix-requests/README.md)。')
 else:
  s=s.replace('我们的算例只证明选定数学合同，不借用40倍充当自己的成绩。','[Lab138](../../labs/138-prefix-requests/README.md)将这个问题扩成真实小网络：逐请求、普通批处理和前缀树分别计算，核所有预测与参数梯度，再做五步固定教师更新及恢复。这个网络仍不是M2；密集树掩码也可能增加开销。算术和张量合同检查不借用40倍充当自己的成绩。')
 p.write_text(s,encoding='utf8',newline='\n')
print('updated portable8-section design and two new candidate revisions')
