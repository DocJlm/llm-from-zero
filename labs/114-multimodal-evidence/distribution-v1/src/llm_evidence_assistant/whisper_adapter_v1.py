"""Fixed native Whisper source adapter. No weight download, resampling or word alignment."""
from pathlib import Path
import hashlib,importlib.metadata,io,json,re,sys,time
from .evidence_v1 import need,exact_keys,inspect_bytes,canonical,sha

LOCK=json.loads((Path(__file__).resolve().parent/'whisper-model-lock-v1.json').read_text(encoding='utf-8'))
DEFAULTS={'device':'cpu','fp16':False,'language':'zh','seed':20261019}
DECODE={'task':'transcribe','temperature':0.0,'sample_len':224,'without_timestamps':True,
        'word_timestamps':False,'condition_on_previous_text':False,'initial_prompt':None,'carry_initial_prompt':False,
        'compression_ratio_threshold':None,'logprob_threshold':None,'no_speech_threshold':None,
        'hallucination_silence_threshold':None,'clip_timestamps':'','suppress_blank':True,'suppress_tokens':'-1','verbose':None}

def options(value):
    exact_keys(value,set(DEFAULTS))
    need(type(value['device']) is str and re.fullmatch(r'cpu|cuda:[0-9]+',value['device']),'invalid_device')
    need(type(value['fp16']) is bool and (value['device']!='cpu' or not value['fp16']),'invalid_precision')
    need(value['language'] in ('zh','en'),'invalid_language');need(type(value['seed']) is int and 0<=value['seed']<2**32,'invalid_seed')
    return dict(value)

def verify_file(root,record):
    root=Path(root).resolve();path=root/record['name'];need(path.is_file(),'whisper_file_missing')
    need(path.resolve().is_relative_to(root),'whisper_file_escape');need(path.stat().st_size==record['bytes'],'whisper_file_size')
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    need(h.hexdigest()==record['sha256'],'whisper_file_digest')
    return {'name':record['name'],'bytes':path.stat().st_size,'sha256':h.hexdigest()}

def waveform(raw):
    import numpy as np
    identity,pcm=inspect_bytes(raw,'audio');need(identity['decoded']['rate_hz']==16000,'asr_requires_16000')
    data=np.frombuffer(pcm,dtype='<i2').astype(np.float32)/32768.0
    need(data.dtype==np.float32 and np.isfinite(data).all(),'invalid_waveform')
    return data,identity

class WhisperAdapter:
    def __init__(self,source_dir,settings):
        self.settings=options(settings);source_dir=Path(source_dir).resolve()
        self.sources=[verify_file(source_dir,r) for r in LOCK['files']]
        self.progress={'model_loaded':False,'asr_execution':'not_started'}
        sys.path.insert(0,str(source_dir))
        import whisper,torch
        need(Path(whisper.__file__).resolve()==source_dir/'whisper/__init__.py','whisper_import_path')
        need(whisper.__version__==LOCK['version'],'whisper_version')
        for name,module in list(sys.modules.items()):
            if (name=='whisper' or name.startswith('whisper.')) and getattr(module,'__file__',None):
                need(Path(module.__file__).resolve().is_relative_to(source_dir),'whisper_module_path')
        need(torch.__version__.split('+')[0]=='2.9.1','torch_version')
        self.whisper=whisper;self.torch=torch;torch.set_num_threads(1)

    def preprocess(self,raw):
        import numpy as np
        started=time.perf_counter();audio,identity=waveform(raw)
        # Match native transcribe's CPU log-Mel with trailing 30s padding, not encoder inference.
        mel=self.whisper.log_mel_spectrogram(audio,n_mels=80,padding=480000).cpu().numpy()
        need(list(mel.shape)==[80,3000+len(audio)//160],'frontend_shape')
        archive=io.BytesIO();np.savez(archive,waveform=audio,log_mel=mel)
        report={'source_identity':identity,'samples':len(audio),'rate_hz':16000,'waveform_dtype':str(audio.dtype),
            'waveform_sha256':sha(audio.tobytes()),'log_mel_shape':list(mel.shape),'log_mel_sha256':sha(mel.tobytes()),
            'frontend_seconds':time.perf_counter()-started,'frontend_executed':True,'asr_execution':'not_started',
            'model':LOCK['model'],'commit':LOCK['commit'],'settings':self.settings,'decode_options':DECODE,'sources':self.sources,
            'packages':{p:importlib.metadata.version(p) for p in ['numpy','torch','tiktoken','numba','llvmlite','more-itertools','regex','tqdm','Pillow','jsonschema']}}
        return audio,{'asr-inputs.npz':archive.getvalue()},report

    def transcribe(self,audio,weight_path):
        path=Path(weight_path).resolve();need(path.name=='tiny.pt','whisper_weight_name')
        weight=verify_file(path.parent,LOCK['weights']);torch=self.torch;settings=self.settings
        if settings['device'].startswith('cuda:'):
            need(torch.cuda.is_available() and int(settings['device'].split(':')[1])<torch.cuda.device_count(),'device_unavailable')
        torch.manual_seed(settings['seed']);started=time.perf_counter()
        model=self.whisper.load_model(str(path),device=settings['device'],in_memory=False).eval()
        self.progress['model_loaded']=True
        need(vars(model.dims)==LOCK['expected_dims'],'whisper_dimensions')
        if settings['device'].startswith('cuda:'):torch.cuda.synchronize(settings['device'])
        load_seconds=time.perf_counter()-started;started=time.perf_counter();self.progress['asr_execution']='started'
        with torch.inference_mode():result=model.transcribe(audio,language=settings['language'],fp16=settings['fp16'],**DECODE)
        self.progress['asr_execution']='returned'
        if settings['device'].startswith('cuda:'):torch.cuda.synchronize(settings['device'])
        raw=canonical(result)
        return raw,{'execution_kind':'local_asr','outcome':'returned','asr_execution':'returned','model_loaded':True,
            'weight':weight,'load_seconds':load_seconds,'transcribe_seconds':time.perf_counter()-started,
            'local_path_loading':True,'alignment_heads':'native default; word_timestamps disabled','decode_options':DECODE,
            'model':LOCK['model'],'commit':LOCK['commit'],'settings':settings}
