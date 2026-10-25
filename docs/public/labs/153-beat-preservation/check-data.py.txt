"""Independent pixel/FFT/target audit. Does not import scene or the renderer."""
from pathlib import Path
import argparse,itertools,io,math
from fractions import Fraction
from PIL import Image
from protocol import *

def expected(world,variant):
    a=np.zeros((200,4),dtype=np.float32)
    if variant!=7:a[:,3]=[.04,.08][world['background_id']]
    strengths=[(.12,.16,.20),(.20,.12,.16)][world['strength_id']]
    for ordinal,(frame,tone) in enumerate(zip(world['video_event_frames'],world['classes'])):
        q=Fraction(frame*50,12)+Fraction(1,2);start=q.numerator//q.denominator
        multiplier=1.
        if variant in (ordinal*2+1,ordinal*2+2):multiplier=.5 if variant%2 else 0.
        for offset,envelope in enumerate([1,.6,.3,.1]):a[start+offset,tone]=np.float32(strengths[ordinal])*np.float32(envelope)*np.float32(multiplier)
    return a
def audit(root):
    store=Store(root);assert store.manifest['kind']=='master'
    plan=store.json('plan.json','plan');assert canonical(plan)==canonical(parse_json((Path(__file__).parent/'plan.json').read_bytes()))
    worlds=store.rows('worlds.jsonl','worlds');tasks=store.rows('tasks.jsonl','tasks');splits=store.json('split.json','split');contract=store.json('data-contract.json','contract')
    assert contract['G_instruction_has_amplitude'] and contract['inference_G_E_physical_roots_separate']
    assert len(worlds)==768 and len(tasks)==6144 and [w['world_id'] for w in worlds]==list(range(768)) and [t['task_id'] for t in tasks]==list(range(6144))
    assert len(plan['templates'])==32 and len(set(map(tuple,plan['templates'])))==32
    all_t=sum(plan['split_templates'].values(),[]);assert sorted(all_t)==list(range(32))
    assert {k:len(v) for k,v in splits['world_ids'].items()}=={'train':576,'dev':96,'test':96}
    for split in ['train','dev','test']:
        assert splits['world_ids'][split]==[w['world_id'] for w in worlds if w['split']==split]
        assert splits['task_ids'][split]==[t['task_id'] for t in tasks if t['split']==split]
    image_cache={};video_cache={};refs=0;max_audio_error=0.;ids=set();Gconditions={}
    for w in worlds:
        wid=w['world_id'];tid=w['template_id'];assert wid==(((tid*6+w['permutation_id'])*2+w['strength_id'])*2+w['background_id'])
        assert w['classes']==list(list(itertools.permutations(range(3)))[w['permutation_id']])
        assert w['video_event_frames']==plan['templates'][tid]
        assert w['split']==next(k for k,v in plan['split_templates'].items() if tid in v)
        assert min(b-a for a,b in zip(w['video_event_frames'],w['video_event_frames'][1:]))>=8
        if w['video'] not in video_cache:
            video_cache[w['video']]=store.json(w['video'],'video')
        clip=video_cache[w['video']];assert clip['fps']==[12,1] and clip['frame_count']==48 and clip['shape']==[24,24] and len(clip['frames'])==48
        for frame,ref in enumerate(clip['frames']):
            refs+=1;assert ref['sha256']==store.files[ref['path']]['sha256']
            if ref['path'] not in image_cache:
                with Image.open(io.BytesIO(store.read(ref['path'],'frame'))) as im:
                    im.load();assert im.mode=='L' and im.size==(24,24);image_cache[ref['path']]=np.asarray(im)
            y=20 if frame in w['video_event_frames'] else 12 if min(abs(frame-j) for j in w['video_event_frames'])==1 else 4
            pixels=np.array([[48 if (xx-12)**2+(yy-y)**2<=4 else 144 if yy==22 else 250 for xx in range(24)] for yy in range(24)],dtype=np.uint8)
            assert np.array_equal(image_cache[ref['path']],pixels)
        actual=store.controls(w['source_control'],'source_control');truth=expected(w,0);assert np.array_equal(actual,truth)
        audio,info=wav_read(store.read(w['source_audio'],'source_audio'));spectrum=np.fft.rfft(audio[:,0].reshape(200,160),axis=1)
        recovered=-2*spectrum[:,[8,14,22,2]].imag/160
        error=float(np.max(np.abs(recovered-truth)));max_audio_error=max(error,max_audio_error);assert error<3e-5
        for variant in range(8):
            task=tasks[wid*8+variant];assert task['world_id']==wid and task['variant']==variant and task['split']==w['split'];validate_tokens(task['tokens'])
            assert task['task_id'] not in ids;ids.add(task['task_id'])
            if variant==0:
                tokens=['G']+[f'T{c}_A{int(round(a*100))}' for c,a in zip(w['classes'],w['amplitudes'])]+[f'BG{int(round(w["background"]*100)):02d}','PAD','PAD']
                assert task['tokens']==tokens and task['family']=='G' and task['input_audio'] is None and task['input_video']==w['video'] and task['action']=='generate' and task['event'] is None
                key=(tuple(task['tokens']),sha(canonical(clip)))
                target_hash=sha(controls_bytes(truth))
                assert key not in Gconditions or Gconditions[key]==target_hash,'same G input has different target'
                Gconditions[key]=target_hash
            else:
                ordinal=None if variant==7 else (variant-1)//2;action='bg_mute' if variant==7 else ('half' if variant%2 else 'mute')
                assert task['family']=='E' and task['event']==ordinal and task['action']==action and task['input_video'] is None and task['input_audio']==w['source_audio']
                assert task['tokens']==['E','PAD','PAD','PAD','PAD','PAD' if ordinal is None else f'N{ordinal+1}',{'half':'HALF','mute':'MUTE','bg_mute':'BG_MUTE'}[action]]
            target=store.controls(task['target_control'],'source_control' if variant==0 else 'target_control');assert np.array_equal(target,expected(w,variant))
            if variant:assert not np.array_equal(target,truth),'edit must change its source'
    for name,spec in store.files.items():store.read(name,spec['role'])
    return {'passed':True,'worlds':len(worlds),'tasks':len(tasks),'frame_references_independently_checked':refs,'distinct_PNGs_decoded':len(image_cache),'video_indices_checked':len(video_cache),'source_WAVs_decoded':768,'target_controls_checked':6144,'max_FFT_amplitude_error':max_audio_error,'G_input_target_collisions':0,'G_distinct_input_signatures':len(Gconditions),'manifest_identity':store.manifest['identity'],'verified_files':len(store.files)+1,'scope':'all source pixels/WAVs and target controls; no model or audio listening','read_audit':store.audit}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);args=p.parse_args();out=new_dir(args.output);result=audit(args.data);audit_rows=result.pop('read_audit');write_json(out/'results.json',result);write_json(out/'read-audit.json',audit_rows);print(json.dumps(result))
