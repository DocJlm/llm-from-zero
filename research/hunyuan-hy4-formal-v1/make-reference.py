from pathlib import Path
import json,math,itertools
D=Path(__file__).resolve().parent
score_lists={'parcel':[[9,4,2,8,0,0],[2,9,8,3,1,1],[1,7,9,0,2,2],[1,9,8,2,4,4],[2,5,9,1,3,3],[1,3,9,2,8,8]],'box':[[2,9,8,3,0,0],[1,8,9,2,3,3],[2,7,9,1,4,4],[1,9,8,2,3,3],[2,4,9,1,8,8],[1,2,9,3,7,7]]}
paths=[]
for pattern,query,k,prefix,sink in itertools.product(['full','group','once'],['parcel','box'],[1,2,3,6],[3,6],[0,2]):
 layout={'full':'FFFFFF','group':'FSSFSS','once':'FSSSSS'}[pattern];rows=[];anchor=None;selected=None;needed=[0,1,2] if query=='parcel' else [1,2]
 for i,kind in enumerate(layout):
  local=sorted(range(prefix),key=lambda j:(-score_lists[query][i][j],j))[:k]
  if kind=='F':selected=local.copy();anchor=i
  logits=[.15*(i+1)*(j+1)+(.2*(-1)**j if query=='box' else 0) for j in selected];values=[(-1)**j*(j+1)+.1*i for j in selected];den=math.exp(sink)+sum(math.exp(v) for v in logits);weights=[math.exp(v)/den for v in logits]
  rows.append(dict(layer=i,kind=kind,anchor=anchor,selected=selected.copy(),local=local,logits=logits,values=values,weights=weights,sinkWeight=math.exp(sink)/den,output=sum(w*v for w,v in zip(weights,values)),evidenceHit=len(set(selected)&set(needed))))
 paths.append({'input':dict(pattern=pattern,query=query,k=k,prefix=prefix,sink=sink),'expected':dict(rows=rows,needed=needed,full=layout.count('F'),shared=layout.count('S'),selectionWork=layout.count('F')*prefix,mainKVLayers=6,mainReads=6*min(k,prefix))})
streams=[]
for inp,pre,post,scale in itertools.product(['same','split','zero'],['initial','zero','open'],[-2,0,2],[.01,1]):
 x={'same':[1,1,1,1],'split':[1,-.5,2,.5],'zero':[0,0,0,0]}[inp];norm=math.sqrt(sum(v*v for v in x)/4+1e-6);b={'initial':-math.log(3),'zero':0,'open':2}[pre]
 # Independently expanded matrix rows rather than invoking the JavaScript utility.
 a_raw=[x[0]-x[2],x[1]-x[3],x[0]+x[1],x[2]+x[3]];b_raw=[x[1]-x[2],x[0]-x[3],x[2]-x[0],x[3]-x[1]]
 a=[1/(1+math.exp(-(scale*v/norm+b)))+1e-6 for v in a_raw];beta=[2/(1+math.exp(-(scale*v/norm+post)))+1e-6 for v in b_raw];z=sum(v*w for v,w in zip(x,a));normalized=z/math.sqrt(z*z+1e-6);update=.5*normalized;y=[v+w*update for v,w in zip(x,beta)];yn=math.sqrt(sum(v*v for v in y)/4+1e-6);h=[1/(1+math.exp(-(scale*v/yn-math.log(3))))+1e-6 for v in [y[0]-y[3],y[1]-y[2],y[0]+y[2],y[1]+y[3]]]
 streams.append({'input':dict(input=inp,pre=pre,post=post,scale=scale),'expected':dict(x=x,norm=norm,read=a,readSum=sum(a),write=beta,z=z,normalized=normalized,update=update,after=y,head=h,output=sum(v*w for v,w in zip(y,h)))})
assert len(paths)==96 and len(streams)==54
result={'scope':'Original independent Python record-level and scalar reference; no model execution or quality evidence','paths':paths,'streams':streams}
with (D/'interactive-reference.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'paths':len(paths),'layers':len(paths)*6,'streams':len(streams)})
