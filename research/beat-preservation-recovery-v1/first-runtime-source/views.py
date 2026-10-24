"""Separate physical G/E inputs; supervised views explicitly opt into targets."""
from pathlib import Path
import io,itertools
from PIL import Image
from protocol import *

def catalog_tokens(rid):
    """Validate fixed public request metadata; never supplied as model predictions."""
    world,variant=divmod(integer(rid,0,6143,'request ID'),8)
    if not variant:
        permutation=list(itertools.permutations(range(3)))[(world//4)%6]
        amplitudes=[(12,16,20),(20,12,16)][(world//2)%2]
        return ['G']+[f'T{c}_A{a}' for c,a in zip(permutation,amplitudes)]+['BG08' if world%2 else 'BG04','PAD','PAD']
    if variant==7:return ['E','PAD','PAD','PAD','PAD','PAD','BG_MUTE']
    return ['E','PAD','PAD','PAD','PAD',f'N{(variant-1)//2+1}','HALF' if variant%2 else 'MUTE']

def make_view(data,output,family,split,smoke=False,targets=False):
    if family not in ('G','E') or split not in ('train','dev','test'):raise ProtocolError('view family/split')
    if smoke and split!='test':raise ProtocolError('smoke is a test subset')
    src=Store(data);tasks=src.rows('tasks.jsonl','tasks');plan=src.json('plan.json','plan')
    selected=[t for t in tasks if t['family']==family and t['split']==split and (not smoke or t['world_id'] in plan['smoke_world_ids'])]
    b=Builder(output);requests=[]
    for task in selected:
        case={'request_id':task['task_id'],'family':family,'split':split,'tokens':task['tokens'],'instruction':task['instruction'],'seconds':4}
        if family=='G':
            clip=src.json(task['input_video'],'video');new_refs=[]
            for ref in clip['frames']:
                name='inputs/'+ref['path'];b.put(name,src.read(ref['path'],'frame'),'frame');new_refs.append({'path':name,'sha256':ref['sha256']})
            video_name='inputs/'+task['input_video'];b.json(video_name,{**clip,'frames':new_refs},'video');case['inputs']={'video':video_name}
        else:
            audio_name='inputs/'+task['input_audio'];b.put(audio_name,src.read(task['input_audio'],'source_audio'),'audio');case['inputs']={'audio':audio_name}
        if targets:
            target_name=f'targets/r{case["request_id"]:06d}.npy';role='source_control' if family=='G' else 'target_control';b.put(target_name,src.read(task['target_control'],role),'target');case['target']=target_name
        requests.append(case)
    b.put('requests.jsonl',jsonl_bytes(requests),'requests')
    m=b.finish('view',{'family':family,'split':split,'has_targets':bool(targets),'smoke':bool(smoke),'master_identity':src.manifest['identity'],'requests':len(requests)})
    return {'identity':m['identity'],'requests':len(requests),'files':len(m['files'])+1,'family':family,'targets':bool(targets)}

class View:
    def __init__(self,root,supervised=False):
        roles={'requests','frame','video','audio'}|({'target'} if supervised else set());self.store=Store(root,roles)
        m=self.store.manifest
        if m.get('kind')!='view' or type(m.get('has_targets')) is not bool or m['has_targets']!=supervised:raise ProtocolError('view supervision mismatch')
        self.family=m.get('family');self.supervised=supervised
        if self.family not in ('G','E'):raise ProtocolError('view family')
        self.cases={}
        for case in self.store.rows('requests.jsonl','requests'):
            required={'request_id','family','split','tokens','instruction','seconds','inputs'}|({'target'} if supervised else set())
            if set(case)!=required:raise ProtocolError('unexpected request keys / target leakage')
            rid=integer(case['request_id'],0,6143,'request ID')
            if rid in self.cases or case['family']!=self.family or case['split']!=m['split'] or case['seconds']!=4 or type(case['seconds']) is not int:raise ProtocolError('request identity/shape')
            validate_tokens(case['tokens'])
            if case['tokens'][0]!=self.family:raise ProtocolError('tokens/family mismatch')
            if case['tokens']!=catalog_tokens(rid):raise ProtocolError('fixed request ID/instruction mismatch')
            if set(case['inputs'])!=({'video'} if self.family=='G' else {'audio'}):raise ProtocolError('input modality leakage')
            self.cases[rid]=case
        if not self.cases or len(self.cases)!=m['requests']:raise ProtocolError('nonempty request count')
        allowed={'requests','video','frame'} if self.family=='G' else {'requests','audio'}
        if supervised:allowed.add('target')
        if any(f['role'] not in allowed for f in self.store.files.values()):raise ProtocolError('forbidden file in physical view')
    def load(self,rid,with_target=False):
        integer(rid,0,6143,'request ID')
        if rid not in self.cases:raise ProtocolError('request absent')
        if with_target and not self.supervised:raise ProtocolError('target unavailable')
        case=self.cases[rid];frames=np.zeros((48,1,24,24),dtype=np.float32);audio=np.zeros((200,4),dtype=np.float32)
        if self.family=='G':
            clip=self.store.json(case['inputs']['video'],'video')
            if set(clip)!={'version','fps','frame_count','shape','frames'} or clip['version']!='bp-video-v1' or clip['fps']!=[12,1] or clip['frame_count']!=48 or clip['shape']!=[24,24] or len(clip['frames'])!=48:raise ProtocolError('video protocol')
            cache={}
            for i,ref in enumerate(clip['frames']):
                if set(ref)!={'path','sha256'} or ref['sha256']!=self.store.files[ref['path']]['sha256']:raise ProtocolError('frame identity')
                if ref['path'] not in cache:
                    with Image.open(io.BytesIO(self.store.read(ref['path'],'frame'))) as im:
                        im.load()
                        if im.mode!='L' or im.size!=(24,24):raise ProtocolError('PNG protocol')
                        cache[ref['path']]=np.asarray(im,dtype=np.float32)/255
                frames[i,0]=cache[ref['path']]
        else:
            samples,_=wav_read(self.store.read(case['inputs']['audio'],'audio'));spec=np.fft.rfft(samples[:,0].reshape(200,160),axis=1);audio=(-2*spec[:,[8,14,22,2]].imag/160).astype(np.float32)
        inputs={'tokens':np.array(validate_tokens(case['tokens']),dtype=np.int64),'frames':frames,'audio':audio,'video_mask':np.full(48,self.family=='G',dtype=bool),'audio_mask':np.full(200,self.family=='E',dtype=bool)}
        if with_target:return inputs,self.store.controls(case['target'],'target')
        return inputs
