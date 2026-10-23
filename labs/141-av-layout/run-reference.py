import argparse,itertools,math,copy
from common import fresh,save,digest
from reference import packed_layout,row_timesteps,frame_grid,frame_resample_indices,sigma_grid,flow_step
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();results=[]
refs=[{'id':'appearance','kind':'image','video_shape':[1,4,6],'audio_latents':0},{'id':'motion-with-sound','kind':'video','video_shape':[3,2,4],'audio_latents':4},{'id':'sound','kind':'audio','video_shape':None,'audio_latents':3}]
scenes=[]
for order in itertools.permutations(refs):
    for shape,na in itertools.product([(2,4,4),(7,4,6)],[3,5]):
        layout=packed_layout([1,0,0,1],list(order),shape,na);plan=row_timesteps(layout,.5,.8)
        assert len(layout['rows'])==4+6+6+8+6+shape[0]*(shape[1]//2)*(shape[2]//2)+2*na
        assert layout['condition_video_rows']==12 and layout['condition_audio_rows']==14
        assert all(plan['unique'][i]==t for i,t in zip(plan['inverse'],plan['rows']))
        scenes.append({'order':[x['id'] for x in order],'shape':shape,'audio':na,'rows':len(layout['rows']),'layout_sha256':digest(layout),'target_origin':layout['target_origin'],'labels':layout['labels']})
        results.append({'case':'layout-and-row-time','passed':True})
frames=[frame_grid(i) for i in range(1,401)]
for row in frames:assert row['aligned']>=row['requested'] and row['aligned']-row['requested']<17 and row['aligned']%17==5
for fps in [12,24,30,48]:
    for count in [13,24,49,120]:
        indices=frame_resample_indices(count,fps);assert all(0<=i<count for i in indices) and indices==sorted(indices)
        results.append({'case':'frame-resample','count':count,'fps':fps,'output_count':len(indices),'passed':True})
for shift,points in itertools.product([1,3,12],[2,5,20]):
    grid=sigma_grid(points,shift);x=-2.;v=5.
    for s,n in zip(grid,grid[1:]):x=flow_step(x,v,s,n)
    assert abs(x-3)<1e-12;results.append({'case':'constant-velocity-flow','shift':shift,'points':points,'updates':points-1,'final':x,'passed':True})
negative=[]
def reject(name,fn):
    try:fn()
    except ValueError as e:negative.append({'case':name,'rejected':True,'error':str(e)});return
    raise AssertionError(name)
for x in [True,0,-1,1.5,float('nan')]:reject('bad-frame-count',lambda x=x:frame_grid(x))
reject('duplicate-id',lambda:packed_layout([1],[refs[0],refs[0]]))
reject('bool-dimension',lambda:packed_layout([1],[],(True,4,4)))
reject('odd-patch-shape',lambda:packed_layout([1],[],(2,3,4)))
reject('bad-text-tag',lambda:packed_layout([True],[]))
reject('nonfinite-time',lambda:row_timesteps(packed_layout([1],[]),float('nan'),.5))
reject('bad-fps',lambda:frame_resample_indices(10,0))
reject('empty-frames',lambda:frame_resample_indices(0,24))
reject('invalid-flow-order',lambda:flow_step(1,2,.5,.7))
reject('bool-grid-size',lambda:sigma_grid(True,12))
out=fresh(a.output);save(out/'results.json',{'passed':True,'layout_cases':24,'frame_cases':400,'checks':results,'negative_cases':negative,'scenes':scenes,'frame_grid':frames,'model_calls':0,'scope':'Original exact/scalar arithmetic, no model or perceptual evaluation'})
save(out/'example-layout.json',packed_layout([1,0,0,1],refs));save(out/'example-timesteps.json',row_timesteps(packed_layout([1,0,0,1],refs),.5,.8));print('24layouts,400framecounts,16resamples,9flows,14negative cases passed')
