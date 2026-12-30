"""Match 1609 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='51c6eaf2451fd36c2544e1d9df5dc0073ea6870c'
STEM='research/first-edition-review/part16i-goals-20261230'
TESTS=["tests/word-edits.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/speech-recognition.test.mjs","tests/signal-deltas.test.mjs"]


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
    from part11_proof import git
    assert all(sha(git(lab['pin'],k))==v for k,v in lab['external'].items())
    assert len(lab['assets'])==14 and len(lab['nll'])==16 and len(site['links'])==4
    d=lab['cases']
    assert d==json.loads(files['docs/.vitepress/theme/data/speech-recognition-examples.json'])
    expected=lab['scores']
    assert expected['units']==json.loads(files['docs/.vitepress/theme/data/transcript-units.json'])
    assert expected['english']==raw['english'] and len(expected['scripts'])==20
    items={item['id']+'/'+k:v for item in raw['english'] for k,v in item['conditions'].items()}
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1609
        tag=args[0]
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            page=files[next(iter(lab['pages']))].decode().replace('\r\n','\n')
            assert tag in range(4) and args[1] in page
        elif key=='collapse':
            _,path,label,wrong=args
            def merge(xs):return [v for i,v in enumerate(xs) if i==0 or v!=xs[i-1]]
            assert label==[x for x in merge(path) if x] and wrong==merge([v for v in path if v])
        elif key in ('paths','posterior'):
            import itertools
            steps,index=args[:2]
            target=[[1,2],[1,1],[1],[]][index]
            P=d['ctc']['probabilities'][:steps]
            def selected(path):
                return [x for j,x in enumerate(path) if x and (not j or x!=path[j-1])]==target
            masses={seq:math.prod(row[k] for row,k in zip(P,seq,strict=True)) for seq in itertools.product(range(3),repeat=steps) if selected(seq)}
            total=sum(masses.values())
            if key=='paths':
                assert abs(args[2]-total)<1e-12 and args[3]==len(masses)
                tag=(steps,index)
            else:
                _,_,t,values=args
                for i,(p,q,g) in enumerate(values):
                    assert float(p)==P[t][i]
                    if total:
                        prob=sum(value for path,value in masses.items() if path[t]==i)/total
                        assert abs(float(q)-prob)<5.01e-7 and abs(float(g)-(float(p)-prob))<5.01e-7
                    else:assert q==g=='未定义'
                tag=(steps,index,t)
        elif key=='search':
            sid,width,path=args
            assert width in d['search'][sid]['traces'] and path==[row.index(max(row)) for row in d['search'][sid]['probabilities']]
            tag=(sid,width)
        elif key=='tokens':
            i,offset,a,b=args
            assert i in range(4) and offset in [0,60] and abs(a-offset-1.08)<1e-9 and b==offset+2
            tag=(i,offset)
        elif key=='windows':
            item=d['controls'][tag]
            assert args[1:]==[len(item['decode_calls']),len(item['output']['segments'])]
        elif key=='metric':
            sid,policy,distance,count=args
            item=(d['over100'] if sid=='T12' else d['pairs'][sid][policy])['alignment']
            assert (distance,count)==(item['distance'],item['N'])
            tag=(sid,policy)
        elif key=='coverage':
            item=d['corpora'][tag]
            assert args[1:]==[item['complete_manifest'],[r['state'] for r in item['rows']]]
        elif key=='reading':
            item=items[tag]['ctc']
            assert args[1:]==[item['frames'],item['blanks']]
        elif key=='frame':
            ref,action,index,l,r,label=args
            info=items[ref]['ctc']
            assert index=={'Home':0,'End':info['frames']-1,'ArrowLeft':info['frames']-2}[action]
            assert l<=index<r and [l,r,label] in info['runs']
            tag=(ref,action)
        elif key=='alignment':
            ref,engine,s,delete,i,nref,text=args
            row=items[ref]
            score=row['ctc']['score'] if engine=='ctc' else row['whisper']['scores']['normalized']
            assert [s,delete,i,nref]==[score[k] for k in ['S','D','I','N']]
            assert (s+delete+i)==score['distance']
            if nref:assert text.startswith(f'{s+delete+i} / {nref} 个参考词')
            else:assert 'WER 无定义' in text
            tag=(ref,engine)
        elif key=='audio':assert lab['assets']['docs/public/labs/clock-asr-samples/'+tag]==args[1]
        else:raise ValueError(key)
        seen.add((w,px,key,tag))
    assert len(seen)==len(site['states'])==876


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1609],TESTS,check)
