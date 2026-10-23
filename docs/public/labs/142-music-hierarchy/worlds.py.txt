"""Original symbolic motifs and eight continuous control features; no recorded music."""
from fractions import Fraction
import itertools,hashlib,math
from common import encoded,digest,require,integer

MOTIFS=((60,62,65,64),(60,64,62,67),(62,65,64,60),(64,60,67,62))
TEMPOS=(90,120,150)
TIMBRES=((.12,.04,.02),(.35,.12,.05),(.05,.22,.08),(.20,.05,.18))
FEATURES=('midi_div96','envelope','harmonic2','harmonic3','harmonic4','right_pan','percussion','section_B')
PARAMS=list(itertools.product(range(4),range(3),range(2),range(4),range(2)))
ORDER=sorted(range(192),key=lambda i:hashlib.sha256(f'Lab142/music-world-v1/{i}'.encode()).hexdigest())
SPLITS={i:('train' if k<128 else 'dev' if k<160 else 'test') for k,i in enumerate(ORDER)}
def pair(x):return [x.numerator,x.denominator]
def nearest_integer(x):return (2*x.numerator+x.denominator)//(2*x.denominator)
def world(index):
    require(integer(index,0,191),'Invalid world index')
    motif,tempo,form,timbre,pan=PARAMS[index];bpm=TEMPOS[tempo];beat=Fraction(60,bpm);sections='AB' if form==0 else 'ABA';duration=len(sections)*8*beat
    events=[]
    for b in range(8*len(sections)):
        section=sections[b//8];midi=MOTIFS[motif][b%4]+(5 if section=='B' else 0)
        events.append({'beat':b,'section':section,'midi':midi,'time':pair(b*beat),'sample_8k':nearest_integer(b*beat*8000)})
    frames=math.ceil(duration*25);features=[]
    for t in range(frames):
        seconds=min(Fraction(2*t+1,50),duration-Fraction(1,8000));beat_pos=seconds/beat;b=min(int(beat_pos),len(events)-1);phase=float(beat_pos-b);section=events[b]['section'];h=TIMBRES[timbre]
        envelope=.55*min(1.,phase/.12)*min(1.,(1-phase)/.25)
        right=.25+.5*pan
        if section=='B':right=1-right
        features.append([round(v,8) for v in [events[b]['midi']/96,envelope,*h,right,.2*math.exp(-24*phase),float(section=='B')]])
    tokens=[motif,8+tempo,16+form,24+timbre,32+pan]
    payload={'index':index,'motif':motif,'bpm':bpm,'form':sections,'timbre':timbre,'pan':pan,'condition_tokens':tokens,'duration':pair(duration),'sampling_rate':8000,'num_samples':nearest_integer(duration*8000),'feature_rate':25,'feature_names':list(FEATURES),'events':events,'features':features}
    return {'id':f'W{index:04}','split':SPLITS[index],'content_sha256':digest(payload),**payload}
def requests(w):
    values=f"动机{w['motif']}；{w['bpm']}BPM；{w['form']}；音色{w['timbre']}；声道安排{w['pan']}"
    return [{'id':w['id']+'/'+mode,'world_id':w['id'],'split':w['split'],'mode':mode,'condition_tokens':w['condition_tokens'],'world_sha256':w['content_sha256'],'description':values if mode=='brief' else '\n'.join('字段：'+s for s in values.split('；'))} for mode in ['brief','structured']]
def validate_dataset(ws,rs):
    require(type(ws) is list and len(ws)==192 and type(rs) is list and len(rs)==384,'Expected192worlds and384paired requests')
    for i,w in enumerate(ws):
        require(type(w) is dict and encoded(w)==encoded(world(i)),'World differs from registered identity/generator/split')
        require(all(len(v)==8 and all(type(x) in [int,float] and math.isfinite(x) for x in v) for v in w['features']),'Invalid feature shape/value')
        require(all(a['sample_8k']<b['sample_8k'] for a,b in zip(w['events'],w['events'][1:])),'Beat sample positions must increase')
        require(max(e['sample_8k'] for e in w['events'])<w['num_samples'],'Event outside waveform')
    expected=[r for w in ws for r in requests(w)]
    require(encoded(rs)==encoded(expected),'Request identity/order/condition/hash/split mismatch')
    return {'worlds':192,'requests':384,'world_splits':{'train':128,'dev':32,'test':32},'features':8,'frame_range':[min(len(w['features']) for w in ws),max(len(w['features']) for w in ws)],'paired_format_same_numeric_input':True,'format_OOD':False}
def dataset_id(ws,rs):return digest({'worlds':ws,'requests':rs})
