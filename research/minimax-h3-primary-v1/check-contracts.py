"""Bounded CPU checks of read upstream arithmetic; no model loading or network."""
from pathlib import Path
import ast,copy,hashlib,itertools,json,math,time,sys
from fractions import Fraction
import numpy as np
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-h3-primary-v1/diffusers/src/diffusers'
OUT=D/(sys.argv[1] if len(sys.argv)>1 else 'contract-checks.json');assert not OUT.exists()
started=time.time();torch.set_num_threads(1);records=[];extracted=[]
def node(path,name,owner=None):
    p=C/path;tree=ast.parse(p.read_text(encoding='utf8'))
    if owner:tree=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==owner)
    obj=copy.deepcopy(next(x for x in tree.body if getattr(x,'name',None)==name))
    extracted.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'name':name,'owner':owner,'lines':[obj.lineno,obj.end_lineno]})
    return obj
def install(obj,env):
    if isinstance(obj,ast.FunctionDef):obj.decorator_list=[]
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),obj],type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),'<isolated-reviewed-upstream>','exec'),env)
    return env[obj.name]
def ok(name,**values):records.append({'name':name,'passed':True,**values})
def reject(name,fn):
    try:fn()
    except ValueError as e:ok(name,rejected=True,message=str(e));return
    raise AssertionError('Expected ValueError: '+name)
env={'torch':torch,'np':np,'MINIMAX_H3_FPS':24,'MINIMAX_H3_AUDIO_LATENTS_PER_SECOND':40,'MINIMAX_H3_MIN_ASPECT_RATIO':.25,'MINIMAX_H3_MAX_ASPECT_RATIO':4,'_ROPE_FRAME_RESCALE':5/3,'_ROPE_FRAMES_PER_LATENT':(1,4,4,4,4),'_ROPE_SPATIAL_SCALE':32}
for name in ['resolve_canvas_size','align_num_frames','video_latent_num_frames','audio_latent_num_frames']:
    install(node('modular_pipelines/minimax_h3/modular_pipeline.py',name),env)
