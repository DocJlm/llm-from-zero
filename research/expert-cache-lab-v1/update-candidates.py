from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/145-expert-cache'
for name in ['model-candidate.md','paper-candidate.md']:
 s=(R/'research/hunyuan-code-v1'/name).read_text(encoding='utf8')
 s=s.replace('Lab145将从结构化角色段生成掩码，检查分隔符策略和目标计数，再计算损失。','Lab145已从结构化角色段生成掩码，正文分隔字符串只作为普通字节，空答案和超长/零目标拒绝；均衡项实际加入损失并核对路由器梯度。')
 marker='## 8.';pos=s.index(marker)
 note='Lab145已完成原创550880参数CPU短诊断：512世界/3072题独立核对、逐样本因果容量窗口、共享键归一化的owner缓存、训练6步与2+4恢复、生成44词元与中断恢复通过。原批式“先收偏好再回收”仅作分配练习，不能用于假定不看未来的自回归路径。共享/复制缓存同模型输出精确一致；全前向与增量按FP32容差核验。6道实际测试题正确0道、可解析0道，既非完整训练，也非Large模型成绩。完整CPU至8GPU方案与已实现单进程范围分别见`labs/145-expert-cache/README.md`和`training-design.md`；三seed完整训练和DDP仍是扩展设计。\n\n'
 s=s[:pos]+note+s[pos:];p=D/name;assert not p.exists();p.write_text(s,encoding='utf8',newline='\n')
p=D/'experiment-design.md';assert not p.exists();p.write_bytes((L/'training-design.md').read_bytes())
default={'layers':4,'width':64,'heads':4,'kv_heads':2,'ffn':128,'experts':4,'share':2,'context':256,'window':32,'capacity':8,'mode':'recycle','route_seed':145,'vocab':261}
configs=L/'configs';configs.mkdir()
for name,extra in [('recycle',{}),('drop',{'mode':'drop'}),('dropless',{'mode':'dropless'}),('independent-kv',{'share':1})]:
 (configs/(name+'.json')).write_text(json.dumps({**default,**extra},indent=2)+'\n',encoding='utf8')
print('Two updated candidates, current design and four complete configs written')
