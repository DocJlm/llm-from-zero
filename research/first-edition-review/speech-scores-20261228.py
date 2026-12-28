"""Recheck selected speech evidence with synthetic numerical examples only."""
import math
from fractions import Fraction as F
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from paper_inputs_20261228 import ROOT,read,save,blob,digest,verified

SELF=Path(__file__).resolve()
PIN='a2618be4b82a4605cdbdcb0b7c1fe0fedb921cac'
ARTICLES=["seed-asr","seed-tts","seed-full-duplex","seed-scene-audio"]
z=import_module('lab_archive_20261228')


def mwer():
    weights=[F(3,5),F(3,10),F(1,10)]
    err=[F(0),F(1,4),F(3,4)]
    center=sum(err)/3
    mean=sum(x*y for x,y in zip(weights,err))
    analytic=[p*(e-mean)/3 for p,e in zip(weights,err)]
    assert mean==F(3,20) and center==F(1,3)
    assert analytic==[F(-3,100),F(1,100),F(2,100)]
    logs=list(map(math.log,weights))
    def loss(i,h,base):
        raw=[math.exp(x+(h if i==j else 0)) for j,x in enumerate(logs)]
        return sum(w*(float(e)-float(base)) for w,e in zip(raw,err))/sum(raw)/3
    tests=[]
    for base in [0,center]:
        h=1e-5
        observed=[(loss(i,h,base)-loss(i,-h,base))/(2*h) for i in range(3)]
        assert all(abs(x-y)<1e-10 for x,y in zip(observed,analytic))
        tests.append(dict(base=str(base),value=str((mean-base)/3),numeric=observed))
    return dict(errors=list(map(str,err)),expectation=str(mean),analytic=list(map(str,analytic)),checks=tests)


def votes():
    common=[479,292,229]
    hard=[77,246,677]
    def mix(k):
        return [float(F((10-k)*v+k*w,100)) for v,w in zip(common,hard)]
    assert mix(3)==[35.84,27.82,36.34] and mix(2)==[39.86,28.28,31.86]
    p=F(common[0]-common[2],common[0]-common[2]+hard[2]-hard[0])
    assert p==F(5,17)
    return dict(commonTenths=common,hardTenths=hard,bySpeaker=mix(3),alternate=mix(2),crossover=str(p))


def source_files():
    records={r['path']:r for r in read(ROOT/'research/manifests/seed-audio-primary-v1.json')['primary_sources']}
    keys=['papers/seed-asr-v2.pdf','papers/seed-tts-v1.pdf','pages/seed-audio-blog.html',
          'pages/seeduplex-blog.html','charts/seed-audio-blog-2.png']
    result={}
    for key in keys:
        rel='.references/seed-audio-primary-v1/'+key
        f=verified(rel,records[rel]['sha256'])
        result[key]=digest(f)
        if key.endswith('.pdf'):
            with fitz.open(f) as doc:
                if 'asr' in key:
                    assert 'WER value or WWER value' in ' '.join(doc[5].get_text().split())
                else:
                    text=' '.join(doc[4].get_text().split())
                    assert all(v in text for v in ('7 speakers','3 speakers','30 utterances','10 human evaluators'))
        elif key.endswith('.html'):
            assert ('90%' if 'seed-audio' in key else '300ms') in f.read_text('utf8')
    return result


def replay(work):
    lab='106-speech-generation/seed-audio-v1'
    archive=z.extract(work,lab,'seed-audio/seed-audio-v1.zip')
    assert archive['archive']==z.sha(blob(PIN,'docs/public/'+archive['path']))
    for args in [('verify_saved.py','reference-run'),('run.py','--out','outputs/my-run'),('verify_saved.py','outputs/my-run')]:
        z.call(work,*args,stdlib=True)
    summary=read(work/'outputs/my-run/summary.json')
    assert summary['groups']==14 and summary['published_numeric_cells']==242 and not summary['model_calls']
    files={k:digest(work/'outputs/my-run'/k) for k in ('summary.json','mechanisms.json','mechanisms.log','manifest.json')}
    identical=[n for n,h in files.items() if h==digest(work/'reference-run'/n)]
    assert {'summary.json','mechanisms.json'}<=set(identical)
    c=read(work/'numeric-anchors.json')['chart_groups']
    table=c['scene_conditional']['rows'].copy()
    overall=table.pop('overall')
    assert overall==[91,31]
    assert list(table.values())==[[87,29],[91,44],[94,34],[91,41],[93,32],[88,21],[93,25],[80,23],[90,80]]
    sums=list(map(sum,zip(*table.values())))
    assert sums==[807,329]
    above=[k for k,(x,_) in table.items() if x>90]
    assert len(above)==5
    return dict(archive=archive,summary=summary,files=files,identical=identical,chart=table,overall=overall,
                equallyWeighted=[n/9 for n in sums],strictlyAbove90=above)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='speech-counts-') as tmp:pack=replay(Path(tmp).resolve())
    assert not Path(tmp).exists()
    result=dict(archiveReader=digest(Path(z.__file__)),files=source_files(),mwer=mwer(),preferences=votes(),pack=pack,released=True)
    save(SELF,PIN,ARTICLES,result)
    print(result['preferences'],pack['identical'],pack['equallyWeighted'])
