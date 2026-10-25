"""Original rule fixtures for calibrating the independent grader, not neural outputs."""
from pathlib import Path
import argparse,io,wave
from protocol import *
from scene import base_controls,edit_controls,render_wav
from scoring import Scorer

def reference(data,output):
    out=new_dir(output);store=Store(data);plan=store.json('plan.json','plan');worlds=store.rows('worlds.jsonl','worlds');w=worlds[plan['smoke_world_ids'][0]];source=base_controls(w);cases=[];scorer=Scorer(data)
    def add(name,variant,controls,wav=None,raw=None,expected=False,alter=None):
        p=out/name;p.mkdir();wb=render_wav(controls)[0] if wav is None else wav;rb=controls_bytes(controls) if raw is None else raw
        write_bytes(p/'audio.wav',wb);write_bytes(p/'raw.npy',rb)
        entry={'request_id':w['world_id']*8+variant,'status':'ok','wav':'audio.wav','raw':'raw.npy','wav_sha256':sha(wb),'raw_sha256':sha(rb)}
        if alter:alter(entry)
        write_json(p/'entry.json',entry);result=scorer.score(entry['request_id'],p,entry)
        cases.append({'case':name,'variant':variant,'expected_strict':expected,'actual_strict':result['strict'],'matched':result['strict']==expected,'result':result})
    for v in range(8):add(f'oracle-{v}',v,edit_controls(source,w,v),expected=True)
    add('silence-G',0,np.zeros_like(source))
    for v in [1,2,7]:add(f'copy-source-E{v}',v,source)
    add('shift-two-frames',0,np.roll(source,2,axis=0))
    extra=source.copy();extra[2:6,w['classes'][0]]=np.array([1,.6,.3,.1])*.12;add('extra-event',0,extra)
    missing=source.copy();k=w['control_starts'][0];missing[k:k+4,w['classes'][0]]=0;add('missing-event',0,missing)
    add('wrong-event-edited',1,edit_controls(source,w,5))
    wrongbg=edit_controls(source,w,1);wrongbg[:,3]=0;add('background-removed-during-half',1,wrongbg)
    allhalf=source.copy();allhalf[:,:3]*=.5;add('all-events-halved',1,allhalf)
    wb=render_wav(source)[0]
    def rewrite(wav_bytes,sr=8000,ch=1,truncate=False):
        samples,_=wav_read(wav_bytes);pcm=np.rint(samples[:,0]*32767).astype('<i2')
        if truncate:pcm=pcm[:-160]
        if ch==2:pcm=np.repeat(pcm[:,None],2,axis=1)
        b=io.BytesIO()
        with wave.open(b,'wb') as f:f.setnchannels(ch);f.setsampwidth(2);f.setframerate(sr);f.writeframes(pcm.tobytes())
        return b.getvalue()
    add('short-WAV',0,source,wav=rewrite(wb,truncate=True));add('wrong-rate',0,source,wav=rewrite(wb,sr=16000));add('stereo',0,source,wav=rewrite(wb,ch=2));add('corrupt-WAV',0,source,wav=b'not a WAV')
    invalid=source.copy();invalid[0,0]=float('nan');buf=io.BytesIO();np.save(buf,invalid,allow_pickle=False);add('NaN-raw',0,source,raw=buf.getvalue())
    buf=io.BytesIO();np.save(buf,source[:-1],allow_pickle=False);add('short-raw',0,source,raw=buf.getvalue())
    add('forged-sha',0,source,alter=lambda e:e.update(wav_sha256='0'*64))
    add('missing-output',0,source,alter=lambda e:e.update(wav='absent.wav'))
    add('escape-output',0,source,alter=lambda e:e.update(wav='../audio.wav'))
    add('forged-score-claim',1,source,alter=lambda e:e.update(claimed_strict=True))
    add('control-WAV-mismatch',0,source,raw=controls_bytes(np.zeros_like(source)))
    oracle_entry=parse_json((out/'oracle-0/entry.json').read_bytes());rid=oracle_entry['request_id'];aggregate=scorer.batch([rid,rid+1],out/'oracle-0',[oracle_entry])
    assert aggregate['requested']==2 and aggregate['strict_successes']==1 and not aggregate['rows'][1]['strict']
    report={'passed':all(c['matched'] for c in cases),'cases':cases,'case_count':len(cases),'oracle_passes':sum(c['expected_strict'] for c in cases),'missing_output_denominator_check':aggregate,'neural':False,'media_listened':False}
    write_json(out/'results.json',report);write_json(out/'truth-read-audit.json',scorer.store.audit);assert report['passed'],[(c['case'],c['result']) for c in cases if not c['matched']]
    print(json.dumps({'passed':report['passed'],'cases':len(cases),'oracle_passes':report['oracle_passes'],'all_requests_counted':True}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();reference(a.data,a.output)
