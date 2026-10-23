from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/hunyuan-turbos-code-v1'
paragraphs={
'model-candidate.md':'Lab147把这种计算区别做成可检查的原创小模型：隐藏64，S/A/S/S混合、740996参数；另有纯注意力、纯状态，以及分别对齐主要FFN工作和接近总参数的Dense对照。每层状态同时保存短卷积历史和矩阵，独立样本边界会清两者；同一道跨账本问题里的D0/D1不是独立样本，不能因此清空。该配置用于教学，不从闭源报告中猜测层序。\n\n',
'paper-candidate.md':'原创实验还保留一个最小反例：固定衰减和写入系数均为1时，输入[1,2]与[0,3]末状态同为3，第一步历史值却不同。它帮助区分“摘要恰好保住最终总和”和“还能访问指定历史”。Lab147数据因此同时包含覆盖、更早状态引用、跨账本同名实体和缺失信息；核心计算通过不等于模型已经学会这些任务。\n\n',
't1-candidate.md':'Lab147的自主模式将SHORT/TRACE作为第一个实际输出；训练时可给固定规则教师标签，生成时只能由模型选择。当前六类题中历史/首错/跨账本使用trace教师，其余用short，明确没有把规则标签伪称教师模型表现。6144题三模式共18432样本，世界级划分；生成质量要等冻结样本上的真实输出与独立解释器评分，不能由原型的梯度检查代替。\n\n'}
for name,paragraph in paragraphs.items():
 s=(P/name).read_text(encoding='utf8');assert s.count('## 8.')==1
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(s.replace('## 8.',paragraph+'## 8.',1))
print('three eight-section candidates updated; no formal pages modified')
