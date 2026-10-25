"""Real small-model shape, isolation and gradient checks; zero optimizer updates."""
from pathlib import Path
import argparse,copy,sys
import torch
from model import BeatFlow,stack_conditions
from views import View
from protocol import *

def verify(groot,eroot):
    torch.set_num_threads(2);torch.manual_seed(153);torch.use_deterministic_algorithms(True)
    checks=[];calls={'forward_entries':0,'forward_completed':0,'velocity_calls':0,'encode_calls':0,'autograd_calls':0,'optimizer_updates':0}
    def check(name,value,detail=None):checks.append({'name':name,'passed':bool(value),'detail':detail});assert value,name
    def forward(m,x,t,c):
        calls['forward_entries']+=1;y=m(x,t,c);calls['forward_completed']+=1;return y
    def encode(m,c):calls['encode_calls']+=1;return m.encode_conditions(c)
    def reject(name,fn):
        try:fn()
        except (ProtocolError,ValueError):check(name,True)
        else:check(name,False)
    g=View(groot);e=View(eroot);grids=sorted(g.cases);erids=sorted(e.cases)
    c=stack_conditions([g.load(grids[0]),e.load(erids[0])]);torch.manual_seed(153);timed=BeatFlow('timed');torch.manual_seed(153);pooled=BeatFlow('pooled')
    check('same parameter count',timed.specification()['parameters']==pooled.specification()['parameters'],timed.specification())
    check('same initial state across arms',all(torch.equal(v,pooled.state_dict()[k]) for k,v in timed.state_dict().items()))
    check('architecture parameter accounting',timed.specification()['parameters']==79524)
    x=torch.randn(2,200,4);t=torch.tensor([.2,.8]);zero=forward(timed,x,t,c)
    check('default head produces finite zeros with correct shape',tuple(zero.shape)==(2,200,4) and torch.isfinite(zero).all() and not zero.any())
    # Deliberately expose information/gradient paths that the zero head masks.
    with torch.no_grad():timed.out_proj.weight.normal_(0,.02)
    pooled.load_state_dict(copy.deepcopy(timed.state_dict()));timed.eval();pooled.eval()
    y=forward(timed,x,t,c);enc=encode(timed,c);calls['velocity_calls']+=1;cached=timed.velocity(x,t,enc)
    check('fresh vs cached input embeddings',torch.allclose(y,cached,atol=1e-6,rtol=1e-5))
    check('encoded target-free prefix shape',enc['prefix'].shape==(2,255,64) and enc['valid'].shape==(2,255))
    altered={k:v.clone() for k,v in c.items()};altered['audio'][0]=123.;altered['frames'][1]=1.
    ignored=forward(timed,x,t,altered);check('unavailable modalities cannot affect output',torch.allclose(y,ignored,atol=1e-6,rtol=1e-5))
    swap={k:v[[1,0]] for k,v in c.items()};ys=forward(timed,x[[1,0]],t[[1,0]],swap)
    check('batch rows independent',torch.allclose(y[[1,0]],ys,atol=2e-6,rtol=1e-5))
    shuffled={k:v.clone() for k,v in c.items()};shuffled['frames']=shuffled['frames'][:,torch.randperm(48)];shuffled['audio']=shuffled['audio'][:,torch.randperm(200)]
    pt=encode(pooled,c);ps=encode(pooled,shuffled);tt=encode(timed,shuffled)
    check('pooled condition loses temporal permutation',torch.allclose(pt['prefix'],ps['prefix'],atol=2e-6,rtol=1e-5))
    check('timed condition retains temporal permutation',float((tt['prefix']-enc['prefix']).abs().max().detach())>1e-4)
    check('same physical time gives same position encoding',torch.allclose(timed.time_positions(48,12,'cpu')[6],timed.time_positions(200,50,'cpu')[25],atol=1e-7,rtol=1e-6))
    xx=x.clone().requires_grad_();yy=forward(timed,xx,t,c);loss=yy.square().mean()
    parameters=[xx,timed.video_cnn[0].weight,timed.audio_proj.weight,timed.text_embed.weight];calls['autograd_calls']+=1;grads=torch.autograd.grad(loss,parameters)
    for name,grad in zip(['target','video','audio','text'],grads):check(name+' path finite nonzero gradient',torch.isfinite(grad).all() and grad.abs().sum()>0)
    check('PAD token has zero gradient',not grads[-1][0].any())
    bad={k:v.clone() for k,v in c.items()};bad['target']=torch.zeros(2,200,4);reject('target field rejected',lambda:forward(timed,x,t,bad))
    bad={k:v.clone() for k,v in c.items()};bad['tokens'][0,1]=999;reject('unknown token rejected',lambda:forward(timed,x,t,bad))
    bad={k:v.clone() for k,v in c.items()};bad['video_mask'][0,0]=False;reject('partial modality mask rejected',lambda:forward(timed,x,t,bad))
    bad={k:v.clone() for k,v in c.items()};bad['audio'][0,0,0]=float('nan');reject('NaN even in unavailable modality rejected',lambda:forward(timed,x,t,bad))
    reject('time outside path rejected',lambda:forward(timed,x,torch.tensor([-.1,.2]),c))
    reject('target length rejected',lambda:forward(timed,x[:,:199],t,c))
    reject('generation view cannot provide target',lambda:g.load(grids[0],with_target=True))
    reject('no target view may open in supervised mode',lambda:View(groot,supervised=True))
    check('G physical view has no WAV or controls',all(v['role'] in ('requests','video','frame') for v in g.store.files.values()))
    check('E physical view has only source audio',all(v['role'] in ('requests','audio') for v in e.store.files.values()))
    return {'passed':True,'checks':checks,'counts':calls,'parameters':79524,'mode_specifications':[timed.specification(),pooled.specification()],'head_diagnostic':'one fresh zero-head forward; head then randomized without optimizer to expose paths','runtime':{'python':sys.version.split()[0],'torch':torch.__version__,'numpy':np.__version__,'device':'cpu'},'training_performed':False,'neural_quality_claim':False,'read_audit_G':g.store.audit,'read_audit_E':e.store.audit}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--G',required=True);p.add_argument('--E',required=True);p.add_argument('--output',required=True);a=p.parse_args();out=new_dir(a.output);r=verify(a.G,a.E);write_json(out/'read-audit-G.json',r.pop('read_audit_G'));write_json(out/'read-audit-E.json',r.pop('read_audit_E'));write_json(out/'results.json',r);print(json.dumps({'passed':True,'checks':len(r['checks']),'parameters':r['parameters'],'calls':r['counts']}))
