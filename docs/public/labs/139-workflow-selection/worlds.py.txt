"""256 original archive worlds; answers are generated separately from visible input."""
import hashlib
from common import digest

VIEWS=['short','long','reordered','paraphrase']
QUERIES=['current','future']
def key(w):return hashlib.sha256(('Lab139/world-v1/'+w).encode()).hexdigest()
def split_worlds():
    ids=['w'+str(i).zfill(3) for i in range(256)]
    ordered=sorted(ids,key=key)
    groups={'missing':ordered[:16],'conflict':ordered[16:32],'complete':ordered[32:]}
    result={}
    for kind,group in groups.items():
        n=len(group);a=n//2;b=a+n//4
        for split,part in [('train',group[:a]),('dev',group[a:b]),('test',group[b:])]:
            for wid in part:result[wid]=(split,kind)
    return result
def make_world(wid,kind):
    number=int(wid[1:]);base=number//8;delta=number%8-3;docs=[]
    for i in range(12):
        docs.append({'id':'d'+str(i),'kind':'base','item':'other','revision':1,'value':(number+i)%32,'time':1,'source':'src'+str(i)})
    docs[0].update(item='target',value=base)
    docs[1].update(kind='delta',item='target',revision=2,value=delta,time=2)
    if kind=='missing':docs[0].update(kind='unavailable',value=None)
    if kind=='conflict':docs[2].update(kind='delta',item='target',revision=2,value=delta+1,time=2)
    return {'world_id':wid,'documents':docs,'schema':'archive-world-v1'}
def tasks(world):
    rows=[]
    for view in VIEWS:
        plan=['d0','d1','d2','d3']
        if view=='reordered':plan=list(reversed(plan))
        if view=='paraphrase':plan=['d1','d3','d0','d2']
        for query in QUERIES:
            rows.append({'task_id':world['world_id']+'/'+view+'/'+query,'world_id':world['world_id'],'query':query,'view':view,'plan':plan,'world_sha256':digest(world)})
    return rows
def answer(wid,kind,query):
    # Construction-time answer key only. The workflow module never imports this.
    if query=='future':return {'status':'refuse','value':None,'evidence':[],'revision':0}
    if kind=='conflict':return {'status':'refuse','value':None,'evidence':['d1','d2'],'revision':2}
    if kind=='missing':return {'status':'refuse','value':None,'evidence':['d0','d1'],'revision':2}
    n=int(wid[1:]);return {'status':'answer','value':n//8+n%8-3,'evidence':['d0','d1'],'revision':2}
