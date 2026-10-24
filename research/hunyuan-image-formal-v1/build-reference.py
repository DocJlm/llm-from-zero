from pathlib import Path
import json,itertools,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
routes={'dit':(8,4,4,2),'base21':(32,64,64,1),'refiner21':(16,32,128,1),'image30':(16,32,32,1)}
shapes=[]
for route,h,w,b in itertools.product(routes,[512,768,1024,2048],[512,768,1024,2048],[1,2,4]):
    down,native,model,patch=routes[route];lh,lw=h//down,w//down
    shapes.append({'input':dict(route=route,height=h,width=w,bytes=b),'expected':dict(latentH=lh,latentW=lw,nativeChannels=native,modelChannels=model,tokens=(h//(down*patch))*(w//(down*patch)),patchScalars=model*patch*patch,nativeBytes=lh*lw*native*b,modelBytes=lh*lw*model*b,rgb8Bytes=h*w*3)})
source=R/'research/hunyuan-image-code-v1/image30-packing-v1.json';record=json.loads(source.read_bytes());packing=record['details']['packing']
matrix=packing['full_mask'];assert len(matrix)==27 and all(len(r)==27 for r in matrix)
pub=[]
for q,phase in itertools.product(range(27),['first','later']):
    allowed=[k for k,x in enumerate(matrix[q]) if x];updated=list(range(27)) if phase=='first' else [19,20,21,22,23,24,25]
    pub.append({'input':dict(query=q,phase=phase),'expected':dict(allowed=allowed,updatedQueries=updated,selectedUpdated=q in updated,stablePrefix=19,unusedEnd=1)})
paper=[[0],[0,1],[0,2],[0,2,3],[0,2,3,4]];lab=[]
for cond,moment,policy,q,valid in itertools.product(['clean','noisy','text'],range(3),['auto','keep'],range(4),[5,6]):
    t=[1,.5,.25][moment]
    current={'clean':[.25,-.5],'noisy':[.25+.75*t,-.5-.5*t],'text':None}[cond]
    reuse=moment>0 and (cond!='noisy' or policy=='keep');bad=reuse and cond=='noisy'
    lab.append({'input':dict(condition=cond,moment=moment,policy=policy,query=q,textValid=valid),'expected':dict(current=current,used=[1,-1] if bad else current,cacheUsed=reuse,invalidReuse=bad,updatedQueries=65 if reuse else 137,stablePrefix=cond!='noisy',visibleKeys=valid+64+(65 if q>=2 else 0),allowedGroups=[0,1] if q<2 else [0,1,2,3])})
data={'scope':'Independent shape conservation, hand-written block rules, and frozen public-code fixture; no neural execution','published_reference':{'path':source.relative_to(R).as_posix(),'sha256':hashlib.sha256(source.read_bytes()).hexdigest()},'shape':shapes,'paper':[{'input':q,'expected':{'allowed':v}} for q,v in enumerate(paper)],'published':pub,'published_matrix':matrix,'lab':lab}
(D/'interactive-reference.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:len(data[k]) for k in ['shape','paper','published','lab']})
