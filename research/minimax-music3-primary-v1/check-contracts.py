"""Isolate reviewed upstream arithmetic and control flow; all learned models are explicit stubs."""
from pathlib import Path
from types import SimpleNamespace as NS
from fractions import Fraction
import ast,hashlib,json,math,re,struct
import numpy as np
import torch
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-music3-primary-v1'
torch.set_num_threads(1)
records=[];selected=[]
def check(name,ok,**evidence):
    assert bool(ok),(name,evidence)
    records.append({'case':name,'passed':True,**evidence})
class Plumbing:
    def get_block_state(self,state):return state
    def set_block_state(self,state,block):assert state is block
def load(rel,names,namespace):
    p=C/rel;tree=ast.parse(p.read_text(encoding='utf8'));body=[]
    for n in tree.body:
        if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names:
            body.append(n);selected.append({'path':p.relative_to(R).as_posix(),'name':n.name,'lines':[n.lineno,n.end_lineno],'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for target in n.targets for t in ast.walk(target)):body.append(n)
    assert len(body)==len(names),(rel,names,[getattr(n,'name','assignment') for n in body])
    code=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+body,type_ignores=[])
    exec(compile(ast.fix_missing_locations(code),str(p),'exec'),namespace)
ns={'torch':torch,'np':np,'F':F,'re':re,'math':math,'ModularPipelineBlocks':Plumbing,'_is_group_offload_enabled':lambda x:False}
constants=['_IM_START','_CAPTION_START','_LYRICS_START','_AUDIO_START','_AUDIO_END_TOKEN_ID','_AUDIO_CFG_TOKEN_ID','_AUDIO_CODE_OFFSET','_SEMANTIC_VOCAB_SIZE','_MAX_PROMPT_TOKENS','_MAX_AUDIO_FRAMES','_AR_CFG_SCALE','_AR_CFG_TOP_K','_AR_SAMPLING_TOP_K','_SPECIAL_TAG_RE','_LEADING_TAGS_RE']
# Three paired assignments provide start/end constants in one AST node each.
load('diffusers/encoders.py',constants+['_clean_caption','_normalize_lyrics','_sample_top_k','_embed_audio_frame','_generate_depth_codes','MiniMaxMusic3TokenizeStep','MiniMaxMusic3AutoregressiveStep'],ns)
for text,want in [('[Verse] 原创这一句\n继续走','[start]\n[verse]\n继续走'),('[Verse]\n原创这一句','[start]\n[verse]\n原创这一句'),('[Verse][Chorus] 丢弃\n下一句','[start]\n[verse][chorus]\n下一句'),('甲 ^ 乙','[start]\n甲\n乙'),('甲 [Bridge]\n乙','[start]\n甲\n[bridge]\n乙'),('  [Verse] x','[start]\n[verse]'),('(Verse)\n保留','[start]\n(Verse)\n保留')]:
    check('lyrics-normalization',ns['_normalize_lyrics'](text)==want,input=text,output=want)
for text,want in [('## **BPM**\n- 96\n\n*calm*','BPM\n96\ncalm'),('<|genre jazz|>','genre is jazz'),('<|solo|>','solo'),('**unclosed','**unclosed'),('a\n---\nb','a\nb')]:
    actual=ns['_clean_caption'](text);check('caption-cleaning',actual==want,input=text,output=actual)
class Tokenizer:
    def __init__(self,length):self.length=length;self.text=None
    def __call__(self,text,**kw):self.text=text;return {'input_ids':torch.arange(self.length)[None,:]}
tok=ns['MiniMaxMusic3TokenizeStep']()
for length in [5,12,5000,5001]:
    tokenizer=Tokenizer(length);s=NS(prompt='轻快钢琴',lyrics='[Verse]\n原创第一句');components=NS(tokenizer=tokenizer,_execution_device='cpu')
    try:tok(components,s)
    except ValueError:check('prompt-token-limit',length==5001,length=length,rejected=True);continue
    check('prompt-token-limit',length<=5000,length=length,rejected=False)
    check('unconditional-masking',s.text_ids.shape==(2,length) and torch.equal(s.text_ids[0,[0,-2,-1]],s.text_ids[1,[0,-2,-1]]) and (s.text_ids[1,1:-2]==151654).all(),length=length)
    check('prompt-assembly',tokenizer.text=='<|im_start|><|caption_start|>轻快钢琴<|caption_end|><|lyrics_start|>[start]\n[verse]\n原创第一句<|lyrics_end|><|im_end|><|audio_start|>')
for bad in [None,3,'','  ']:
    try:tok.check_inputs(NS(prompt=bad,lyrics='词'))
    except ValueError:check('bad-prompt-rejected',True,input=bad)
    else:raise AssertionError('invalid prompt')
for seed in range(12):
    logits=torch.arange(60,dtype=torch.float32)[None,:];a=ns['_sample_top_k'](logits,torch.Generator().manual_seed(seed));b=ns['_sample_top_k'](logits,torch.Generator().manual_seed(seed))
    check('top-k-reproducible-support',torch.equal(a,b) and 10<=a.item()<60,seed=seed,sampled=a.item())
values=torch.zeros(1,60);threshold=torch.topk(values,50).values[...,-1,None]
check('top-k-ties-not-exactly-k',(values>=threshold).sum().item()==60,threshold_survivors=60)
embed=lambda ids:torch.stack([ids.float(),ids.float()+1,ids.float()+2,ids.float()+3],dim=-1)
lm=NS(model=NS(embed_tokens=embed));depth=NS(config=NS(num_codebooks=8,audio_vocab_size=1024),audio_embeddings=embed)
for shift in range(4):
    codes=(torch.arange(16).reshape(2,8)+shift)%16;out=ns['_embed_audio_frame'](lm,depth,codes)
    expect=torch.stack([sum((embed(codes[b,j]+(151675 if j==0 else (j-1)*1024)) for j in range(8)))/math.sqrt(8) for b in range(2)])[:,None,:]
    check('frame-embedding-offsets-scale',torch.allclose(out,expect,atol=.05,rtol=0),shift=shift)
class DepthStub:
    config=NS(num_codebooks=8,audio_vocab_size=1024)
    projection=staticmethod(lambda x:x)
    audio_embeddings=staticmethod(embed)
    audio_heads=[lambda h:torch.tensor([[-100.,-100.,100.,-100.]]).repeat(h.shape[0],1)]*7
    def __init__(self):self.calls=0;self.lengths=[]
    def __call__(self,x):self.calls+=1;self.lengths.append(x.shape[1]);return x
ds=DepthStub();codes,h=ns['_generate_depth_codes'](lm,ds,torch.zeros(2,4),torch.tensor([5,5]),torch.Generator().manual_seed(9))
check('depth-seven-prefixes',ds.calls==7 and ds.lengths==list(range(2,9)) and codes.shape==(2,8) and h.shape==(1,28) and torch.equal(codes[0],codes[1]),stub_calls=ds.calls,prefix_lengths=ds.lengths)

# Execute the original AR loop with deterministic model/depth/embedding test doubles.
real_depth,real_embed=ns['_generate_depth_codes'],ns['_embed_audio_frame']
def depth_stub(language_model,rvq,last,semantic,generator):
    rvq.calls+=1;return torch.zeros(2,8,dtype=torch.long),last[:1].repeat(1,7)
ns['_generate_depth_codes']=depth_stub;ns['_embed_audio_frame']=lambda *args:torch.zeros(2,1,4)
class GlobalStub:
    config=NS(vocab_size=168059)
    def __init__(self,stop):self.model=self;self.calls=0;self.head_calls=0;self.stop=stop
    embed_tokens=staticmethod(lambda ids:torch.zeros(2,ids.shape[1],4))
    def __call__(self,**kwargs):self.calls+=1;return NS(past_key_values=self.calls,last_hidden_state=torch.full((2,1,4),float(self.calls)))
    def lm_head(self,hidden):
        idx=151670 if self.head_calls==self.stop else 151675;self.head_calls+=1
        logits=torch.full((2,self.config.vocab_size),-1000.);logits[:,idx]=1000.;return logits
ar=ns['MiniMaxMusic3AutoregressiveStep']();ar_cases=[]
for frames,stop in [(1,None),(2,None),(5,None),(5,0),(5,1),(5,2),(5,4)]:
    global_stub=GlobalStub(stop);local=NS(calls=0);s=NS(audio_duration=frames/25,text_ids=torch.tensor([[1,2,3],[1,151654,3]]),generator=torch.Generator().manual_seed(7));components=NS(frame_rate=25,language_model=global_stub,rvq_depth_decoder=local)
    expected=frames if stop is None else max(0,min(frames,stop-1));error=None
    try:ar(components,s)
    except ValueError as e:error=str(e)
    if expected==0:check('AR-zero-frame-stop',error is not None,stop=stop)
    else:check('AR-discard-bootstrap',s.frame_hiddens.shape==(1,expected,32) and torch.equal(s.frame_hiddens[0,:,0],torch.arange(2,expected+2,dtype=torch.float32)),frames=frames,stop=stop,emitted=expected)
    ar_cases.append({'limit':frames,'stop_at_iteration':stop,'emitted':expected,'stub_global_backbone_calls':global_stub.calls,'stub_head_calls':global_stub.head_calls,'stub_local_frame_calls':local.calls,'error':error})
ns['_generate_depth_codes'],ns['_embed_audio_frame']=real_depth,real_embed

load('diffusers/before_denoise.py',['_CHUNK_FRAMES','_CHUNK_HOP','MiniMaxMusic3PrepareChunksStep'],ns)
chunker=ns['MiniMaxMusic3PrepareChunksStep']();geometry=[]
for n in list(range(1,451))+[7500,9000]:
    state=NS(frame_hiddens=NS(shape=(1,n,32768)));chunker(None,state)
    expected=[0] if n<=200 else [100*i for i in range(math.ceil((n-100)/100))]
    check('chunk-starts',state.chunk_starts==expected,frames=n,chunks=len(expected))
    lengths=[max(1,int(Fraction(min(200,n-s)*441,128))) for s in expected];kept=sum(lengths)-344*(len(lengths)-1)
    if n in [1,100,199,200,201,299,300,301,450,7500,9000]:geometry.append({'frames':n,'starts':expected,'latent_lengths':lengths,'kept_latents':kept,'output_samples_per_channel':kept*512,'native_seconds':kept*512/44100,'nominal_seconds':n/25,'difference_seconds':kept*512/44100-n/25})
# Apply the actually read condition-forward method, with its learned Conv1d replaced by a documented slice.
p=C/'source/src/diffusers/models/condition_embedders/condition_embedder_minimax_music3.py';tree=ast.parse(p.read_text());cl=next(x for x in tree.body if isinstance(x,ast.ClassDef));fn=next(x for x in cl.body if isinstance(x,ast.FunctionDef) and x.name=='forward');fn.name='condition_forward';exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(p),'exec'),ns)
for frames in [1,2,5,99,100,200,201]:
    x=torch.arange(frames*32,dtype=torch.float64).reshape(1,frames,32);self=NS(config=NS(num_condition_layers=8,condition_hidden_dim=4,output_sampling_rate=44100,input_sampling_rate=24000,input_hop_length=960,output_hop_length=512),layer_weight_logits=torch.zeros(8,dtype=torch.float64),layer_scale=torch.ones(1),proj=lambda t:t[:,:2])
    y=ns['condition_forward'](self,x);length=int(Fraction(frames*441,128));expected=torch.stack([sum(x[0,t,j*4:j*4+2] for j in range(8))/8 for t in range(frames)])
    ids=[min(frames-1,int(Fraction(i*frames,length))) for i in range(length)]
    check('condition-mix-nearest',torch.equal(y[0],expected[ids]),frames=frames,length=length,projection='slice substitute,not learned convolution')
