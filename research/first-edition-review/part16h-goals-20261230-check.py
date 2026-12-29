"""Match 1608 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='3b1926896b095c36073171db19aba39784295fe9'
STEM='research/first-edition-review/part16h-goals-20261230'
TESTS=["tests/signal-deltas.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/audio-inputs.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-speech-replay-20261230'
    for mode,total in [('basic',50),('asr',84)]:
        receipt=files[name+'-'+mode+'.json']
        cpu=json.loads(receipt)
        assert lab['cpu'][mode]==sha(receipt) and cpu['driver']==sha(files[name+'.py'])
        assert cpu['released'] and cpu['archive']==lab['archive'] and not cpu['pretrained_forward']
        assert sum(r['checks'] for r in cpu['results']['checks'].values())==total
    assert all(sha(z.read('speech-clock/'+k))==v for k,v in lab['sources'].items())
    assert all(lab['sources'][k]==v for k,v in lab['assets'].items())
    raw=json.loads(files['research/first-edition-review/part16-audio-record/lesson.json'])
    assert len(lab['assets'])==13 and len(site['links'])==4
    assert lab['scores']['signal']==raw['signal'] and lab['count']==1050 and lab['max_abs_mel']<1e-5
    assert lab['scores']['series']==json.loads(files['docs/.vitepress/theme/data/signal-deltas.json'])
    d=json.loads(files['docs/.vitepress/theme/data/audio-input-examples.json'])
    assert d==lab['cases']
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1608
        tag=args[0]
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            assert tag in range(5) and args[1] in files[next(iter(lab['pages']))].decode()
        elif key=='timing':
            j=int(tag=='relabel_8k')
            assert args[1:]==[d['timing']['duration_seconds'][j],d['timing']['peak_hz'][j]]
        elif key=='filter':
            if tag=='source':assert args[1] is None
            else:assert abs(args[1]-d['resample']['observed'][tag+'_4k_amplitude'])<=5.01e-7
        elif key=='alias':assert 'PCM载荷完全相同' in args[1]
        elif key=='channels':assert args[1]==('0' if tag=='mean' else '0.35355 / 0.35355')
        elif key=='window':
            samples,protocol,i,start,size=args
            assert start==i*160-200*(protocol!='valid') and i in (0,size-1)
            assert size==(samples-400)//160+1 if protocol=='valid' else size==samples//160+(protocol=='center')
            tag=(samples,protocol,i)
        elif key=='mel':
            _,powers,shown=args
            logs=[math.log10(max(1e-10,sum(v)/2)) for v in [powers[:2],powers[2:]]]
            assert all(abs((max(x,max(logs)-8)+4)/4-y)<=5.01e-7 for x,y in zip(logs,shown,strict=True))
        elif key=='rvq':
            steps=d['codec']['saved_rvq_steps'][:tag]
            assert args[1]==[s['index'] for s in steps] and abs(args[2]-steps[-1]['squared_error'])<1e-12
        elif key=='rate':
            rate,k,total=args
            assert rate//320*k*10==total
            tag=(rate,k)
        elif key=='bytes':assert args[1]==d['codec']['container_'+tag]['total_bytes']
        elif key=='mask':
            samples,policy,i,count,selected=args
            def valid(j):
                return {'center':160*j<samples,'whole_window':160*j>=200 and 160*j+200<=samples,'overlap':160*j-200<samples}[policy]
            assert sum(valid(j) for j in range(3000))==count and valid(i)==selected
            tag=(samples,policy,i)
        elif key=='attention':
            bits,den,value=args
            extra=0 if bits&1 else 2
            top=(10*math.e+20*math.e**2)/(math.e+math.e**2+extra)
            base=0 if bits&2 else 30/(2+extra)
            assert den==(1 if bits&4 else 2)
            assert abs(value-(top if bits&4 else (top+base)/2))<=5.01e-7
        elif key=='trace':
            t=next(t for t in d['traces'] if t['id']==tag)
            assert args[1]==str(t['prepared_waveform']['sample_frames'])+' 点 / 16000 Hz'
        elif key=='pair':
            row=raw['signal'][tag]
            for (frames,val),side,num in zip(args[1],['mel','encoder'],['mel_frames','positions'],strict=True):
                assert int(frames)==row[num] and abs(float(val)-row[side+'_mean_abs'])<=5.01e-6
        elif key=='delta':
            i,side,action,j,value=args
            values=lab['scores']['series'][i][side]
            peak=values.index(max(values)) if max(values)>0 else len(values)-1
            if action=='move' and w==320:assert abs(j-len(values)*.352)<2
            else:assert j=={'start':0,'middle':len(values)//2,'end':len(values)-1,'peak':peak,'move':max(0,peak-1)}[action]
            assert float(value)==values[j]
            tag=(i,side,action)
        elif key=='audio':
            assert lab['assets']['docs/public/labs/104-audio/'+tag+'.wav']==args[1]
            assert args[2]==(2 if tag=='stereo_opposed' else 1) and args[3]>0
        else:raise ValueError(key)
        seen.add((w,px,key,tag))
    assert len(seen)==len(site['states'])==664


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1608],TESTS,check)
