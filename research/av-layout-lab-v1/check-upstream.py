"""Read-source checks of Ref2VA metadata/layout; no neural model or network calls."""
from pathlib import Path
import ast,copy,dataclasses,hashlib,itertools,json,logging,math,sys,types
import numpy as np
import torch
from PIL import Image
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-h3-primary-v1/diffusers/src/diffusers/modular_pipelines/minimax_h3'
sys.path.insert(0,str(R/'labs/141-av-layout'))
from reference import packed_layout,row_timesteps,frame_resample_indices
assert not (D/'upstream-check.json').exists();torch.set_num_threads(1)
module=types.ModuleType('h3_reviewed_layout');sys.modules[module.__name__]=module
env=module.__dict__;env.update(torch=torch,np=np,math=math,Image=Image,dataclass=dataclasses.dataclass,logger=logging.getLogger('h3_ref2va_check'),MINIMAX_H3_FPS=24,MINIMAX_H3_AUDIO_LATENTS_PER_SECOND=40,MINIMAX_H3_MIN_ASPECT_RATIO=.25,MINIMAX_H3_MAX_ASPECT_RATIO=4,_ROPE_FRAME_RESCALE=5/3,_ROPE_FRAMES_PER_LATENT=(1,4,4,4,4),_ROPE_SPATIAL_SCALE=32)
used=[]
def install(path,names,methods=None):
    p=path if isinstance(path,Path) else C/path;tree=ast.parse(p.read_text(encoding='utf8'));nodes=[]
    for obj in tree.body:
        if getattr(obj,'name',None) not in names:continue
        obj=copy.deepcopy(obj);used.append({'path':p.relative_to(R).as_posix(),'name':obj.name,'lines':[obj.lineno,obj.end_lineno],'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        if isinstance(obj,ast.ClassDef):
            if obj.name not in ['MiniMaxH3Reference','MiniMaxH3ImageReference','MiniMaxH3VideoReference','MiniMaxH3AudioReference']:obj.bases=[]
            if methods is not None:obj.body=[x for x in obj.body if isinstance(x,ast.FunctionDef) and x.name in methods]
        nodes.append(obj)
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),str(p),'exec'),env)
install('modular_pipeline.py',['resolve_canvas_size','align_num_frames','video_latent_num_frames','audio_latent_num_frames'])
install(R/'.references/av-layout-lab-v1/references.py',['MiniMaxH3Reference','MiniMaxH3ImageReference','MiniMaxH3VideoReference','MiniMaxH3AudioReference'])
install('before_denoise.py',['_spatial_position_grid','_temporal_position_grid','_frame_position_grid','_fill_audio_positions'])
install('before_denoise.py',['MiniMaxH3Ref2VAPrepareLayoutStep'],['build_ref2va_packed_sequence'])
install('before_denoise.py',['MiniMaxH3SetTimestepsStep'],['build_row_timesteps'])
install('before_encoder.py',['MiniMaxH3Ref2VASetupStep'],['__init__','_normalize_video_condition','_normalize_audio_condition','__call__'])
install('before_encoder.py',['MiniMaxH3ResizeStep'],['__call__'])
install('encoders.py',['MiniMaxH3Ref2VATextEncoderStep'],['_sample_video_condition_frames','_build_presentation'])
Shape=env['MiniMaxH3Ref2VAPrepareLayoutStep'];Clock=env['MiniMaxH3SetTimestepsStep'];Setup=env['MiniMaxH3Ref2VASetupStep'];Encoder=env['MiniMaxH3Ref2VATextEncoderStep'];Resize=env['MiniMaxH3ResizeStep']
checks=[]
def ok(name,**data):checks.append({'name':name,'passed':True,**data})
def reject(name,fn):
    try:fn()
    except ValueError as e:ok(name,rejected=True,error=str(e));return
    raise AssertionError('Unexpected accept: '+name)
for audio in [0,4]:
    specs=[{'id':'I','kind':'image','video_shape':[1,4,6],'audio_latents':0},{'id':'V','kind':'video','video_shape':[3,2,4],'audio_latents':audio},{'id':'A','kind':'audio','video_shape':None,'audio_latents':3}]
    for order in itertools.permutations(specs):
        for target,na in itertools.product([(2,4,4),(7,4,6)],[3,5]):
            expected=packed_layout([1,0,0,1],list(order),target,na)
            refs=[types.SimpleNamespace(kind=x['kind'],has_audio=x['audio_latents']>0) for x in order]
            vl=[torch.zeros(1,24,*x['video_shape']) for x in order if x['kind']!='audio'];al=[torch.zeros(2*x['audio_latents'],32) for x in order if x['audio_latents']]
            pos,tags,vi,ai,ti,nv,nar=Shape.build_ref2va_packed_sequence(torch.tensor([1,0,0,1]),refs,vl,al,*target,na,(1,2,2),2,2,0)
            assert torch.allclose(pos,torch.tensor([x['position'] for x in expected['rows']],dtype=torch.float64),atol=1e-12,rtol=0)
            assert tags.tolist()==[x['tag'] for x in expected['rows']] and vi.tolist()==expected['indices']['video'] and ai.tolist()==expected['indices']['audio'] and ti.tolist()==expected['indices']['text']
            assert nv==expected['condition_video_rows'] and nar==expected['condition_audio_rows'];ok('layout',order=[x['id'] for x in order],video_soundtrack=bool(audio),target=target,audio_per_channel=na,rows=len(tags))
            for vt,at in [(0.,0.),(.5,.8),(.9995,.9)]:
                unique,inverse=Clock.build_row_timesteps(vi,ai,nv,nar,len(ti),vt,at,max(vt,.999),1.)
                oracle=row_timesteps(expected,vt,at);assert unique.tolist()==oracle['unique'] and inverse.tolist()==oracle['inverse'];ok('row-timesteps',video_t=vt,audio_t=at)
