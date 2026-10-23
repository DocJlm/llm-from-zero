"""Original deterministic colored-car worlds, paired conditions and world-level splits."""
import itertools,math
from common import digest,encoded,integer,number,require,sha_string

VERSION=1
COLORS=[(1.,0.,0.),(0.,1.,0.),(1.,1.,0.),(1.,0.,1.)]
MODES=['text','first','both','reference']
PARAMETERS=list(itertools.product(range(4),range(2),range(3),[2,3,4,5],range(2)))
assert len(PARAMETERS)==192

def picture(color,row,x,marker=None):
    pixels=[0.]*48
    if marker is not None:pixels[(3*4+marker)*3+2]=1.
    lo=int(math.floor(x));hi=min(3,lo+1);fraction=x-lo
    for col,weight in [(lo,1-fraction),(hi,fraction)]:
        for channel,value in enumerate(color):pixels[(row*4+col)*3+channel]+=weight*value
    return pixels

def positions(direction,event,marker):
    start,end=(0.,3.) if direction==0 else (3.,0.)
    return [start+(marker-start)*t/event if t<=event else marker+(end-marker)*(t-event)/(7-event) for t in range(8)]

def asset(world_id,name,kind,shape,values):
    content={'kind':kind,'shape':shape,'values':values,'tick_hz':1}
    return {'id':world_id+':'+name,**content,'sha256':digest(content)}

def make_world(index):
    require(integer(index,0,191),'World index must be an integer0..191')
    color,direction,row,event,side=PARAMETERS[index];world_id=f'W{index:04d}'
    marker=1+event%2;path=positions(direction,event,marker)
    video=[v for x in path for v in picture(COLORS[color],row,x,marker)]
    motion=[v for x in path for v in picture((.5,.5,.5),row,x,marker)]
    audio=[float(channel==side and t==event) for channel in range(2) for t in range(8)]
    assets=[asset(world_id,'first','image',[1,4,4,3],video[:48]),asset(world_id,'last','image',[1,4,4,3],video[-48:]),asset(world_id,'appearance','image',[1,4,4,3],picture(COLORS[color],1,1.)),asset(world_id,'motion','video',[8,4,4,3],motion),asset(world_id,'sound','audio',[2,8,1],audio)]
    target={'video':video,'audio':audio,'video_shape':[8,4,4,3],'audio_shape':[2,8,1]}
    return {'version':VERSION,'id':world_id,'index':index,'parameters':{'color':color,'direction':direction,'row':row,'event':event,'side':side,'marker':marker},'path_x':path,'assets':assets,'target':target,'target_sha256':digest(target)}

def split_map():
    ids=sorted((f'W{i:04d}' for i in range(192)),key=lambda x:digest('Lab141/world-split-v1/'+x))
    return {wid:('train' if i<128 else 'dev' if i<160 else 'test') for i,wid in enumerate(ids)}

SPLITS=split_map()

def make_requests(world):
    p=world['parameters'];full=[1+p['color'],5+p['direction'],7+p['row']*4+p['event']-2,19+p['side']]
    assets={x['id'].split(':')[1]:x for x in world['assets']};rows=[]
    for mode,names,tokens in [('text',[],full),('first',['first'],[0,*full[1:]]),('both',['first','last'],[0,0,*full[2:]]),('reference',['appearance','motion','sound'],[0,0,0,0])]:
        refs=[{'asset_id':assets[name]['id'],'sha256':assets[name]['sha256'],'role':name} for name in names]
        rows.append({'version':VERSION,'id':world['id']+'/'+mode,'world_id':world['id'],'mode':mode,'split':SPLITS[world['id']],'tokens':tokens,'references':refs,'target_sha256':world['target_sha256']})
    return rows

def validate_world(world):
    require(type(world) is dict and integer(world.get('index'),0,191),'Invalid world/index')
    require(sha_string(world.get('target_sha256')),'Invalid target SHA')
    for item in world.get('assets',[]):
        require(type(item) is dict and sha_string(item.get('sha256')),'Invalid asset/hash')
        require(all(integer(x,1) for x in item.get('shape',[])),'Invalid asset dimensions')
        require(all(number(x) and 0<=x<=1 for x in item.get('values',[])),'Invalid asset values')
    require(encoded(world)==encoded(make_world(world['index'])),'World differs from registered generator, identity or content')

def validate_dataset(worlds,requests):
    require(len(worlds)==192 and len(requests)==768,'Dataset must contain192worlds/768requests')
    require([w.get('index') for w in worlds]==list(range(192)),'Missing/duplicate/reordered world indices')
    for w in worlds:validate_world(w)
    expected=[r for w in worlds for r in make_requests(w)]
    require(encoded(requests)==encoded(expected),'Request identity/order/role/hash/split/tokens mismatch')
    # Independent physical invariants in addition to generator identity.
    for world in worlds:
        p=world['parameters'];video=world['target']['video'];audio=world['target']['audio'];mass=sum(COLORS[p['color']])
        centers=[]
        for t in range(8):
            weights=[sum(video[t*48+(p['row']*4+x)*3:t*48+(p['row']*4+x)*3+3]) for x in range(4)]
            require(abs(sum(weights)-mass)<1e-12,'Car mass changed')
            centers.append(sum(x*v for x,v in enumerate(weights))/mass)
        require(abs(centers[p['event']]-p['marker'])<1e-12,'Event and marker do not coincide')
        require(all((b-a)*(1 if p['direction']==0 else -1)>=-1e-12 for a,b in zip(centers,centers[1:])),'Nonmonotone motion')
        require(sum(audio)==1 and audio[p['side']*8+p['event']]==1,'Wrong stereo event')
    return {'worlds':192,'requests':768,'assets':960,'splits_worlds':{'train':128,'dev':32,'test':32},'modes':MODES,'same_world_kept_together':True,'format_OOD':False}
