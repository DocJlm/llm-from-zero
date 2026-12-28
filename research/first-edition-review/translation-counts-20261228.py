"""Compare physical table rows, distillation weights, and aligned instruction groups."""
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import re
import sqlite3
import fitz
from importlib import import_module

from paper_inputs_20261228 import ROOT,blob,save,read,digest,verified

SELF=Path(__file__).resolve()
PIN='74b3c7728eb736d265fe6f2c5cb0bc0d5f83c58b'
ARTICLES=["hunyuan-mt1","hy-mt15","hy-mt2"]
LEDGERS=['hunyuan-mt-primary-v1','hunyuan-mt-code-v1']
IDENTITIES={x['path']:x for stem in LEDGERS for x in read(ROOT/('research/manifests/'+stem+'.json'))['files']}
checked={}


def locate(key):
    path=verified(key,IDENTITIES[key]['sha256'])
    checked[key]=digest(path)
    return path


def original(name):
    return fitz.open(locate('.references/hunyuan-mt-primary-v1/papers/'+name+'.pdf'))


def row(page,y,left,right):
    words=sorted((w for w in page.get_text('words') if left<w[0]<right and abs(w[1]-y)<2),key=lambda w:w[0])
    return [w[4] for w in words]


def wmt():
    with original('2025.wmt-1.22') as doc:
        tables=[row(doc[p-1],y,x1,x2) for p,y,x1,x2 in [(19,339,225,385),(20,380,305,530),(47,600,125,500)]]
        assert all('English→Estonian' in doc[p-1].get_text() for p in [19,20,47])
        assert tables[0]==['2-3','Shy-hunyuan-MT','70.3']
        assert tables[1]==['5-6','Shy-hunyuan-MT','70.3','1.0']
        assert tables[2]==tables[1]+['71.3','73.8','69.3','65.2']
        assert 'micro-average' in doc[17].get_text() and 'domain balancing' in doc[17].get_text()
        assert 'linear mapping' in doc[13].get_text()
        mean=sum(map(Fraction,tables[2][4:]))/4
        assert mean==Fraction('69.9')
    with original('2025.wmt-1.36') as doc:
        values=[w[4] for w in doc[4].get_text('words') if 218<w[0]<225 and re.fullmatch(r'\d+\.\d',w[4])]
        assert Counter(values)=={'1.0':30,'11.5':1}
        assert 'English-Bhojpuri' in row(doc[4],149,50,225)
    with original('2509.05209v2') as doc:
        valuesMT=row(doc[11],715,260,431)
        assert valuesMT==['3.258','3.155','3.189']
    return dict(estonia=tables,domainMean=float(mean),contestAutoRank=dict(Counter(values)),humanChallenge=valuesMT)


def kl():
    with original('2512.24092v1') as doc:
        assert 'reverse KL divergence' in doc[3].get_text()
        assert all(k in doc[5].get_text() for k in ('0.5308','0.6159'))
    def divergence(a,b):
        return math.fsum(float(x)*math.log(float(x/y)) for x,y in zip(a,b,strict=True))
    t=[Fraction(x,100) for x in (49,49,2)]
    s=[Fraction(x,100) for x in (98,1,1)]
    first=[divergence(s,t),divergence(t,s)]
    assert [round(x,4) for x in first]==[.6334,1.5812]
    a,b=[Fraction(9,10),Fraction(1,10)],[Fraction(1,2)]*2
    second=[divergence(a,b),divergence(b,a)]
    assert [round(x/4,4) for x in second]==[.092,.1277]
    return dict(fixed=first,secondPrefix=second,weighted=[x/4 for x in second],
                relativeGain=float(Fraction(6159-5308,5308)))


def groups():
    with original('2605.22064v2') as doc:
        assert row(doc[9],289,410,540)==['89.73','72.67','83.14']
        assert '4,506' in doc[6].get_text() and '2,838' in doc[6].get_text()
    byId=defaultdict(set)
    byText=defaultdict(set)
    widths=Counter()
    languages=Counter()
    rows=[]
    for label,n in [('single',4506),('multi',2838)]:
        path=locate('.references/hunyuan-mt-code-v1/IFMTBench/data/test_'+label+'_constraint.jsonl')
        lines=path.read_bytes().splitlines()
        assert len(lines)==n
        for line in lines:
            r=json.loads(line)
            key,lang=r['md5'],r['instruction_lang']
            assert lang not in byId[key]
            byId[key].add(lang)
            byText[(r['origin_language'],r['target_language'],r['origin_text'])].add(key)
            widths[len(r['class'])]+=1
            languages[lang]+=1
            rows.append((key,lang,*[r[k] for k in ('origin_language','target_language','origin_text')]))
    counts=Counter(len(tags) for tags in byId.values())
    assert counts=={7:1028,6:8,5:3,4:8,3:6,2:7,1:21}
    assert len(byText)==1072 and sum(map(len,byText.values()))==len(byId)==1081
    assert len(rows)==7344 and widths=={1:4506,2:1582,3:1256}
    both=sum({'中文','西班牙语'}<=tags for tags in byId.values())
    assert both==languages['西班牙语']==1037 and languages['中文']==1081
    # Second count on the existing identifiers only. No inference about how they were minted.
    with sqlite3.connect(':memory:') as db:
        db.execute('create table pool (k,lang,src,tgt,text,primary key(k,lang))')
        db.executemany('insert into pool values (?,?,?,?,?)',rows)
        assert db.execute('select count(*) from (select distinct src,tgt,text from pool)').fetchone()[0]==1072
        assert db.execute('select count(*) from pool a join pool b using(k) where a.lang=? and b.lang=?',
                          ('中文','西班牙语')).fetchone()[0]==both
        assert dict(db.execute('select n,count(*) from (select k,count(*) n from pool group by k) group by n'))==counts
    mean=(Fraction('89.73')*4506+Fraction('72.67')*2838)/7344
    assert round(mean,2)==Fraction('83.14')
    return dict(ids=len(byId),exactTriples=len(byText),idSizes={str(k):counts[k] for k in sorted(counts)},
                languages=dict(languages),sharedChineseSpanish=both,groupDeficit=7*len(byId)-len(rows),
                classes={str(k):v for k,v in widths.items()},rowMean=float(mean),pairingExample=float(Fraction(44,1081)))


def scorer():
    z=import_module('lab_archive_20261228')
    name='156-reservation-translation'
    assert z.PIN== 'f674def797b188358f139dbf457398e29c9184ff'
    with TemporaryDirectory(prefix='aligned-mt-') as temp:
        w=Path(temp).resolve()
        archive=z.extract(w,name+'/scorer-package-v2',name+'/scorer-package-v2.zip')
        src='docs/public/'+archive['path']
        assert z.sha(blob(PIN,src))==archive['archive']
        cmd=['audit_entry.py','--inputs','inputs.jsonl','--truth','truth.jsonl','--responses','controls.jsonl','--out','scored']
        log=z.call(w,*cmd,stdlib=True)
        score=read(w/'scored/summary.json')['summary']
        print('controls',score,flush=True)
        assert score['total']==8 and score['missing']==1 and 'generator_imported' in log
        result=dict(archive=archive,program=digest(Path(z.__file__)),summary=score,details=digest(w/'scored/details.jsonl'))
    assert not Path(temp).exists()
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    checks=dict(wmt=wmt(),divergence=kl(),groups=groups(),scorer=scorer(),sources=checked,fitz=fitz.VersionBind)
    print(checks['groups'])
    save(SELF,PIN,ARTICLES,checks)