load('diffusers/denoise.py',['_OVERLAP_LATENT_LENGTH','MiniMaxMusic3ChunkConditionStep','MiniMaxMusic3ChunkUpdateStep'],ns)
for length in [100,172,200,344,345,689]:
    values=torch.arange(length,dtype=torch.float32).reshape(1,1,length);s=NS(latents=values.clone(),condition=values.transpose(1,2).repeat(1,1,2),overlap=0,previous_latent=None,latent_chunks=[]);ns['MiniMaxMusic3ChunkUpdateStep']()(None,s,0)
    a=max(0,length-344);b=max(a,length-172);check('carry-is-middle-of-overlap',torch.equal(s.previous_latent,values[...,a:b]),length=length,start=a,end=b)
    if s.previous_latent.numel():
        prev=s.previous_latent.clone();s.latents=torch.full((1,1,length),-1.);s.overlap=prev.shape[-1];ns['MiniMaxMusic3ChunkUpdateStep']()(None,s,1);check('overlap-restored',torch.equal(s.latents[...,:s.overlap],prev),length=length)
load('diffusers/decoders.py',['_CROP_LEFT_LATENT','_CROP_RIGHT_LATENT','MiniMaxMusic3VocoderDecodeStep'],ns)
for n in [1,199,200,201,300,7500,9000]:
    starts=[0] if n<=200 else list(range(0,n-100,100));lengths=[int(Fraction(min(200,n-s)*441,128)) for s in starts]
    s=NS(latent_chunks=[torch.zeros(1,2,l) for l in lengths],output_type='pt')
    class VocoderStub:
        dtype=torch.float32
        def __call__(self,x):return torch.ones(1,2,x.shape[-1]*2)*2
    ns['MiniMaxMusic3VocoderDecodeStep']()(NS(latent_hop_length=2,vocoder=VocoderStub()),s)
    check('decoded-crop-stitch-clamp',s.audios.shape[-1]==2*(sum(lengths)-344*(len(lengths)-1)) and (s.audios==1).all(),frames=n,stub_hop=2,synthetic_sample_count=s.audios.shape[-1])

