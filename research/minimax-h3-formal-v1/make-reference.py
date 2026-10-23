from pathlib import Path
import sys,json,itertools,hashlib
from fractions import Fraction
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'labs/141-av-layout'))
from reference import packed_layout,frame_grid,sigma_grid
refs=[{'id':'appearance','kind':'image','video_shape':[1,4,6],'audio_latents':0},{'id':'motion-with-sound','kind':'video','video_shape':[3,2,4],'audio_latents':4},{'id':'sound','kind':'audio','video_shape':None,'audio_latents':3}]
cases=[]
for order,soundtrack,large,audio in itertools.product(itertools.permutations(refs),[True,False],[False,True],[3,5]):
    selected=[dict(x) for x in order]
    if not soundtrack:
        next(x for x in selected if x['kind']=='video')['audio_latents']=0
    r=packed_layout([1,0,0,1],selected,(7,4,6) if large else (2,4,4),audio)
    blocks=[]
    for i,row in enumerate(r['rows']):
        key=[row['source'],row['modality'],row.get('channel')]
        if not blocks or key!=blocks[-1]['key']:blocks.append({'key':key,'first':i,'last':i,'rows':1,'time':row['position'][0]})
        else:blocks[-1]['last']=i;blocks[-1]['rows']+=1
    cases.append({'input':{'order':','.join(x['kind'] for x in order),'soundtrack':soundtrack,'large':large,'audio':audio},'rows':len(r['rows']),'targetOrigin':r['target_origin'],'labels':r['labels'],'blocks':blocks})
budgets=[]
for f,c in itertools.product(range(1,401),range(3)):
    g=frame_grid(f);h,w=[(512,896),(768,1344),(1024,1792)][c];v=g['video_latents']*(h//32)*(w//32);a=2*g['audio_latents_per_channel'];n=100+v+a
    budgets.append({'input':{'frames':f,'canvas':c},'aligned':g['aligned'],'latent':g['video_latents'],'valid':g['port_duration_valid'],'rows':n,'stateBytes':n*5376*2,'oneHeadScoreBytes':n*n*2})
grids=[]
for points in [5,10,20]:
    for step in range(points):
        u=Fraction(points-1-step,points-1)
        grids.append({'points':points,'step':step,'videoSigma':float(12*u/(1+11*u)),'audioSigma':float(3*u/(1+2*u))})
report={'scope':'Independent Python packed rows and exact rational sigma arithmetic; no new model calls','source_sha256':hashlib.sha256((R/'labs/141-av-layout/reference.py').read_bytes()).hexdigest(),'layouts':cases,'budgets':budgets,'schedules':grids}
(D/'arithmetic-reference.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'layouts':len(cases),'budgets':len(budgets),'schedules':len(grids)}))
