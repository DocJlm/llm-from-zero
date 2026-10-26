from pathlib import Path
import json,socket
D=Path(__file__).resolve().parent
assert 'closed'in(D/'browser-close-v1.log').read_text(encoding='utf8').lower()
with socket.socket()as s:s.settimeout(1);assert s.connect_ex(('127.0.0.1',4219))!=0
with(D/'closure.json').open('x',encoding='utf8',newline='\n')as f:json.dump({'browser_closed':True,'session':'seedadaptive','preview_port_closed':True,'port':4219,'preview_pid':json.loads((D/'preview-process.json').read_text(encoding='utf8'))['pid'],'new_agents':0,'upstream_model_service_started':False},f,indent=2);f.write('\n')
print('task browser and preview closed')
