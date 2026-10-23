"""Independent scalar RVQ and Music3 clock/window arithmetic."""
from fractions import Fraction
import math,re
from common import require,integer,number
def quantize(vector,books):
    require(type(vector) is list and len(vector)==8 and all(number(x) for x in vector),'Expected finite8vector')
    require(type(books) is list and len(books)==8,'Expected8books')
    residual=list(vector);codes=[];rebuilt=[0.]*8;steps=[]
    for layer,book in enumerate(books):
        require(type(book) is list and len(book)>0 and all(type(v) is list and len(v)==8 and all(number(x) for x in v) for v in book),'Invalid codebook')
        distances=[sum((a-b)**2 for a,b in zip(residual,v)) for v in book];selected=min(range(len(book)),key=lambda k:(distances[k],k));codes.append(selected)
        for j,value in enumerate(book[selected]):residual[j]-=value;rebuilt[j]+=value
        steps.append({'layer':layer,'id':selected,'squared_error':sum(x*x for x in residual)})
    return {'codes':codes,'reconstruction':rebuilt,'residual':residual,'steps':steps}
def window_plan(frames):
    require(integer(frames,1,9000),'Frames must be integer1..9000')
    starts=[0] if frames<=200 else list(range(0,frames-100,100));chunks=[];cursor=0
    for i,start in enumerate(starts):
        n=min(200,frames-start);latent=max(1,int(Fraction(n*441,128)));left=0 if i==0 else 86;right=0 if i==len(starts)-1 else 258;kept=latent-left-right;require(kept>0,'Invalid crop geometry')
        chunks.append({'frame_start':start,'frame_count':n,'latent_length':latent,'carry_range':[max(0,latent-344),max(max(0,latent-344),latent-172)],'left_crop':left,'right_crop':right,'kept_latents':kept,'output_range':[cursor,cursor+kept]});cursor+=kept
    return {'frames':frames,'chunks':chunks,'kept_latents':cursor,'samples_per_channel':cursor*512,'native_rate':44100,'nominal_seconds':frames/25,'native_seconds':cursor*512/44100,'default30step_CFG2_forward_calls':len(chunks)*60}
def flow_grid(steps):
    require(integer(steps,1,1000),'Steps must be integer1..1000')
    return [Fraction(i,steps) for i in range(steps+1)]
def ar_counts(limit,stop_iteration=None):
    require(integer(limit,1,9000) and (stop_iteration is None or integer(stop_iteration,0,limit)),'InvalidAR stop/limit')
    emitted=limit if stop_iteration is None else max(0,stop_iteration-1)
    accepted=limit+1 if stop_iteration is None else stop_iteration
    return {'emitted':emitted,'global_backbone_calls':limit+1 if stop_iteration is None else stop_iteration+1,'local_forward_calls':7*accepted,'zero_frame_error':emitted==0}
def normalize_lyrics(text):
    require(type(text) is str and text.strip(),'Lyrics must be nonempty text')
    output=[]
    for line in text.split('\n'):
        rest=line.lstrip(' \t');tags=[]
        while rest.startswith('['):
            close=rest.find(']')
            if close<=1:break
            tags.append(rest[:close+1]);rest=rest[close+1:].lstrip(' \t')
        # Supported teaching subset separates consecutive tags; original backend keeps some adjacent forms together.
        output.extend(tags or [line])
    return '[start]\n'+re.sub(r'\[([^\]]+)\]',lambda m:'['+m.group(1).lower()+']','\n'.join(output))
