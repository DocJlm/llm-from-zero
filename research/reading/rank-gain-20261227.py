"""Compare two reader ZIPs to the pinned trec_eval executable. No model or network."""
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations,combinations,product
from math import fsum,log2,isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
SITE=ROOT/'docs/public'
NIST='ba38899cbd4de0fb699b47f39b64ef1c107e4a5c'
G=('linear','exp2_minus_one')


def sha(raw):
    return sha256(raw).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def read(p):
    return json.loads(p.read_bytes())


def load(tmp,label,archive,prefix,source,entry,fixture):
    path='labs/'+archive+'/'+archive+'.zip'
    bundle=SITE/path
    h=digest(bundle)
    assert h+'  '+path in (SITE/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    directory=tmp/label
    directory.mkdir()
    details={}
    with ZipFile(bundle) as z:
        for leaf in (entry,fixture):
            key=archive+'/'+prefix+leaf
            assert z.namelist().count(key)==1
            b=z.read(key)
            assert b==(ROOT/'labs'/source/leaf).read_bytes()
            (directory/leaf).write_bytes(b)
            details[key]=sha(b)
    spec=spec_from_file_location('reader_'+label,directory/entry)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module,read(directory/fixture),dict(path=path,sha256=h,members=details)


def calculate(lab,g,order,k):
    lab.validate_math(dict(grades=g,ranking=list(order),cutoffs=[k]))
    result=lab.score_ranking(g,list(order),k)
    check={}
    for mode in G:
        gains={s:(r if mode=='linear' else 2**r-1) for s,r in g.items()}
        def dcg(items):
            return fsum(gains[x]/log2(i+2) for i,x in enumerate(items[:k]))
        actual=dcg(order)
        best=dcg(sorted(gains,key=gains.get,reverse=True))
        value=actual/best if best else None
        row=result['gain_results'][mode]
        assert (actual,best,value)==(row['dcg'],row['idcg'],row['ndcg'])
        check[mode]=value
    return check


def classify(table,cut):
    def sign(a,b):
        return 0 if isclose(a,b,rel_tol=0,abs_tol=1e-12) else (1 if a>b else -1)
    counts=Counter()
    matches=[]
    for a,b in combinations(table,2):
        s,t=(sign(table[a][cut][m],table[b][cut][m]) for m in G)
        key=('opposite' if s*t<0 else 'same' if s*t>0 else 'bothTie' if s==t else 'linearTie' if not s else 'expTie')
        counts[key]+=1
        if s*t<0 and set(a[:cut])==set(b[:cut]):matches.append([a,b])
    assert sum(counts.values())==276
    return dict(counts=dict(counts),sameSetReversals=matches)


def native(exe,tmp,label,rows):
    qrels=[]
    ranking=[]
    truth={}
    for i,(g,scores,expected) in enumerate(rows):
        q='q%04d'%i
        for doc,v in g.items():qrels.append(f'{q} 0 {doc} {v}')
        for rank,(doc,score) in enumerate(scores,1):
            ranking.append(f'{q} Q0 {doc} {rank} {score} lab')
        for k,target in expected.items():truth[q,k]=target
    gain=tmp/(label+'.qrels')
    run=tmp/(label+'.run')
    gain.write_bytes(('\n'.join(qrels)+'\n').encode())
    run.write_bytes(('\n'.join(ranking)+'\n').encode())
    cutoffs=sorted({k for q,k in truth})
    arg='ndcg_cut.'+','.join(map(str,cutoffs))
    result=subprocess.run([exe,'-q','-m',arg,gain.name,run.name],cwd=tmp,capture_output=True,timeout=45)
    assert result.returncode==0 and not result.stderr,(label,result.returncode,result.stderr[:200])
    normalized=result.stdout.replace(b'\r\n',b'\n')
    received={}
    overall={}
    for line in normalized.decode('ascii').splitlines():
        metric,q,shown=line.split()
        k=int(metric.removeprefix('ndcg_cut_'))
        if q=='all':
            assert k not in overall
            overall[k]=shown
        else:
            assert (q,k) not in received
            received[q,k]=shown
    assert received.keys()==truth.keys() and set(overall)==set(cutoffs)
    for key,v in truth.items():
        assert received[key]==format(v,'.4f'),(label,key,received[key],v)
    for k in cutoffs:
        avg=fsum(v for (q,j),v in truth.items() if k==j)/len(rows)
        assert overall[k]==format(avg,'.4f'),(label,avg,overall[k])
    return dict(label=label,queries=len(rows),cutoffs=cutoffs,compared=len(truth),averages=overall,
                qrels=digest(gain),run=digest(run),output=sha(normalized),
                first=[received['q0000',k] for k in cutoffs])


def run(folder):
    src=read(folder/'received.json')
    build=read(folder/'build.json')
    exe=folder/'trec_eval.exe'
    assert src['commit']==NIST and build['exe']==digest(exe)
    expected=(folder/'out.test').read_bytes().replace(b'\r\n',b'\n')
    assert build['same'] and build['code']==0 and build['result']==sha(expected)
    for name,d in src['contents'].items():assert digest(folder/name)==d
    with TemporaryDirectory(dir=folder,prefix='compare-') as d:
        tmp=Path(d)
        rag,cases,a=load(tmp,'rag','application-retrieval','labs/92-rag-evaluation/',
                         '92-rag-evaluation','evaluate.py','metric-cases.json')
        ticket,data,b=load(tmp,'ticket','code-file-retrieval','','173-code-file-retrieval','run.py','fixtures.json')
        seed,=[case for case in cases['cases'] if case['case_id']=='H01']
        grades=seed['grades']
        assert grades==dict(A=3,B=2,C=1,D=0)
        allOrders=[''.join(s) for s in permutations(sorted(grades))]
        table={s:{k:calculate(rag,grades,s,k) for k in [1,2,3,4]} for s in allOrders}
        counts={k:classify(table,k) for k in range(1,5)}
        assert counts[3]['sameSetReversals']==[['CDAB','DACB']]
        assert counts[3]['counts']==dict(opposite=20,same=252,linearTie=4)
        x,y='CDAB','DACB'
        transition=.5/(1/log2(3)-.5)
        assert 3<transition<7
        assert table[x][3]['linear']>table[y][3]['linear'] and table[x][3][G[1]]<table[y][3][G[1]]
        # The column called rank is deliberately assigned in alphabetical order.
        output=[]
        for mode in G:
            labels={k:v if mode=='linear' else 2**v-1 for k,v in grades.items()}
            rows=[]
            for s in allOrders:
                scores=[(doc,4-s.index(doc)) for doc in sorted(grades)]
                rows.append((labels,scores,{k:r[mode] for k,r in table[s].items()}))
            output.append(native(exe,tmp,mode,rows))
        # With all scores equal, the native comparator uses descending document IDs.
        tied={k:r[G[0]] for k,r in table['DCBA'].items()}
        output.append(native(exe,tmp,'equal_score',[(grades,[(doc,2) for doc in s],tied) for s in allOrders]))
        empty={k:0 for k in grades}
        assert all(v is None for v in calculate(rag,empty,'ABCD',3).values())
        output.append(native(exe,tmp,'no_gain',[(empty,list(zip('ABCD',[4,3,2,1])),{3:0.})]))
        # Compare the rounded binary scores in the deployed Lab173 code, after per-file pooling.
        files=sorted({c['file'] for c in data['chunks']})
        plain=[]
        rows=[]
        for query,width,fmt in product(data['queries'],[8,16],['float32','binary']):
            g={f:int(f in query['relevant']) for f in files}
            assert set(query['relevant'])<=set(files) and 1<=sum(g.values())<=2
            expected={}
            for k in [1,2,3]:
                out=ticket.evaluate(data['chunks'],query,width,fmt,k)
                order=out['files']
                assert set(order)==set(files) and len(order)==len(files)
                scores=calculate(rag,g,order,k)
                assert scores['linear']==scores[G[1]] and round(scores['linear'],8)==out['ndcg']
                expected[k]=scores['linear']
            plain.append(dict(query=query['id'],width=width,format=fmt,order=order,grades=g,scores=expected))
            rows.append((g,[(doc,len(order)-order.index(doc)) for doc in files],expected))
        assert len(rows)==12
        output.append(native(exe,tmp,'binary',rows))
        print(counts[3],output[-1]['compared'],sum(t['compared'] for t in output),flush=True)
    assert not tmp.exists()
    return dict(program=digest(SELF),native=NIST,smoke=build['result'],bundles=[a,b],grades=grades,
                scores=table,pairs=counts,transition=transition,checks=output,tickets=plain,
                temporaryReleased=True,model=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    result=run(Path(sys.argv[1]).resolve(strict=True))
    path=SELF.with_suffix('.json')
    if path.exists():
        assert read(path)==json.loads(json.dumps(result))
    else:
        with path.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
            f.write('\n')