# Only the chosen deterministic scheduler path is executed; unused variants stay unread/unexecuted.
p=C/'source/src/diffusers/schedulers/scheduling_flow_match_euler_discrete.py';tree=ast.parse(p.read_text());cl=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='FlowMatchEulerDiscreteScheduler');keep=['__init__','shift','step_index','begin_index','set_begin_index','set_timesteps','index_for_timestep','_init_step_index','step'];cl.bases=[];cl.decorator_list=[];cl.body=[n for n in cl.body if isinstance(n,ast.FunctionDef) and n.name in keep]
for n in cl.body:n.decorator_list=[d for d in n.decorator_list if isinstance(d,ast.Name) and d.id=='property']
mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),cl],type_ignores=[]);exec(compile(ast.fix_missing_locations(mod),str(p),'exec'),ns)
cfg=json.loads((C/'hf/scheduler/scheduler_config.json').read_bytes());scheduler=ns['FlowMatchEulerDiscreteScheduler'].__new__(ns['FlowMatchEulerDiscreteScheduler']);scheduler.config=NS(**cfg);scheduler.__init__(num_train_timesteps=1,invert_sigmas=True)
for steps in [1,2,3,5,20,30,50]:
    scheduler.set_timesteps(sigmas=np.linspace(1,1/steps,steps),device='cpu');expected=torch.arange(steps+1,dtype=torch.float32)/steps;check('inverted-progress-grid',torch.allclose(scheduler.sigmas,expected,atol=6e-8,rtol=0) and len(scheduler.timesteps)==steps,steps=steps)
    x=torch.tensor([-2.]);v=torch.tensor([5.])
    for t in scheduler.timesteps:x=scheduler.step(v,t,x,return_dict=False)[0]
    check('positive-flow-constant-velocity',torch.allclose(x,torch.tensor([3.]),atol=2e-6,rtol=0),steps=steps,output=x.item())
