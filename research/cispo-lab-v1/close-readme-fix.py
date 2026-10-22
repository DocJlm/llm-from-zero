from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sentence='v2仅修README命令数标题与manifest，代码/命令/数据同已执行v1，继承范围明确。'.encode()
p=R/'HANDOFF.md';b=p.read_bytes();assert b.count(sentence)==1
if b'\r'+sentence+b'\n' in b:p.write_bytes(b.replace(b'\r'+sentence+b'\n',sentence+b'\r\n'))
p=R/'research/implementation-log.md';b=p.read_bytes();assert b.count(sentence)==1;b=b.replace(sentence,b'');before=(D/'before/research/implementation-log.md').read_bytes();assert b.startswith(before)
idx=b.rindex('最终ZIP'.encode());assert idx>=len(before);end=b.index(b'\n',idx);end=end-1 if b[end-1:end]==b'\r' else end;b=b[:end]+sentence+b[end:];assert b.startswith(before);p.write_bytes(b)
subprocess.run(['node',str(D/'check-content.mjs'),'content-check-v2.json'],cwd=R,check=True)
content=json.loads((D/'content-check-v2.json').read_bytes());p=R/'research/cispo-lab-acceptance-v1.json';a=json.loads(p.read_bytes());a['content_checks']=content;p.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('final content references updated; original execution and content checks preserved')
