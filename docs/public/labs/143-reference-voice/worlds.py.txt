"""Original artificial sound controls; no recorded voices or natural-language phonemes."""
import random,math,functools
from common import encoded,digest,require,integer,read_lines,load,file_sha
from pathlib import Path

FEATURES=['symbol_bit0','symbol_bit1','symbol_bit2','symbol_curve','envelope','log2_f0_over220','harmonic_ratio','rhythm_position']
def sequences():
    rng=random.Random(143);out=[]
    while len(out)<34:
        s=[rng.randrange(8) for _ in range(12)]
        if s not in out:out.append(s)
    return out
SEQUENCES=sequences()
def split(voice,content):
    if voice<12 and content<24:return 'train'
    if 12<=voice<14 and content<28:return 'dev'
    if voice>=14:return 'unseen_voice_test'
    if voice<12 and content>=28:return 'seen_voice_new_content_test'
    return 'reserved'
def tone(voice):
    return {'base_hz':140+12*voice,'h2':.08+.04*(voice%4),'h3':.03+.025*(voice//4),'h4':.015+.01*((3*voice)%5),'decay':.65+.08*(voice%3)}
def material(index,reference=False):
    require(integer(index,0,63 if reference else 1023),'Invalid material ID')
    if reference:voice,k=divmod(index,4);sequence=32+k//2;pace=k%2
    else:voice,k=divmod(index,64);sequence,pace=divmod(k,2)
    symbols=SEQUENCES[sequence];per_symbol=[3,5][pace];t= tone(voice);features=[]
    for s in symbols:
        for j in range(per_symbol):
            phase=(j+.5)/per_symbol;env=.45*math.sin(math.pi*phase)**t['decay'];f0=t['base_hz']*2**((s-3.5)/24)
            v=[2*((s>>k)&1)-1 for k in range(3)]+[math.cos(math.pi*s/4),env,math.log2(f0/220),t['h2']+t['h3']+t['h4'],2*phase-1]
            features.append([round(x,9) for x in v])
    payload={'index':index,'role':'reference' if reference else 'target','voice':voice,'sequence':sequence,'pace':pace,'symbols':symbols,'tone':t,'frames_per_symbol':per_symbol,'feature_rate':25,'feature_names':FEATURES,'features':features,'sample_rate':8000,'num_samples':len(features)*320}
    return {'id':f'R{index:04}' if reference else f'W{index:04}','split':'reference_pool' if reference else split(voice,sequence),'content_sha256':digest(payload),**payload}
def request(w,refs):
    j=w['voice']*4+(w['sequence']+w['pace'])%4;r=refs[j]
    return {'id':'Q'+w['id'][1:],'target_id':w['id'],'target_sha256':w['content_sha256'],'reference_id':r['id'],'reference_sha256':r['content_sha256'],'split':w['split'],'voice':w['voice'],'symbols':w['symbols'],'pace':w['pace']}
def registered():
    targets=[material(i) for i in range(1024)];refs=[material(i,True) for i in range(64)];requests=[request(w,refs) for w in targets];return targets,refs,requests
@functools.lru_cache(None)
def expected_bytes():return tuple(tuple(encoded(x) for x in rows) for rows in registered())
def validate(targets,refs,requests):
    for rows,n,expected in zip([targets,refs,requests],[1024,64,1024],expected_bytes()):
        require(type(rows) is list and len(rows)==n,'Wrong registered row count')
        for row,wanted in zip(rows,expected):require(type(row) is dict and encoded(row)==wanted,'Row differs from registered role/identity/split/content/reference')
    return {'targets':1024,'references':64,'requests':1024,'train':576,'dev':112,'unseen_voice_test':128,'seen_voice_new_content_test':96,'reserved':112,'frames':[36,60],'original_program_controls_not_speech':True}
def identity(targets,refs,requests):return digest({'targets':targets,'references':refs,'requests':requests})
def read_bundle(path):
    p=Path(path);names=['targets.jsonl','references.jsonl','requests.jsonl'];rows=[read_lines(p/n) for n in names];validate(*rows);data_id=identity(*rows);meta=load(p/'manifest.json');require(meta['data_id']==data_id and meta['files']=={n:file_sha(p/n) for n in names},'Manifest/data identity mismatch')
    refs={x['id']:x for x in rows[1]};examples=[{**w,'reference':refs[q['reference_id']]} for w,q in zip(rows[0],rows[2])];return examples,rows[1],data_id
def crop(e,frames=None):
    require(frames is None or integer(frames,1,60),'Invalid frame cap');return {**e,'features':e['features'] if frames is None else e['features'][:frames]}
