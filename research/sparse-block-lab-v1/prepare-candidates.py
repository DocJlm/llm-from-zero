from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/minimax-m3-primary-v1'
for name in ['model-candidate.md','paper-candidate.md']:
    s=(P/name).read_text(encoding='utf8')
    if name=='model-candidate.md':
        s=s.replace('## 8. 自己核对一次','配套[Lab140](../../labs/140-sparse-blocks/README.md)把相同事实移动到不同块边界，展示为什么“命中含键名的块”仍可能漏掉值；它另用一个97280参数decoder检查KL梯度和跨warmup恢复。程序检索成绩、模型梯度诊断与作者成品基准各有不同证据范围。\n\n## 8. 自己核对一次')
    else:
        s=s.replace('配套[实验设计](experiment-design.md)把小算例、训练设计与真实硬件计时分开。','固定接口实际要求分页KV为[num_pages,Hkv,page_size,D]，页大小等于块大小，并同时传cu_seqlens_q/k与page_table；旧README的互斥说明不可直接照抄。输入支持BF16/FP8，FP16只可作为partial选项。\n\n配套[Lab140](../../labs/140-sparse-blocks/README.md)提供严格CSR往返、1152次标量对照、教师分布与梯度检查，以及三步CPU恢复诊断；[完整实验设计](../../labs/140-sparse-blocks/training-design.md)继续列出单卡至8卡方案。微型PyTorch实现用完整矩阵加mask检验数学，不用于证明稀疏kernel速度。')
    out=D/name;assert not out.exists();out.write_text(s,encoding='utf8')
print('updated two candidates withadoptedinterface andLab140 links')
