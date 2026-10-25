from pathlib import Path
import json,socket
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
text=(D/'browser-close-v1.log').read_text(encoding='utf8');assert 'closed' in text.lower(),text
with socket.socket() as s:s.settimeout(1);assert s.connect_ex(('127.0.0.1',4218))!=0
(D/'closure.json').write_text(json.dumps({'browser_closed':True,'session':'seedossformal','preview_port_closed':True,'port':4218,'upstream_model_service_started':False,'new_agents':0},indent=2)+'\n',encoding='utf8',newline='\n');print('browser and preview closed')
