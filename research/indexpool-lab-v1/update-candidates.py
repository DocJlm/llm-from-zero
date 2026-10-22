from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
name='research/glm53-primary-v1/model-candidate.md';p=R/name;old=p.read_bytes();assert old==(D/'before'/name).read_bytes()
s=old.decode();nl='\r\n' if '\r\n' in s else '\n'
needle='四个词被压成一个索引向量会丢信息。即使先看卡片更快，也可能把最相关的书架排低。需要比较找回率与计算量，而不是从压缩比例推断任务质量。'
replacement=needle+'[Lab133](../../labs/133-index-pool/README.md)把因果分组和尾部保留做成可运行实验，并实际训练1152参数的池化门。三个种子在这组随机键任务上没有稳定优于均匀池；这个结果提醒我们先核对数据、指标和预算，不能把“可训练”直接写成“更准确”。'
assert s.count(needle)==1;s=s.replace(needle,replacement);p.write_bytes(s.encode())
name='research/glm53-primary-v1/experiment-design.md';p=R/name;old=p.read_bytes();assert old==(D/'before'/name).read_bytes();n=old.index(b'\n')+1
text='\r\n> 2026-10-23状态更新：下文保留最初计划与当时的执行状态。SAO/mHC阅读和固定配置衔接已完成后续核查；原创Lab133已落盘，432选择场景与三种子各1024步CPU训练实际完成，结果未稳定优于均匀池。当前实现、真实结果及尚未执行的GPU设计以[Lab133](../../labs/133-index-pool/README.md)和其training-design.md为准。正式导航/交互/浏览器验收继续。\r\n'
add=text.encode();p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
print('GLM candidate linked to actual Lab133; original design retained beneath dated status update')
