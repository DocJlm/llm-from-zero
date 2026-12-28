"""Recheck the book's independent scoring exercise and two published evaluation descriptions."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from tempfile import TemporaryDirectory
import ast,fitz,re
from paper_inputs_20261228 import ROOT,read,verified,blob,save,digest
import lab_archive_20261228 as z

PIN='cc81915714554cfa33ad6fa3379e92afe20afe3e'
SELF=Path(__file__).resolve()


def methods(name,key,n,needles):
    candidates=read(ROOT/('research/manifests/'+name+'.json'))
    row,=[r for r in candidates if r['cache'].endswith('/'+key+'.pdf')]
    paper=verified(row['cache'],row['sha256'])
    with fitz.open(paper) as doc:
        text=' '.join(doc[n-1].get_text().split())
        assert all(v in text for v in needles)
    return dict(file=key,sha256=digest(paper),page=n,url=row['resolved_url'])


def study():
    sub='42-gemini-evaluation'
    prefix='model-family-experiments/'
    with TemporaryDirectory(prefix='eval-book-') as tmp:
        folder=Path(tmp).resolve()
        ident=z.extract(folder,sub,'model-family-experiments/model-family-experiments.zip',prefix=prefix,
                        keep=lambda name:name.startswith(prefix+'labs/'+sub+'/'))
        assert ident['archive']==z.sha(blob(PIN,'docs/public/'+ident['path']))
        lab=folder/'labs'/sub
        result=z.call(folder,'labs/'+sub+'/checks.py',stdlib=True)
        tests=int(re.search(r'Ran (\d+) tests?',result)[1])
        assert result.strip().endswith('OK') and tests>0
        z.call(folder,'labs/'+sub+'/run_lab.py','--output','labs/'+sub+'/results/my-run.json',stdlib=True)
        ref=read(lab/'results/reference-v3.json')
        new=read(lab/'results/my-run.json')
        py=[d.pop('python') for d in (ref,new)]
        assert ref==new
        module=ast.parse((lab/'fixtures.py').read_text('utf8'))
        scores,=[ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign)
                 and getattr(n.targets[0],'id',None)=='PARTIAL_ATTEMPTS']
        assert scores==[[0,.5,1],[.5,.5,.5],[0,0,0],[1,0,0]]
        columns=[sum(map(F,col))/4 for col in zip(*scores)]
        assert columns==[F(3,8),F(1,4),F(3,8)]
        best=sum(F(max(r)) for r in scores)/4
        assert best==F(5,8)==new['partial']['oracle_best_partial_score']
        assert max(sum(F(scores[i][j]) for i,j in enumerate(p))/4 for p in product(range(3),repeat=4))==best
        assert sum(columns)/3==F(1,3)
        pack=dict(archive=ident,tests=tests,python=py,columns=list(map(str,columns)),best=str(best),
                  ref=digest(lab/'results/reference-v3.json'),result=digest(lab/'results/my-run.json'))
    assert not Path(tmp).exists()
    return pack


def counts():
    kept,revised,dropped=668,1143,689
    assert kept+revised==1811 and kept+revised+dropped==2500
    good=1000
    valid=[F(good-i,1811) for i in range(dropped+1) if 0<=good-i<=1811]
    assert len(valid)==690 and min(valid)==F(311,1811) and max(valid)==F(1000,1811)
    return [str(min(valid)),str(max(valid))]


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    methods38=methods('gemini-current-cards-supplement','gemini-3-8-flash-methodology',3,
                      ['maxed over 3 runs','partial score','500','1,811','668','1143','689'])
    report37=methods('gemini-methods-fsf','gemini-3-7-flash-fsf',37,['74 tasks','27%','20%','47%'])
    checks=dict(methods=methods38,report=report37,reader=digest(Path(z.__file__)),
                study=study(),bounds=counts(),released=True)
    print(checks['study'],checks['bounds'])
    save(SELF,PIN,['gemini-3'],checks)