for f in range(1,401):
    expected=next(x for x in range(f,f+17) if x%17==5)
    aligned=env['align_num_frames'](f,17,5);latent=env['video_latent_num_frames'](aligned,17,5);audio=env['audio_latent_num_frames'](aligned)
    assert aligned==expected and latent==5*((expected-5)//17)+2 and audio==round(Fraction(expected*5,3))
    ok('frame-grid',requested=f,aligned=aligned,video_latents=latent,audio_latents_per_channel=audio,accepted_by_v040_duration=120<=aligned<=360)
for f in [0,-1]:reject('nonpositive-frame',lambda f=f:env['align_num_frames'](f,17,5))
for f in [1,4,17,96,120,240,360]:reject('unaligned-latents',lambda f=f:env['video_latent_num_frames'](f,17,5))
canvases=[]
for aw,ah in [(16,9),(9,16),(1,1),(4,3),(3,4),(21,9),(4,1),(1,4)]:
    h,w=env['resolve_canvas_size'](aw,ah,32,768,768*1344)
    assert h%32==w%32==0 and h>0 and w>0
    assert env['resolve_canvas_size'](aw*10,ah*10,32,768,768*1344)==(h,w)
    canvases.append({'aspect':[aw,ah],'height':h,'width':w,'final_pixels':h*w,'pre_rounding_area_cap':768*1344});ok('canvas',**canvases[-1])
for aw,ah in [(0,1),(-1,1),(5,1),(1,5)]:reject('bad-aspect',lambda aw=aw,ah=ah:env['resolve_canvas_size'](aw,ah,32,768,768*1344))
for name in ['patchify_video_latents','_spatial_position_grid','_temporal_position_grid','_frame_position_grid']:
    install(node('modular_pipelines/minimax_h3/before_denoise.py',name),env)
build=install(node('modular_pipelines/minimax_h3/before_denoise.py','build_packed_sequence','MiniMaxH3PrepareLayoutStep'),env)
for batch,channels,frames,h,w in itertools.product([1,2],[1,3],[1,2],[2,4],[2,6]):
    shape=(batch,channels,frames,h,w);x=torch.arange(math.prod(shape),dtype=torch.float64).reshape(shape);actual=env['patchify_video_latents'](x,(1,2,2))
    rows=[]
    for b,t,y,z in itertools.product(range(batch),range(frames),range(0,h,2),range(0,w,2)):
        rows.append([x[b,c,t,y+dy,z+dz].item() for c,dy,dz in itertools.product(range(channels),range(2),range(2))])
    assert torch.equal(actual,torch.tensor(rows,dtype=torch.float64));ok('patchify-nested-loop-reference',shape=shape,rows=len(rows))
reject('nondivisible-patch',lambda:env['patchify_video_latents'](torch.zeros(1,1,1,3,2),(1,2,2)))
for text,frames,h,w,audio,anchors in itertools.product([1,4],[2,7],[2,4],[2,6],[3,5],[(),('first',),('last',),('first','last')]):
    tags=torch.tensor([1]*text);pos,mt,vi,ai,ti,nv,na=build(tags,frames,h,w,audio,(1,2,2),2,2,0,anchors)
    per=h*w//4;N=text+len(anchors)*per+2*audio+frames*per
    assert pos.shape==(N,3) and nv==len(anchors)*per and na==0
    assert sorted(torch.cat([vi,ai,ti]).tolist())==list(range(N))
    assert mt[ti].eq(1).all() and mt[vi].eq(0).all() and mt[ai].eq(2).all()
    assert torch.equal(pos[ai[:audio],0],pos[ai[audio:],0]) and pos[ai,1].eq(0).all()
    area=math.sqrt(h*w)
    hgrid=[32*((1-h/area)/2+y/area) for y in range(0,h,2)]
    wgrid=[32*((1-w/area)/2+z/area) for z in range(0,w,2)]
    expected_hw=torch.tensor(list(itertools.product(hgrid,wgrid)),dtype=torch.float64)
    assert torch.allclose(pos[vi[nv:]][:per,1:],expected_hw,atol=1e-12,rtol=0)
    assert torch.allclose(pos[ai,2],torch.tensor([wgrid[0]]*audio+[wgrid[-1]]*audio,dtype=torch.float64),atol=1e-12,rtol=0)
    # Separate first-principles time oracle: accumulate the documented frame-span pattern as rational values.
    expected_times=[float(Fraction(text)+sum((Fraction(5,3)*(1 if j%5==0 else 4) for j in range(k)),Fraction())) for k in range(frames)]
    got=pos[vi[nv:],0].reshape(frames,per)[:,0]
    assert torch.allclose(got,torch.tensor(expected_times,dtype=torch.float64),atol=1e-12,rtol=0)
    ok('packed-layout',text=text,frames=frames,latent_hw=[h,w],audio_per_channel=audio,anchors=anchors,rows=N)
reject('invalid-anchor',lambda:build(torch.ones(1,dtype=torch.long),2,2,2,3,(1,2,2),2,2,0,('middle',)))
cls=node('schedulers/scheduling_minimax_h3.py','MiniMaxH3Scheduler');cls.bases=[]
senv={'torch':torch,'register_to_config':lambda f:f}
Scheduler=install(cls,senv)
schedule_records=[]
for shift,points in itertools.product([1.,3.,12.],[2,3,5,10,20]):
    s=Scheduler(shift);s.set_timesteps(points);expected=[float(Fraction(int(shift))*Fraction(points-1-i,points-1)/(1+(int(shift)-1)*Fraction(points-1-i,points-1))) for i in range(points)]
    assert torch.allclose(s.sigmas,torch.tensor(expected,dtype=torch.float32),atol=2e-7,rtol=0)
    assert len(s.timesteps)==points-1
    x=torch.tensor([-.5,2.],dtype=torch.float64);oracle=x.clone();velocity=torch.tensor([.25,-.75],dtype=torch.float64)
    for i,t in enumerate(s.timesteps):
        dt=1-float(t);ratio=float(s.sigmas[i+1])/float(s.sigmas[i]);x=s.step(velocity,t,x,return_dict=False)[0]
        oracle=oracle+(1-ratio)*dt*velocity
        assert torch.allclose(x,oracle,atol=1e-12,rtol=0)
    schedule_records.append({'shift':shift,'grid_points':points,'step_calls':points-1,'sigmas':s.sigmas.tolist(),'final':x.tolist()});ok('schedule-and-constant-velocity',shift=shift,points=points,step_calls=points-1)
for sigmas in [[1,1,0],[0,1,0],[1,.2],[0],[1,float('nan'),0]]:reject('invalid-explicit-sigmas',lambda sigmas=sigmas:Scheduler().set_timesteps(sigmas=sigmas))
for shift in [0,-1]:reject('invalid-shift',lambda shift=shift:Scheduler(shift))
reject('too-few-grid-points',lambda:Scheduler().set_timesteps(1))
s=Scheduler();s.set_timesteps(3);reject('integer-timestep',lambda:s.step(torch.ones(1),0,torch.zeros(1),return_dict=False))
for t in [0.,.5,.999,1.]:
    x=torch.tensor([2.,4.]);noise=torch.tensor([-1.,1.]);assert torch.equal(s.scale_noise(x,t,noise),t*x+(1-t)*noise);ok('conditioning-noise',t=t)
example_frames=env['align_num_frames'](240,17,5);frames=env['video_latent_num_frames'](example_frames,17,5);audio=env['audio_latent_num_frames'](example_frames)
Nv=frames*(768//32)*(1344//32);N=100+Nv+2*audio
example={'requested_frames':240,'aligned_frames':example_frames,'seconds':example_frames/24,'video_latent_frames':frames,'video_rows':Nv,'audio_rows':2*audio,'text_rows_assumed':100,'total_rows':N,'one_bf16_hidden_state_bytes':N*5376*2,'hypothetical_one_head_bf16_score_matrix_bytes':N*N*2,'hypothetical_56_head_bf16_scores_bytes':56*N*N*2,'is_measured_memory':False}
data={'passed':True,'checks':len(records),'torch_version':torch.__version__,'numpy_version':np.__version__,'seconds':time.time()-started,'scope':'Isolated reviewed arithmetic and packed-layout helpers; scheduler mixin bases omitted and config decorator replaced by identity; no pipeline/config serialization validation','extracted':extracted,'model_forward_calls':0,'backward_calls':0,'optimizer_updates':0,'model_generation':0,'GPU_calls':0,'API_calls':0,'weights_downloaded':0,'canvases':canvases,'schedules':schedule_records,'resource_example':example,'records':records}
OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:data[k] for k in ['passed','checks','seconds','model_forward_calls','resource_example']}))