for fps,n in itertools.product([12,24,30,48],[13,24,49]):
    pixels=np.broadcast_to(np.arange(n,dtype=np.uint8)[:,None,None,None],(n,32,32,3)).copy()
    out=Setup._normalize_video_condition(pixels,fps,20,32,32,32*32,24)
    expected=frame_resample_indices(n,fps)[:20];assert out[:,0,0,0].tolist()==expected;ok('reference-frame-rate',fps=fps,frames=n,result_frames=len(out))
    out2=Setup._normalize_video_condition(torch.from_numpy(pixels).permute(0,3,1,2),fps,20,32,32,32*32,24);assert np.array_equal(out,out2);ok('tensor-layout',fps=fps,frames=n)
for channels in [1,2]:
    waveform=torch.arange(channels*64,dtype=torch.float64).reshape(channels,64)
    out=Setup._normalize_audio_condition(waveform,32000,32000,32/32000)
    assert torch.equal(out,waveform.float()[:,:32].expand(2,-1));ok('same-rate-audio-crop-upmix',channels=channels,samples=out.shape[1])
sampled,times=Encoder._sample_video_condition_frames(np.broadcast_to(np.arange(49)[:,None,None,None],(49,1,1,3)),24.,2.,2)
assert [int(x[0,0,0]) for x in sampled]==[0,12,24,36,48] and times==[.25,1.25,2.];ok('conditioner-sampling',indices=[0,12,24,36,48],block_times=times,formatted=[f'{x:.1f}' for x in times])
reject('too-short-for-conditioner',lambda:Encoder._sample_video_condition_frames(np.zeros((12,1,1,3)),24.,2.,2))
class CharTokenizer:
    def __call__(self,value,add_special_tokens=False):assert not add_special_tokens;return {'input_ids':[ord(c) for c in value]}
    def convert_tokens_to_ids(self,value):return {'<|vision_start|>':-1,'<|vision_end|>':-2,'<|image_pad|>':-3,'<|video_pad|>':-4}[value]
refs=[types.SimpleNamespace(kind='video',has_audio=True),types.SimpleNamespace(kind='image',has_audio=False),types.SimpleNamespace(kind='audio',has_audio=True)]
ids,tags=Encoder._build_presentation(CharTokenizer(),'PROMPT',refs,[3],[2],[times]);text=''.join(chr(x) for x in ids if x>=0)
assert text=='<Audio 1>: <Video 1>: <0.2 seconds><1.2 seconds><2.0 seconds><Picture 1>: <Audio 2>: PROMPT'
assert tags.count(0)==3*(2+2)+3+2;ok('presentation-label-order',text=text,vision_tag_count=tags.count(0),tokenizer='Explicit character stub;not actualQwen tokenization')
for cls in [Setup,Resize]:
    cls.get_block_state=lambda self,state:state;cls.set_block_state=lambda self,state,block:None
components=types.SimpleNamespace(canvas_multiple=32,vae_frames_per_chunk=17,vae_latents_per_chunk=5,fps=24,min_duration=5.,max_duration=15.,audio_sampling_rate=32000,config=types.SimpleNamespace(canvas_short_edge=32,canvas_max_pixels=32*64,reference_image_short_edge=32),image_processor=types.SimpleNamespace(resize=lambda img,height,width:img.resize((width,height),Image.Resampling.LANCZOS)))
I=env['MiniMaxH3ImageReference'](Image.new('RGB',(16,8),'red'));A=env['MiniMaxH3AudioReference'](torch.ones(1,640),32000);V=env['MiniMaxH3VideoReference'](np.zeros((24,32,32,3),dtype=np.uint8),24.,torch.ones(2,640),32000)
def setup(refs,frames=124):
    state=types.SimpleNamespace(height=32,width=32,num_frames=frames,references=refs);return Setup()(components,state)[1]
state=setup([I,V,A]);assert state.normalized_references[0].image.size==(64,32) and state.height==32 and state.width==32;assert state.normalized_references[1].sample_rate==32000;ok('reference-geometry-does-not-bind-target',reference_image=[64,32],target=[32,32])
for name,refs in [('empty',[]),('audio-only',[A]),('too-many-images',[I]*10),('too-many-videos',[V]*4),('too-many-audios',[I]+[A]*4),('too-many-total',[I]*9+[V]*3+[A])]:reject(name,lambda refs=refs:setup(refs))
reject('aligned-duration-overflow',lambda:setup([I],346))
reject('bad-rgb-layout',lambda:Setup._normalize_video_condition(np.zeros((3,2,2,4),dtype=np.uint8),24,20,32,32,1024,24))
reject('bad-audio-channels',lambda:Setup._normalize_audio_condition(torch.zeros(3,20),32000,32000,1.))
result={'passed':True,'checks':len(checks),'records':checks,'source_functions':used,'new_neural_model_calls':0,'new_audio_resampler_calls':0,'file_decoder_calls':0,'real_tokenizer_calls':0,'scope':'AST-selected reviewed functions; framework-state plumbing,small canvas32 andPIL resize adapter,character tokenizer stub explicitly substituted;no full pipeline/model/codec/CUDA validation'}
(D/'upstream-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'checks':len(checks)}))