try:scheduler.step(torch.tensor([1.]),0,torch.tensor([1.]))
except ValueError:check('integer-step-index-rejected',True)
else:raise AssertionError('integerstep')
guide_ns=dict(ns,BaseGuidance=object,register_to_config=lambda f:f,GuiderOutput=lambda **kw:NS(**kw))
load('source/src/diffusers/guiders/classifier_free_guidance.py',['ClassifierFreeGuidance'],guide_ns)
g=guide_ns['ClassifierFreeGuidance'].__new__(guide_ns['ClassifierFreeGuidance']);g._enabled=True;g._num_inference_steps=30;g._start=0.;g._stop=1.;g.guidance_scale=1.7;g.guidance_rescale=0.;g.use_original_formulation=False;g._prepare_batch=lambda data,i,key:NS(**{k:v[i] for k,v in data.items()})
for step in range(30):
    g._step=step;batches=g.prepare_inputs({'condition':(torch.tensor([3.]),torch.tensor([0.]))});out=g.forward(torch.tensor([3.]),torch.tensor([1.]));check('CFG-two-branches',len(batches)==2 and abs(out.pred.item()-4.4)<1e-6,step=step)
g.guidance_scale=1.;check('CFG-one-branch-at-one',g.num_conditions==1)

header=(C/'reference-wave-header.bin').read_bytes();assert header[:4]==b'RIFF' and header[8:12]==b'WAVE';pos=12;fmt=None;declared_data=None
while pos+8<=len(header):
    tag,size=struct.unpack_from('<4sI',header,pos);start=pos+8
    if tag==b'fmt ':fmt=struct.unpack_from('<HHIIHH',header,start)
    if tag==b'data':declared_data=size;break
    pos=start+size+(size%2)
check('reference-audio-header',fmt is not None and fmt[1]==2 and fmt[2]==32000 and fmt[5]==16,format_fields=list(fmt),declared_data_bytes=declared_data,not_listened=True,header_only=True)
report={'passed':True,'checks':len(records),'records':records,'source_functions':selected,'AR_control_flow':ar_cases,'chunk_geometry':geometry,'reference_audio_header':{'format_fields':list(fmt),'declared_data_bytes':declared_data,'complete_file_downloaded':False,'actually_listened':False},'scope':'AST-selected reviewed code with framework plumbing,character-count tokenizer,all model/depth/projection/vocoder calls explicitly replaced;native Torch scalar/tensor/RNG/scheduler math only;not complete Diffusers/model inference','new_neural_model_forwards':0,'new_backwards':0,'new_optimizer_updates':0,'new_real_tokenizer_calls':0,'new_music_generation':0,'GPU_calls':0}
(D/'contract-checks-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'checks':len(records),'chunk_geometry':geometry[-3:],'neural_model_calls':0}))
