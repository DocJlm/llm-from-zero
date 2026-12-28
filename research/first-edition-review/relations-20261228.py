"""Compare relation weights, PDF table directions and pinned Lab153 examples."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,re,subprocess,tempfile
import fitz
from paper_inputs_20261228 import save,read,ROOT,verified,sha256,digest

PIN='85daab86f095ebd1828fd474d67e9c080439b11b'
SELF=Path(__file__).resolve()


def source(key):
    files=read(ROOT/'research/manifests/hunyuan-audio-primary-v1.json')['files']
    item,=[f for f in files if f['path'].endswith('/'+key+'-v1.pdf')]
    return verified(item['path'],item['sha256'])


def pairs():
    path=source('auk')
    with fitz.open(path) as doc:
        assert '10 or 20 candidate outputs' in ' '.join(doc[11].get_text().split())
        assert 'the set of rating relations present' in ' '.join(doc[12].get_text().split())
    order=[(1,0),(2,0),(2,1)]
    def weights(counts):
        # Compare explicit candidate pairs with the counts in the two denominators of Eq. 12.
        labels=[j for j,n in enumerate(counts) for _ in range(n)]
        groups=[[ (i,k) for i,k in product(range(len(labels)),repeat=2)
                  if (labels[i],labels[k])==rel] for rel in order]
        ws=[F(hi-lo,2) if group else F(0) for (hi,lo),group in zip(order,groups)]
        if not sum(ws):return None
        share=[w/sum(ws) for w in ws]
        n=[len(g) for g in groups]
        assert n==[counts[j]*counts[k] for j,k in order]
        per=[s/r if r else F(0) for s,r in zip(share,n)]
        assert sum(p*len(g) for p,g in zip(per,groups))==1
        if 0 in counts:assert max(share)==1
        else:assert share==[F(1,4),F(1,2),F(1,4)]
        return dict(counts=counts,pairs=n,relation=list(map(str,share)),perPair=list(map(str,per)),
                    pooled=list(map(str,[F(k,sum(n)) for k in n])))
    checks={}
    for total in (10,20):
        trials=[weights([a,b,total-a-b]) for a in range(total+1) for b in range(total-a+1)]
        assert trials.count(None)==3
        checks[str(total)]=len(trials)-3
    demo=weights([6,3,1])
    assert demo['perPair']==['1/72','1/12','1/12']
    assert weights([6,4,0])['perPair']==['1/24','0','0']
    return dict(pdf=digest(path),nonconstant=checks,demo=demo,missing=weights([6,4,0]))


def scores():
    path=source('foley')
    with fitz.open(path) as doc:
        page=' '.join(doc[5].get_text().split())
        abl=' '.join(doc[6].get_text().split())
        assert 'lower values indicate tighter temporal coherence' in ' '.join(doc[9].get_text().split())
    labels=['FoleyCrafter','V-AURA','Frieren','MMAudio (L-44.1kHz)','ThinkSound (w/o. CoT)','HunyuanVideo-Foley (ours)']
    numbers=re.compile(r'^\d+\.\d{2}(?:±\d+\.\d{2})?$')
    def compare(block,models,dirs):
        caption,data=block.split('Method ',1)
        head=data.split(models[0],1)[0]
        assert ''.join(re.findall('[↓↑]',head))==dirs
        columns=re.sub(r'\s+([↓↑])',r'\1',head).split()
        assert len(columns)==len(dirs)
        matrix=[]
        for name in models:
            _,data=data.split(name+' ',1)
            fields=data.split()[:len(columns)]
            assert len(fields)==len(columns) and all(numbers.match(x) for x in fields),fields
            matrix.append([F(x.split('±')[0]) for x in fields])
        win={}
        for key,col,dir_ in zip(columns,zip(*matrix),dirs):
            best=(min if dir_=='↓' else max)(col)
            win[key]=dict(value=f'{float(best):.2f}',models=[i for i,v in enumerate(col) if v==best])
        return matrix,win
    tables={}
    for j,key in enumerate(('Kling','VGGSound','MovieGen'),1):
        block=page.split('Table '+str(j)+':',1)[1]
        matrix,win=compare(block,labels,'↓↓↓↑↑↓↑↑↑↓↑' if j<3 else '↑↓↑↑↑↓↑↑↑↑')
        assert sum(5 in r['models'] for r in win.values())==(7,4,8)[j-1]
        tables[key]=win
        if j==2:
            assert [[float(matrix[i][k]) for k in (3,8,9)] for i in (3,5)]==[[21,.33,.47],[16.14,.36,.53]]
        if j==3:assert [float(matrix[i][6]) for i in (3,5)]==[.35,.33]
    variants=['MMDiT + UniDiT','MMDiT only','UniDiT only (Layer 8)','Layer 12','Layer 16']
    matrix,win=compare(abl.split('Table 7:',1)[1],variants,'↑↓↑↑↑↓↑')
    assert win['PC↓']==dict(value='2.74',models=[0,4]) and matrix[3][1]==F('2.84')
    return dict(pdf=digest(path),methods=labels,tables=tables,variants=variants,table7=win)


def examples():
    public='docs/public/labs/153-beat-preservation/'
    lab='labs/153-beat-preservation/'
    test='tests/audio-evidence.test.mjs'
    paths=[public,lab+'data-v1/video/',lab+'results/alignment-v1/results.json',
           *[lab+'results/recovery-v1/'+k+'-scores-v2/results.json' for k in ('timed','pooled')],
           'research/hunyuan-audio-formal-v1/interactive-reference.json',test,
           'docs/.vitepress/theme/data/beat-preservation-clock.json','docs/.vitepress/theme/utils/audio-evidence.mjs']
    def git(*args,**kw):
        return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT,**kw)
    names=git('ls-tree','-r','--name-only',PIN,'--',*paths).decode().splitlines()
    names=[n for n in names if not n.endswith('.zip')]
    assert all(n.isascii() and not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
    raw=git('cat-file','--batch',input=''.join(PIN+':'+n+'\n' for n in names).encode())
    with tempfile.TemporaryDirectory(prefix='foley-') as tmp:
        folder=Path(tmp).resolve()
        i=0
        for name in names:
            j=raw.index(b'\n',i)
            oid,kind,size=raw[i:j].split()
            assert kind==b'blob'
            i=j+1+int(size)
            content=raw[j+1:i]
            assert raw[i:i+1]==b'\n'
            i+=1
            out=folder/name
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(content)
        assert i==len(raw)
        result=subprocess.check_output(['node','--test','--test-reporter=tap',test],cwd=folder).decode()
        assert '# pass 6' in result and '# fail 0' in result and '# skipped 0' in result
        info=dict(files=len(names),test=digest(folder/test),passed=6,batch=sha256(raw).hexdigest())
    assert not folder.exists()
    return dict(info,released=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    checks=dict(auk=pairs(),foley=scores(),lab153=examples())
    save(SELF,PIN,['hunyuan-auk','hunyuan-foley'],checks)
    print(checks['auk'],checks['lab153'])
