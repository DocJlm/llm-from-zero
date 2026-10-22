from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
for name in ['model-candidate.md','paper-candidate.md']:
 s=(R/'research/minimax-m1-primary-v1'/name).read_text(encoding='utf8').replace('(check-cispo.py)','(../../labs/137-cispo-weights/run.py)').replace('(experiment-design.md)','(../../labs/137-cispo-weights/training-design.md)')
 marker='## 8. 六个核对题'
 extra='[Lab137](../../labs/137-cispo-weights/README.md)现已提供便携算术、5050世界数据导出、严格奖励/停止记录检查，以及398976参数普通注意力模型的四目标梯度、填充/题组累加与固定batch恢复诊断。使用的是合成教师控制回答，没有在线策略生成成绩；完整SFT/RL循环、采样进度恢复与DDP入口仍按设计另行实现。\n\n'
 assert marker in s;(D/name).write_text(s.replace(marker,extra+marker),encoding='utf8')
C=R/'.references/cispo-lab-v1';C.mkdir();url='https://pytorch.org/get-started/previous-versions/'
with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status
p=C/'pytorch-previous-versions.html';p.write_bytes(b)
record={'date':'2026-10-23','url':url,'path':p.relative_to(R).as_posix(),'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'actual_reading':'Only v2.9.1 Wheel Linux/Windows CPU install section through web; entire page not read','observation':'Official2.9.1 CPU index verified; optional package only needs torch, omits torchvision/torchaudio. Existing2.9.1+cpu reused, no install execution.','new_Datawhale_credit':False}
(D/'runtime-source.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'candidates':2,'new_source_status':status,'actual_new_read_scope':'v2.9.1 CPU install section'}))
