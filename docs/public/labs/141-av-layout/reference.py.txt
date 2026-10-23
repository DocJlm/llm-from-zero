"""Original scalar reference for the documented H3 packed layout and clocks."""
from fractions import Fraction
import math,struct
from common import require,integer,number

def _shape(x):
    require(type(x) in (list,tuple) and len(x)==3 and all(integer(v,1,10000) for v in x),'Video shape must be three positive integers')
    require(x[1]%2==x[2]%2==0,'Spatial latent dimensions must divide the2x2patch')
    return tuple(x)
def _spatial(h,w):
    area=math.sqrt(h*w)
    return [(32*((1-h/area)/2+y/area),32*((1-w/area)/2+x/area)) for y in range(0,h,2) for x in range(0,w,2)]
def _span(frames):return sum((Fraction(5,3)*(1 if i%5==0 else 4) for i in range(frames)),Fraction())

def packed_layout(text_tags,references,target_shape=(2,4,4),target_audio=5):
    require(type(text_tags) is list and len(text_tags)<=10000 and all(type(x) is int and x in [0,1] for x in text_tags),'Invalid text/vision tags')
    F,H,W=_shape(target_shape);require(integer(target_audio,1,10000),'Audio latent count must be positive')
    require(type(references) is list and len(references)<=12,'Invalid reference list')
    seen=set()
    for ref in references:
        require(type(ref) is dict and set(ref)=={'id','kind','video_shape','audio_latents'},'Invalid reference fields')
        require(type(ref['id']) is str and ref['id'] and ref['id'] not in seen,'Invalid/duplicate reference ID');seen.add(ref['id'])
        require(ref['kind'] in ['image','video','audio'] and integer(ref['audio_latents'],0,10000),'Invalid reference kind/audio count')
        if ref['kind']=='audio':require(ref['video_shape'] is None and ref['audio_latents']>0,'Audio reference needs audio and no video geometry')
        else:
            shape=_shape(ref['video_shape'])
            if ref['kind']=='image':require(shape[0]==1 and ref['audio_latents']==0,'Image must be a single silent frame')
    rows=[{'tag':tag,'modality':'text','condition':True,'source':'prompt','position':[float(i),0.,0.]} for i,tag in enumerate(text_tags)]
    clock=Fraction(len(rows));labels=[];counts={'image':0,'video':0,'audio':0}
    def audio(source,n,h,w,origin,condition):
        grid=_spatial(h,w);left,right=grid[0][1],grid[-1][1]
        for channel,x in enumerate([left,right]):
            for j in range(n):rows.append({'tag':2,'modality':'audio','condition':condition,'source':source,'channel':channel,'position':[float(origin+j),0.,x]})
    def video(source,shape,origin,condition,image=False):
        f,h,w=shape;t=origin
        for k in range(f):
            for y,x in _spatial(h,w):rows.append({'tag':0,'modality':'video','condition':condition,'source':source,'frame':k,'position':[float(t),y,x]})
            t+=Fraction(5,3)*(1 if k%5==0 else 4)
    for ref in references:
        kind=ref['kind'];n=ref['audio_latents'];f,h,w=ref['video_shape'] if ref['video_shape'] else (0,H,W)
        if n:
            counts['audio']+=1;labels.append({'asset_id':ref['id'],'label':f'<Audio {counts["audio"]}>','kind':'soundtrack' if kind=='video' else 'audio'})
            audio(ref['id'],n,h,w,clock,True)
        if kind=='image':
            counts['image']+=1;labels.append({'asset_id':ref['id'],'label':f'<Picture {counts["image"]}>','kind':'image'});video(ref['id'],(f,h,w),clock,True,True);clock+=1
        elif kind=='video':
            counts['video']+=1;labels.append({'asset_id':ref['id'],'label':f'<Video {counts["video"]}>','kind':'video'});video(ref['id'],(f,h,w),clock,True);clock+=max(Fraction(n),_span(f))
        else:clock+=n
    origin=clock;audio('target',target_audio,H,W,origin,False);video('target',(F,H,W),origin,False)
    indices={m:[i for i,x in enumerate(rows) if x['modality']==m] for m in ['text','video','audio']}
    require(sorted(sum(indices.values(),[]))==list(range(len(rows))),'Layout failed to cover sequence')
    return {'rows':rows,'indices':indices,'labels':labels,'target_origin':float(origin),'condition_video_rows':sum(x['condition'] and x['modality']=='video' for x in rows),'condition_audio_rows':sum(x['condition'] and x['modality']=='audio' for x in rows)}

def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def row_timesteps(layout,video_t,audio_t):
    require(all(number(t) and 0<=t<=1 for t in [video_t,audio_t]),'Timesteps must be finite in[0,1]')
    values=[]
    for row in layout['rows']:
        if row['modality']=='audio':t=1. if row['condition'] else audio_t
        elif row['modality']=='video' and row['condition']:t=max(video_t,.999)
        else:t=video_t
        values.append(f32(t))
    unique=sorted(set(values));return {'unique':unique,'inverse':[unique.index(x) for x in values],'rows':values}

def frame_grid(frames):
    require(integer(frames,1,10000),'Requested frames must be integer1..10000')
    aligned=5+17*max(0,math.ceil((frames-5)/17))
    return {'requested':frames,'aligned':aligned,'video_latents':5*((aligned-5)//17)+2,'audio_latents_per_channel':round(Fraction(aligned*5,3)),'port_duration_valid':120<=aligned<=360}

def frame_resample_indices(count,source_fps,target_fps=24):
    require(integer(count,1,10000),'Empty/invalid reference frames')
    require(all(number(x) and x>0 for x in [source_fps,target_fps]),'Invalid fps')
    ratio=Fraction(str(target_fps))/Fraction(str(source_fps));boundary=[math.floor(i*ratio+Fraction(1,2)) for i in range(count+1)]
    return [i for i in range(count) for _ in range(boundary[i+1]-boundary[i])]

def sigma_grid(points,shift):
    require(integer(points,2,10000) and number(shift) and shift>0,'Invalid sigma grid arguments')
    return [shift*(1-i/(points-1))/(1+(shift-1)*(1-i/(points-1))) for i in range(points)]
def flow_step(x,v,sigma,next_sigma):
    require(all(number(z) for z in [x,v,sigma,next_sigma]) and 0<=next_sigma<sigma<=1,'Invalid Euler step')
    return x+(sigma-next_sigma)*v
