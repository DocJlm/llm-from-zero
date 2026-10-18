"""Original bounded media identity and locator layer. No semantic or model verdicts."""
from __future__ import annotations
from fractions import Fraction
from pathlib import Path
import hashlib,io,json,math,re,wave
from PIL import Image

MAX_BYTES=20*1024*1024

class EvidenceError(ValueError):
    def __init__(self,code):self.code=code;super().__init__(code)

def need(value,code):
    if not value:raise EvidenceError(code)

def sha(data):return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def exact_keys(value,keys):
    need(type(value) is dict and set(value)==set(keys),'invalid_fields')

def local_file(root,name):
    need(type(name) is str and name and '\\' not in name and ':' not in name,'invalid_path')
    rel=Path(name)
    need(not rel.is_absolute() and '..' not in rel.parts,'invalid_path')
    path=(Path(root)/rel).resolve()
    need(path.is_relative_to(Path(root).resolve()),'invalid_path')
    need(path.is_file(),'missing_file')
    return path

def bounded_bytes(path):
    with Path(path).open('rb') as f:data=f.read(MAX_BYTES+1)
    need(len(data)<=MAX_BYTES,'file_too_large')
    return data

def inspect_bytes(data,kind):
    """Decode the very bytes being hashed, not a second path read."""
    need(len(data)<=MAX_BYTES,'file_too_large')
    if kind=='image':
        try:
            with Image.open(io.BytesIO(data)) as im:
                need(im.format=='PNG' and im.mode=='RGB' and im.n_frames==1,'unsupported_image')
                need(0<im.width*im.height<=4_000_000,'image_too_large')
                need(im.getexif().get(274,1)==1,'unsupported_orientation')
                im.load();payload=im.tobytes()
                meta={'kind':'image','width':im.width,'height':im.height,'mode':'RGB'}
        except (OSError,SyntaxError,ValueError) as exc:
            if isinstance(exc,EvidenceError):raise
            raise EvidenceError('invalid_image') from exc
    elif kind=='audio':
        try:
            with wave.open(io.BytesIO(data),'rb') as wav:
                need(wav.getcomptype()=='NONE' and wav.getnchannels()==1 and wav.getsampwidth()==2,'unsupported_audio')
                rate,n=wav.getframerate(),wav.getnframes()
                need(0<rate<=192000 and 0<n<=480000,'audio_too_large')
                payload=wav.readframes(n)
                need(len(payload)==n*2,'truncated_audio')
                meta={'kind':'audio','rate_hz':rate,'frames':n,'channels':1,'sample_width_bytes':2,'encoding':'PCM16LE'}
        except (wave.Error,EOFError) as exc:raise EvidenceError('invalid_audio') from exc
    else:raise EvidenceError('unknown_kind')
    decoded={**meta,'payload_bytes':len(payload),'payload_sha256':sha(payload)}
    return {'bytes':len(data),'sha256':sha(data),'decoded':decoded,'decoded_identity_sha256':sha(canonical(decoded))},payload

def inspect_file(root,path,kind):return inspect_bytes(bounded_bytes(local_file(root,path)),kind)[0]

def ints(values,n):return type(values) is list and len(values)==n and all(type(x) is int for x in values)

def image_location(view,selector):
    exact_keys(selector,{'kind','units','box'})
    need(selector['kind']=='image' and selector['units'] in ('pixel','per1000'),'invalid_selector_kind')
    box=selector['box'];need(ints(box,4),'invalid_image_box')
    width,height=view['identity']['decoded']['width'],view['identity']['decoded']['height']
    units=selector['units'];xmax,ymax=(width,height) if units=='pixel' else (1000,1000)
    need(0<=box[0]<box[2]<=xmax and 0<=box[1]<box[3]<=ymax,'invalid_image_box')
    coords=[Fraction(v) if units=='pixel' else Fraction(v*(width if i%2==0 else height),1000) for i,v in enumerate(box)]
    step=view['transform'];crop=step['crop'];rw,rh=step['resize'];pl,pt,pr,pb=step['pad']
    need(pl<=coords[0]<coords[2]<=pl+rw and pt<=coords[1]<coords[3]<=pt+rh,'padding_selected')
    mapped=[(v-(pl if i%2==0 else pt))*Fraction(crop[2]-crop[0] if i%2==0 else crop[3]-crop[1],rw if i%2==0 else rh)+(crop[0] if i%2==0 else crop[1]) for i,v in enumerate(coords)]
    return {'source_box_fraction':[str(x) for x in mapped],
            'source_pixel_cover':[math.floor(mapped[0]),math.floor(mapped[1]),math.ceil(mapped[2]),math.ceil(mapped[3])],
            'view_box_fraction':[str(x) for x in coords],
            'meaning':'inverse continuous edge geometry; not recovery of lost pixels or model attention'}

