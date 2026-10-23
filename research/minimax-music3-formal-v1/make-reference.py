from pathlib import Path
import sys,json,itertools,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'labs/142-music-hierarchy'))
from reference import window_plan
visibility=[]
for frame,depth,leak in itertools.product(range(4),range(8),[False,True]):
    history={(t,d) for t in range(frame) for d in range(8)};local={(frame,d) for d in range(depth)};visible=history|local|({(frame,depth)} if leak else set())
    visibility.append({'input':{'frame':frame,'depth':depth,'leak':leak},'visible':sorted([list(x) for x in visible]),'history':len(history),'local':len(local)+int(leak),'targetCode':(5*frame+3)%16 if depth==0 else (3*frame+2*depth)%8})
windows=[]
for frames in list(range(1,501))+[7500,9000]:
    plan=window_plan(frames);raw=sum(c['latent_length'] for c in plan['chunks']);windows.append({'frames':frames,'plan':plan,'uncropped_latents':raw})
report={'scope':'Independent Python sets andLab142 rational window reference;no model runs','visibility':visibility,'windows':windows,'window_control_combinations':len(windows)*3*2*2,'source_sha256':hashlib.sha256((R/'labs/142-music-hierarchy/reference.py').read_bytes()).hexdigest()}
(D/'arithmetic-reference.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'visibility':len(visibility),'windows':len(windows),'control_combinations':report['window_control_combinations']}))
