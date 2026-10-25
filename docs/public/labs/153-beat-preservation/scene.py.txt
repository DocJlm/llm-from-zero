"""Original deterministic pixel and signal renderer; never a model-quality result."""
import io,wave,itertools
import numpy as np
from PIL import Image
from protocol import *

STRENGTHS=((.12,.16,.20),(.20,.12,.16));BACKGROUNDS=(.04,.08)
def all_worlds(plan):
    rows=[]
    for t,events in enumerate(plan['templates']):
        split=next(k for k,v in plan['split_templates'].items() if t in v)
        for c,classes in enumerate(itertools.permutations(range(3))):
            for s,amps in enumerate(STRENGTHS):
                for b,bg in enumerate(BACKGROUNDS):
                    wid=(((t*6+c)*2+s)*2+b)
                    rows.append({'world_id':wid,'template_id':t,'permutation_id':c,'strength_id':s,'background_id':b,'split':split,'video_event_frames':list(events),'control_starts':[(2*j*50+12)//24 for j in events],'classes':list(classes),'amplitudes':list(amps),'background':bg})
    return rows
def pixel_frame(y):
    a=np.full((24,24),250,dtype=np.uint8);a[22,:]=144
    yy,xx=np.ogrid[:24,:24];a[(xx-12)**2+(yy-y)**2<=4]=48;return a
def png_bytes(a):
    buf=io.BytesIO();Image.fromarray(a).save(buf,format='PNG',compress_level=9);return buf.getvalue()
def frame_y(frame,events):
    if frame in events:return 20
    if any(abs(frame-j)==1 for j in events):return 12
    return 4
def base_controls(world):
    a=np.zeros((200,4),dtype=np.float32);a[:,3]=world['background']
    for k,c,amp in zip(world['control_starts'],world['classes'],world['amplitudes']):a[k:k+4,c]=amp*np.array([1,.6,.3,.1],dtype=np.float32)
    return a
def edit_controls(source,world,variant):
    integer(variant,0,7,'variant');out=source.copy()
    if variant==7:out[:,3]=0
    elif variant:
        event=(variant-1)//2;k=world['control_starts'][event];c=world['classes'][event]
        out[k:k+4,c]*=.5 if variant%2 else 0
    return out
def render_wav(controls,project=False):
    a=np.asarray(controls,dtype=np.float64)
    if a.shape!=(200,4) or not np.isfinite(a).all():raise ProtocolError('renderer controls')
    clipped=np.clip(a,0,np.array([.25,.25,.25,.1])) if project else a
    if (clipped<0).any() or (clipped>np.array([.25,.25,.25,.1])+1e-8).any():raise ProtocolError('renderer amplitude bounds')
    basis=np.sin(2*np.pi*np.array(FREQS)[:,None]*np.arange(160)[None,:]/8000)
    samples=(clipped@basis).reshape(-1)
    if np.max(np.abs(samples))>1:raise ProtocolError('renderer clipping')
    raw=np.rint(samples*32767).astype('<i2').tobytes();buf=io.BytesIO()
    with wave.open(buf,'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000);f.writeframes(raw)
    return buf.getvalue(),{'projection_fraction':float(np.mean(a!=clipped)),'peak_before_pcm':float(np.max(np.abs(samples)))}
def task_for(world,variant):
    wid=world['world_id'];tid=wid*8+variant
    if variant==0:
        tokens=['G']+[f'T{c}_A{round(a*100)}' for c,a in zip(world['classes'],world['amplitudes'])]+[f'BG{round(world["background"]*100):02d}','PAD','PAD'];family='G';action='generate';event=None
        text='在三次触线时依次发出'+'、'.join(f'{FREQS[c]}Hz短音，幅度系数{a:.2f}' for c,a in zip(world['classes'],world['amplitudes']))+f'；100Hz背景系数{world["background"]:.2f}。'
    else:
        family='E';event=None if variant==7 else (variant-1)//2;action='bg_mute' if variant==7 else ('half' if variant%2 else 'mute')
        tokens=['E','PAD','PAD','PAD','PAD','PAD' if event is None else f'N{event+1}',{'half':'HALF','mute':'MUTE','bg_mute':'BG_MUTE'}[action]]
        text='只去掉低频背景，保留三次短音。' if event is None else f'只把第{event+1}次短音'+('的幅度减半' if action=='half' else '去掉')+'，其余保持。'
    validate_tokens(tokens)
    return {'task_id':tid,'world_id':wid,'variant':variant,'split':world['split'],'family':family,'action':action,'event':event,'tokens':tokens,'instruction':text,'seconds':4}
