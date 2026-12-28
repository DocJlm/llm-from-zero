"""Verify the frozen report arithmetic separately from the runnable reader examples."""
from collections import Counter
from decimal import Decimal as D
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from bs4 import BeautifulSoup
import fitz
from rapidfuzz.distance.Levenshtein import distance
from scipy.optimize import linear_sum_assignment

from part17_reader_zip import HERE, ROOT, read, write, digest

SELF=Path(__file__).resolve()
PIN='b3be711c3a2be9f7feb7880771914dba13cdc197'
SLUGS=["papers/voxtral","labs/chime-blocks","papers/voxtral-3","labs/speaker-assignment","papers/voxtral-tts","labs/codec-packing","papers/phi-speech-inputs"]
LABS={169:'chime-blocks',171:'codec-packing',172:'speaker-assignment',184:'audio-frame-ledger'}


def blob(name):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+name],cwd=ROOT)


def reports():
    files={}
    def load(name,key):
        path=ROOT/'research/manifests'/(name+'-20261114.json')
        m=read(path)
        if key=='report':
            meta=m[key]
            file=ROOT/meta['snapshot']
        else:
            meta=m[key] if key=='paper' else m['files'][key]
            file=ROOT/m['snapshot']/(meta['path'] if key=='paper' else key)
        assert digest(file)==meta['sha256'] and file.stat().st_size==meta['bytes']
        files[file.name]=meta['sha256']
        if key=='paper':return file
        return BeautifulSoup(file.read_bytes(),'html.parser')
    def table(doc,key):
        return [[el.get_text(' ',strip=True) for el in r.select('th,td')] for r in doc.find(id=key).select('tr')]
    original=load('voxtral-understanding-config','report')
    t=table(original,'A1.T5')
    assert t[0][1:]==['ar','nl','en','fr','de','hi','it','pt','es']
    rates={r[0]:list(map(F,r[1:])) for r in t[1:]}
    assert min(r[0] for r in rates.values())>45
    a,b=[rates[name] for name in ('Voxtral Small','Scribe')]
    delta=sum(b[1:])-sum(a[1:])
    penalty=a[0]-b[0]
    pivot=delta/penalty
    assert 0<pivot<1 and delta==F('1.75') and penalty==F('14.94')
    wer=dict(without=[float(sum(v[1:])/8) for v in [a,b]],withAll=[float(sum(v)/9) for v in [a,b]],
             difference=str(delta),arabicGap=str(penalty),relativeWeightAtTie=str(pivot),
             fractionAtTie=str(pivot/(8+pivot)))
    quality=table(original,'S5.T2')
    selected=[r[2:] for r in quality if r[0] in ('Voxtral Small SFT','Voxtral Small Online DPO')]
    assert [v[0].split()[0] for v in selected]==['4.16','4.38']
    assert [v[-1] for v in selected]==['6.31','6.50']
    tts=load('voxtral-tts-intake','report.html')
    votes=table(tts,'S4.T5')
    terms=[F(row[1]) for row in votes[1:-1]]
    micro=F(votes[-1][1])
    macro=sum(terms)/9
    assert len(terms)==9 and sum(terms)==F('608.6') and micro==F('68.4')
    assert macro+F(1,20)<micro-F(1,20)
    hindi=next(r for r in table(tts,'S5.T6') if r[0]=='Hindi')
    gap=D(hindi[2].split()[0])-D(hindi[1])
    assert gap==D('1.60') and '(+1.61)' in hindi[2]
    # An existence example only, not the authors' unrounded measurements.
    lo,hi=D('3.386'),D('4.994')
    assert [format(v,'.2f') for v in (lo,hi,hi-lo)]==['3.39','4.99','1.61']
    speed=table(tts,'S6.T7')
    assert [r[1] for r in speed[1:]]==['133 ms','70 ms']
    loadtest=table(tts,'S6.T8')
    assert [loadtest[i][3] for i in (1,-1)]==['119.14','1430.78'] and loadtest[-1][1]=='552 ms'
    preferences=dict(sum=str(sum(terms)),macro=str(macro),reported=str(micro),gap=str(micro-macro),
        hindi=[str(gap),'1.61'],latencyReduction=str(F(63,133)),throughputRatio=float(F('1430.78')/F('119.14')))
    release=load('voxtral3-intake','announcement.html')
    plots={obj['title']:obj for elem in release.select('mistral-block-chart script') if (obj:=json.loads(elem.get_text()))}
    assert len(plots)==9
    chart=plots['Keyphrase Recall']
    small='Voxtral Small Transcribe 3'
    idx=chart['categories'].index(small)
    marks={s['name']:D(str(s['values'][idx])) for s in chart['series']}
    assert marks['With Context']-marks['Without Context']==D('13.2')
    who=plots['Diarization']['data'][:2]
    assert [r['value'] for r in who]==[18.4,18.6] and who[0]['label']==small
    assert next(p['y'] for p in plots['Pronunciation control: quality per dollar']['points']
                if p['label']=='Voxtral TTS')==86.83
    pdf=load('microsoft-phi-input-processors','paper')
    with fitz.open(pdf) as document:
        lines=document[12].get_text().split('OpenASR\n',1)[1].splitlines()
    assert lines[0:65:8]==['AMI','Earnings22','Gigaspeech','Spgispeech','Tedlium','LS-clean','LS-other','Voxpopuli','Average']
    avg=[sum(F(v) for v in lines[i:64:8])/8 for i in [1,2]]
    printed=list(map(F,lines[65:67]))
    assert avg[0]==F('6.135') and all(abs(v-p)<=F('0.005') for v,p in zip(avg,printed))
    return dict(sources=files,wer=wer,preference=preferences,recall={k:str(v) for k,v in marks.items()},
                cpWER=who,phi=dict(recomputed=list(map(float,avg)),shown=list(map(float,printed)),
                reduction=str(1-printed[0]/printed[1])))


