from pathlib import Path
import json,hashlib,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice';C=R/'.references/reference-voice-lab-v1/docs';C.mkdir(parents=True,exist_ok=True)
rows=[]
for name,url,scope in [('activation.py','https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/torch/nn/modules/activation.py','MultiheadAttention.forward attn_mask docstring andmatching padding mask types only;remainder not read'),('serialization.rst','https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/docs/source/notes/serialization.rst','state_dict,shared tensor storage andweights_only loading sections only;remainder not read')]:
 p=C/name;assert not p.exists()
 with urllib.request.urlopen(url,timeout=30) as res:raw=res.read();status=res.status;final=res.url
 p.write_bytes(raw);rows.append({'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'state':'partial_documentation_read','scope':scope})
(D/'documentation-sources.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(D/'cache-file-index.json').write_text(json.dumps([{k:x[k] for k in ['path','bytes','sha256']} for x in rows],indent=2)+'\n',encoding='utf8')
p=L/'training-design.md';s=p.read_text(encoding='utf8');s=s.replace('> 制作状态：Lab143候选设计，便携实现和正式页尚未完成。本批只运行独立积分、来源表格算术与文档合同检查，没有语音模型训练、合成或试听。','> 完整设计与便携实现配套。当前已完成原创数据、八种微型训练路径的有限诊断、短CLI运行与程序信号数值检查；正式站点接入、完整训练、真实语音模型、GPU与听评仍分别待做。')
s=s.replace('便携B实现、梯度／恢复诊断、声音渲染、完整训练、真实服务、GPU和听评仍各自待执行。','便携B实现、最多连续3更新的梯度／恢复诊断、短CLI训练与程序信号渲染已完成；完整训练、真实服务、GPU和听评仍各自待执行。')
s=s.replace('连续表示训练完成后，冻结编码器／解码器；','当前实现用冻结编码器的后验均值作为FM目标，没有建模完整后验。连续表示训练完成后，冻结编码器／解码器；')
s=s.replace('预设4／16／32个适配片段，100更新','实现固定音色14或15，依序选择前2／8／16种目标内容的两节奏，共4／16／32个适配片段，最终评价排除这些内容。100更新')
s=s.replace('每层屏蔽无效位置。','每层屏蔽无效位置。prompt对照固定预留60参考位置并屏蔽无效帧，保持不同batch的目标位置起点一致。')
s=s.replace('另可用显式谐波渲染8kHz单声道程序信号；','当前8维特征将三种谐波权重合为一个比例，程序渲染器再按固定比例分到二、三次谐波，不逐项还原三个权重。另可用显式谐波渲染8kHz单声道程序信号；')
p.write_text(s,encoding='utf8')
p=D/'model-candidate.md';s=p.read_text(encoding='utf8').replace('具体配置见[完整实验设计](./experiment-design.md)。','具体配置见[完整实验设计](../../labs/143-reference-voice/training-design.md)，便携入口见[Lab143](../../labs/143-reference-voice/README.md)。');p.write_text(s,encoding='utf8')
print({'sources':len(rows),'design_updated':True})
