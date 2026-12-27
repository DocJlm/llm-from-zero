"""Check the printed dimensions by their action on a word contrast, plus the real download examples."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
SOURCE='571c3928713edbb1911936b1d077eaf2d610face'
ARCHIVES={'latent-index':'fc369ac6dadac0972182028c99afac2df82ab42db068e70d09ee2a1f8fa97168',
          'ranked-documents':'840b1cfec7800c9759494505e6ada7063524e8efa110584a3cb467054b4e9095'}
LAB=Path('labs/199-latent-index')
PAGES={'docs/zh-cn/papers/latent-index.md':'d53c387fcc103733e7ff9ce630c09485963419d0ff759d3db02df40e9aeb4c26',
       'docs/zh-cn/labs/latent-index.md':'fdc0010a2f784b46ddcbf35fa47b25b366771fab5f7b19c6880c5bd677a1d866'}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def projected(source):
    # Each nonzero word count was checked against Tables 2 and the original appendix matrix.
    X=np.zeros((12,9))
    for row,columns in enumerate([[1,4],[1,3],[1,2],[2,3,5],[2,3,4,4],[2,5],[2,5],[3,4],[2,9],
                                  [6,7,8],[7,8,9],[8,9]]):
        for j in columns:X[row,j-1]+=1
    assert np.array_equal(X,source['counts'])
    T,S,Dt=np.linalg.svd(X,full_matrices=False)
    assert T.shape==(12,9) and Dt.shape==(9,9) and S[-1]>.36
    P=T@T.T
    E=np.eye(12)
    diff=E[5]-E[6]
    assert np.max(abs(T.T@T-np.eye(9)))<1e-12
    assert np.max(abs(Dt.T@Dt-np.eye(9)))<1e-12
    assert np.linalg.norm(P@P-P)<1e-12 and np.linalg.norm(P@X-X)<1e-12
    assert np.linalg.norm(P@diff)<1e-12 and np.array_equal(X.T@diff,np.zeros(9))
    assert abs(np.trace(P)-9)<1e-12 and abs(np.linalg.norm(P-E)**2-3)<1e-12
    query=E[0]+E[2]
    def cos(q,documents):
        return (q@documents)/(np.linalg.norm(q)*np.linalg.norm(documents,axis=0))
    original=cos(query,X)
    scored=cos(T.T@query,T.T@X)
    rebuilt=(T[:,:2]*S[:2])@Dt[:2]
    aligned=np.sign(T[10,1])*Dt[1,2]
    assert abs(aligned+.12731206)<1e-7 and abs(rebuilt[10,2]+.145641)<1e-6
    assert abs(original[0]-2/np.sqrt(6))<1e-12 and original[0]<.85<scored[0]<.9
    assert np.max(abs(original*np.linalg.norm(query)/np.linalg.norm(P@query)-scored))<1e-12
    assert np.argsort(-original).tolist()==np.argsort(-np.round(scored,12)).tolist()
    assert np.max(abs(scored-source['runs'][-1]['scores']))<1e-12
    return dict(T=list(T.shape),trace=float(np.trace(P)),differenceNormSquared=float(np.linalg.norm(P-E)**2),
                identityError=float(np.linalg.norm(T.T@T-np.eye(9))),
                corpusResidual=float(np.linalg.norm(P@X-X)),contrastLength=float(np.linalg.norm(diff)),
                contrastResidual=float(np.linalg.norm(P@diff)),queryLength=float(np.linalg.norm(query)),
                projectedLength=float(np.linalg.norm(P@query)),queryResidual=float(np.linalg.norm(query-P@query)),
                firstCosine=[float(original[0]),float(scored[0])],
                c3Second=float(aligned),graphC3=float(rebuilt[10,2]))


def run(cache):
    assert all(digest(ROOT/k)==h for k,h in PAGES.items())
    assert digest(cache/'lsi.pdf')=='4294b950191dfc9c2ce577f4094b7b35fc4bead925d7249ede8aa7c6ff080df1'
    folder=Path('research/reading')
    script=folder/'lsi-collections-20261212.py'
    cross=ROOT/folder/'lsi-crosscheck-20261212.py'
    with TemporaryDirectory() as name:
        tmp=Path(name)
        for key,h in ARCHIVES.items():
            path='docs/public/labs/latent-index/'+key+'.zip'
            data=(ROOT/path).read_bytes() if (ROOT/path).is_file() else subprocess.check_output(
                ['git','--no-replace-objects','show',SOURCE+':'+path],cwd=ROOT)
            assert sha256(data).hexdigest()==h
            with ZipFile(BytesIO(data)) as z:
                assert not z.testzip() and len(z.infolist())==7
                z.extractall(tmp)
        def call(where,*args):
            return subprocess.check_output([sys.executable,'-B','-X','utf8',*args],cwd=where,
                            env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'))
        toy=tmp/'latent-index'/LAB
        large=tmp/'ranked-documents'
        data=json.loads((toy/'observed.json').read_bytes())
        check=projected(data)
        def hits(*options):
            text=call(toy,'replay.py',*options).decode('utf8')
            return [s.split()[0] for s in text.splitlines() if s.strip().endswith('yes')]
        default=hits()
        assert default==['c1','c2','c3','c4','c5']
        assert hits('--rank','3')==hits('--rank','2','--threshold','0.95')==['c1','c3','c4']
        assert hits('--rank','9')==[] and hits('--rank','9','--threshold','0.85')==['c1']
        call(toy,'latent_index.py','--out','fresh.json')
        assert hits('--input','fresh.json')==default
        def read_task(*args):
            return json.loads(call(large,LAB/'compare_rankings.py','--cache',cache,*args))
        first=read_task('--collection','MED','--query','1','--depth','5')
        changed=read_task('--collection','CISI','--query','11','--dimensions','100')
        assert set(first['row']['kept'])=={15,513}
        assert len(changed['row']['term_hits'])==3 and len(changed['row']['projected_hits'])==6
        assert changed['row']['lost']==[1089] and set(changed['row']['gained'])=={1095,1098,372,1099}
        repeat=tmp/'rerun.json'
        call(large,script,'--cache',cache,'--out',repeat)
        assert digest(repeat)==digest(large/script.with_suffix('.json'))==digest(ROOT/script.with_suffix('.json'))
        target=tmp/'checked.json'
        call(large,cross,cache,repeat,'--out',target)
        report=json.loads(target.read_bytes())
        assert sum(r['top_ten_positions'] for r in report['collections'].values())==3250
        shape={k:{j:r['hits_at_10'] for j,r in value['results'].items()} for k,value in
               json.loads(repeat.read_bytes())['collections'].items()}
    assert not Path(name).exists()
    return dict(input=SOURCE,pages=PAGES,archives=ARCHIVES,pdf=digest(cache/'lsi.pdf'),
                test=digest(SELF),direct=digest(cross),numpy=np.__version__,python=sys.version.split()[0],
                matrix=check,collections=report,totals=shape,queries=[first,changed])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    source=Path(sys.argv[1]).resolve(strict=True) if len(sys.argv)>1 else ROOT/'.references/lsa-20261212'
    report=run(source)
    dest=SELF.with_suffix('.json')
    if not dest.exists():dest.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    assert report==json.loads(dest.read_bytes())
    print(report['matrix'],report['totals'])