def archive(work,idx):
    name=LABS[idx]
    rel='labs/'+name+'/'+name+'.zip'
    raw=blob('docs/public/'+rel)
    h=sha256(raw).hexdigest()
    assert (h+'  '+rel) in blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    dest=work/name
    dest.mkdir()
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for p in z.namelist():
            path=(work/p).resolve()
            assert path.parent==dest
            body=z.read(p)
            if path.suffix=='.py':
                assert body==blob('labs/'+str(idx)+'-'+name+'/'+path.name)
            with path.open('xb') as handle:handle.write(body)
    calls={}
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    def call(*args):
        cp=subprocess.run([sys.executable,'-B','-S','-X','utf8',*args],cwd=dest,env=env,
                          check=True,capture_output=True,timeout=90)
        calls[' '.join(args)]=sha256(cp.stdout).hexdigest()
        return cp.stdout.decode().strip()
    checked=call('check.py')
    record=dict(archive=h,bytes=len(raw),calls=calls)
    mod=runpy.run_path(str(dest/'run.py'))
    if idx==169:
        a=json.loads(call('run.py'))
        assert a==read(dest/'reference.json')
        seen=read(dest/'processor-results.json')['cases']
        for r in a:
            if r['case'] in ('at-boundary','past-boundary'):
                assert json.loads(call('run.py','--case',r['case']))==[r]
        record['sizes']={r['case']:[r['files'][0]['samples'],r['total_audio_positions'],s['chat']['input_length']]
                         for r,s in zip(a,seen,strict=True)}
        record['check']=checked
    elif idx==171:
        standard=json.loads(checked)
        assert len(standard)==16
        for mode in ('fields','rank'):
            assert str({'fields':604,'rank':538}[mode])+' payload bytes' in call('run.py','--frames','25','--mode',mode)
        record.update(count=len(standard),standard=[r for r in standard if r['frames']==25])
    elif idx==172:
        cases=json.loads(call('run.py'))
        assert cases==read(dest/'reference.json')
        results={}
        for row in cases:
            if row['case'] in ('one-turn-moved','merged'):
                assert json.loads(call('run.py','--case',row['case']))==[row]
            def words(turns,speaker):
                return [w for label,text in turns if label==speaker for w in text.split()]
            ref,hyp=row['reference_labels'],row['candidate_labels']
            costs=[[distance(words(mod['REFERENCE'],r),words(row['turns'],h)) for h in hyp] for r in ref]
            assert costs==row['cost_matrix']
            x,y=linear_sum_assignment(costs)
            opt=sum(costs[i][j] for i,j in zip(x,y))
            order=sorted(sum(costs[i][j] for i,j in enumerate(p)) for p in permutations(range(len(costs))))
            assert opt==order[0]==row['speaker_errors'] and order.count(opt)==row['tied_best']
            results[row['case']]=dict(costs=order,plain=row['plain_errors'],cp=opt,
                recalled=len(row['target_types_recalled']),distractors=len(row['distractor_types_present']))
        record.update(check=checked,results=results)
    else:
        record['check']=json.loads(checked)
        sizes={}
        for n in (15759,15760,479999,480000,480001,480399,480400,960000):
            r=json.loads(call('run.py','--samples',str(n)))
            starts=range(0,n-399,160)
            assert len(starts)==r['frames'] and len(starts[::8])==r['audio_positions']
            sizes[str(n)]=[len(starts),len(starts[::8])]
        record['framesAndPositions']=sizes
    return record


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    pages={'docs/zh-cn/'+name+'.md':sha256(blob('docs/zh-cn/'+name+'.md')).hexdigest() for name in SLUGS}
    result=dict(author=PIN,program=digest(SELF),pages=pages,reports=reports())
    with TemporaryDirectory(prefix='speech-exercises-') as folder:
        result['packages']={str(i):archive(Path(folder),i) for i in LABS}
    assert not Path(folder).exists()
    output=SELF.with_suffix('.json')
    if output.exists():assert result==read(output)
    else:write(output,result)
    print(result['reports']['wer'],result['reports']['phi'])
    print(result['packages']['169']['sizes'])
    print(result['packages']['184']['framesAndPositions'])