def decimal(value):
    need(type(value) is str and len(value)<=32 and re.fullmatch(r'(0|[1-9][0-9]*)(\.[0-9]+)?',value),'invalid_time')
    return Fraction(value)

def audio_location(view,selector):
    exact_keys(selector,{'kind','units','interval'})
    need(selector['kind']=='audio' and selector['units'] in ('sample_frame','second'),'invalid_selector_kind')
    interval=selector['interval'];meta=view['identity']['decoded'];rate,n=meta['rate_hz'],meta['frames']
    need(type(interval) is list and len(interval)==2,'invalid_time')
    if selector['units']=='sample_frame':
        need(ints(interval,2),'invalid_time')
        a,b=interval;times=[Fraction(a,rate),Fraction(b,rate)]
    else:
        times=[decimal(x) for x in interval]
        a,b=[math.ceil(t*rate) for t in times]
    need(0<=times[0]<times[1]<=Fraction(n,rate),'invalid_time')
    need(0<=a<b<=n,'empty_sample_selection')
    offset=view['transform']['start_frame']
    return {'source_sample_frames':[offset+a,offset+b],'view_sample_frames':[a,b],
            'requested_view_seconds_fraction':[str(t) for t in times],
            'source_sample_seconds_fraction':[str(Fraction(offset+x,rate)) for x in (a,b)],
            'meaning':'sample timestamps within a half-open interval; not an ASR or playback accuracy claim'}

class Bundle:
    """Caller-supplied current/allowed snapshots are trusted control inputs, not candidate fields."""
    def __init__(self,root,expected_catalog_sha256,allowed_assets,current_heads):
        self.root=Path(root).resolve()
        data=bounded_bytes(local_file(self.root,'catalog.json'))
        need(sha(data)==expected_catalog_sha256,'catalog_changed')
        self.catalog=json.loads(data)
        need(self.catalog['schema']=='lab114.bundle.v1','unknown_schema')
        self.assets={a['asset_id']:a for a in self.catalog['assets']}
        self.views={v['view_id']:v for v in self.catalog['views']}
        need(len(self.assets)==len(self.catalog['assets']) and len(self.views)==len(self.catalog['views']),'duplicate_id')
        self.allowed=frozenset(allowed_assets);self.heads=dict(current_heads)

    def resolve(self,candidate,*,read_historical=False):
        exact_keys(candidate,{'view_id','expected_source_sha256','selector'})
        need(type(candidate['view_id']) is str and candidate['view_id'] in self.views,'unknown_view')
        view=self.views[candidate['view_id']];source=self.assets[view['source_id']]
        need(source['asset_id'] in self.allowed,'source_forbidden')
        need(candidate['expected_source_sha256']==source['identity']['sha256']==view['source_sha256'],'source_binding')
        visibility='current' if self.heads.get(source['asset_id'])==source['identity']['sha256'] else 'historical'
        need(visibility=='current' or read_historical is True,'source_stale')
        need(inspect_file(self.root,source['path'],source['kind'])==source['identity'],'source_changed')
        need(inspect_file(self.root,view['path'],source['kind'])==view['identity'],'view_changed')
        kind=candidate['selector'].get('kind') if type(candidate['selector']) is dict else None
        need(kind==source['kind'],'invalid_selector_kind')
        location=(image_location if kind=='image' else audio_location)(view,candidate['selector'])
        return {'locator_status':'valid','semantic_support':'unreviewed','visibility':visibility,
                'view_id':view['view_id'],'source_id':source['asset_id'],'source_sha256':source['identity']['sha256'],
                'view_sha256':view['identity']['sha256'],'source_decoded_identity_sha256':source['identity']['decoded_identity_sha256'],
                **location}
