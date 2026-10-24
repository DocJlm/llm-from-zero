"""Independent file-based grader. Does not import model, scene, or renderer."""
from protocol import *

METRIC_VERSION='bp-metrics-v1'
def truth_controls(world,variant):
    out=np.zeros((200,4),dtype=np.float64)
    if variant!=7:out[:,3]=world['background']
    for event in range(3):
        # Independent rational nearest-grid calculation, ties upwards.
        video_frame=world['video_event_frames'][event];q=video_frame*25;start=q//6+(1 if q%6>=3 else 0)
        gain=world['amplitudes'][event]
        if variant in (event*2+1,event*2+2):gain*=.5 if variant%2 else 0
        for j,decay in enumerate((1.,.6,.3,.1)):out[start+j,world['classes'][event]]=gain*decay
    return out
def signal_from_controls(a):
    n=np.arange(32000,dtype=np.float64)
    wave=np.zeros(32000,dtype=np.float64)
    for c,f in enumerate([400,700,1100,100]):wave+=np.repeat(a[:,c],160)*np.sin((2*np.pi*f/8000)*n)
    return wave
def extract_controls(samples):
    fft=np.fft.rfft(samples.reshape(200,160),axis=1)
    return -fft[:,[8,14,22,2]].imag/80
def starts(a):
    active=a>.04
    return np.flatnonzero(active & ~np.r_[False,active[:-1]]).tolist()
def rmse(a,b):return float(np.sqrt(np.mean(np.square(a-b))))

class Scorer:
    def __init__(self,data):
        self.store=Store(data);self.worlds={w['world_id']:w for w in self.store.rows('worlds.jsonl','worlds')};self.tasks={t['task_id']:t for t in self.store.rows('tasks.jsonl','tasks')}
    def score(self,rid,root,entry):
        integer(rid,0,6143,'request ID');task=self.tasks[rid];world=self.worlds[task['world_id']]
        base={'request_id':rid,'world_id':task['world_id'],'family':task['family'],'action':task['action'],'split':task['split'],'metric_version':METRIC_VERSION,'protocol':False,'strict':False}
        try:
            if not entry or entry.get('status')!='ok' or type(entry.get('request_id')) is not int or entry['request_id']!=rid:raise ProtocolError('missing/failed/mismatched output')
            wav=path_in(root,entry['wav']).read_bytes();raw=path_in(root,entry['raw']).read_bytes()
            if sha(wav)!=entry['wav_sha256'] or sha(raw)!=entry['raw_sha256']:raise ProtocolError('output checksum')
            samples,_=wav_read(wav);samples=samples[:,0];controls=controls_read(raw)
            projected=np.clip(controls,0,np.array([.25,.25,.25,.1]));physical=signal_from_controls(projected)
            if np.max(np.abs(samples-physical))>1/32767+1e-9:raise ProtocolError('raw controls do not account for actual WAV')
            observed=extract_controls(samples);target=truth_controls(world,task['variant']);source=truth_controls(world,0)
            detected=[starts(observed[:,c]) for c in range(3)];wanted=[starts(target[:,c]) for c in range(3)]
            counts=all(len(x)==len(y) for x,y in zip(detected,wanted))
            onset_errors=[abs(x[0]-y[0]) for x,y in zip(detected,wanted) if len(x)==len(y)==1]
            timing=counts and all(err<=1 for err in onset_errors)
            actual_order=[c for _,c in sorted((i,c) for c,s in enumerate(detected) for i in s)]
            target_order=[c for _,c in sorted((i,c) for c,s in enumerate(wanted) for i in s)]
            order=actual_order==target_order
            peak_errors=np.abs(observed[:,:3].max(0)-target[:,:3].max(0));peak_tolerance=target[:,:3].max(0)*.10+.005;peaks=bool((peak_errors<=peak_tolerance).all())
            background=rmse(observed[:,3],target[:,3]);wave_error=rmse(samples,signal_from_controls(target))
            preserve_mask=np.ones((200,4),dtype=bool);outside=np.ones(200,dtype=bool)
            applicable=task['family']=='E'
            if applicable:
                if task['variant']==7:preserve_mask[:,3]=False;outside[:]=False
                else:
                    event=(task['variant']-1)//2;k=world['control_starts'][event];c=world['classes'][event];preserve_mask[k:k+4,c]=False;outside[k:k+4]=False
                source_samples,_=wav_read(self.store.read(world['source_audio'],'source_audio'));source_samples=source_samples[:,0]
                source_observed=extract_controls(source_samples)
                preserve_error=rmse(observed[preserve_mask],source_observed[preserve_mask])
                outside_error=rmse(samples[np.repeat(outside,160)],source_samples[np.repeat(outside,160)]) if outside.any() else 0.
            else:preserve_error=outside_error=0.
            preservation=preserve_error<=.005 and outside_error<=.005
            conditions={'events':bool(counts),'onset':bool(timing),'order':bool(order),'peaks':peaks,'background':background<=.003,'preservation':preservation,'target_waveform':wave_error<=.015}
            return {**base,'protocol':True,'strict':all(conditions.values()),'conditions':conditions,'detected_starts':detected,'expected_starts':wanted,'onset_error_frames':onset_errors,'peak_errors':peak_errors.tolist(),'background_RMSE':background,'control_RMSE':rmse(observed,target),'waveform_RMSE':wave_error,'preservation_applicable':applicable,'preservation_control_RMSE':preserve_error,'outside_time_applicable':bool(applicable and outside.any()),'outside_time_wave_RMSE':outside_error,'projection_fraction':float(np.mean(controls!=projected))}
        except (OSError,ValueError,KeyError,TypeError,IndexError,EOFError) as exc:
            return {**base,'error':f'{type(exc).__name__}: {exc}'}
    def batch(self,ids,root,entries):
        if len(ids)!=len(set(ids)) or not ids:raise ProtocolError('nonempty unique requested IDs required')
        byid={};duplicates=set()
        for row in entries:
            rid=integer(row['request_id'],0,6143,'output ID')
            if rid in byid:duplicates.add(rid)
            byid[rid]=row
        rows=[self.score(rid,root,None if rid in duplicates else byid.get(rid)) for rid in ids]
        return {'metric_version':METRIC_VERSION,'requested':len(ids),'strict_successes':sum(r['strict'] for r in rows),'protocol_successes':sum(r['protocol'] for r in rows),'duplicate_output_ids':sorted(duplicates),'unexpected_output_ids':sorted(set(byid)-set(ids)),'rows':rows,'denominator_policy':'all requested cases, including missing or corrupt outputs'}
