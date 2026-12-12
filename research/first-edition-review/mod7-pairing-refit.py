"""Run the optional five-seed workflow from the browser download; keep this rerun separate."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

LAB=Path('labs/29-gpt-early')
NAME='mod7-pairing'
META=read(HERE/(NAME+'-bundle.json'))


def rerun(archive,python,work):
    root=work.resolve()
    assert digest(archive)==META['sha256']==digest(ROOT/META['archive'])
    with ZipFile(archive) as pack:
        assert pack.testzip() is None and len(pack.namelist())==len(META['members'])
        for name,h in META['members'].items():
            path=root/name
            assert path.resolve().is_relative_to(root)
            path.parent.mkdir(exist_ok=True,parents=True)
            with path.open('xb') as f:
                f.write(pack.read(NAME+'/'+name))
            assert digest(path)==h
            if name!='START.txt':
                assert digest(ROOT/name)==h

    def run(*args):
        p=subprocess.run([python,'-B','-I','-X','utf8',*args],capture_output=True,cwd=root,timeout=1200)
        if p.returncode:
            raise RuntimeError(p.stderr.decode('utf8','replace')[-1000:])
        return p.stdout.decode('utf8')

    out=root/'my-five'
    sub=LAB/'pairing'
    print(run(LAB/'mod7/fit.py','--out',out),flush=True)
    print(run(sub/'predict.py',out,'my-scores.json','--own-training'),flush=True)
    log=run(sub/'check.py','my-scores.json')
    run(LAB/'mod7/review.py',out)
    data=read(root/'my-scores.json')
    ref=read(root/sub/'observed.json')
    assert not data['original_checkpoints'] and ref['original_checkpoints']
    assert data['ids']==ref['ids'] and data['plan']==ref['plan']
    result=[]
    for a,b in zip(ref['results'],data['results'],strict=True):
        assert a['seed']==b['seed'] and b['before']==b['after']
        seed=str(b['seed'])
        receipt=read(out/seed/'receipt.json')
        old=read(root/LAB/'mod7/reference'/seed/'receipt.json')
        assert receipt['steps']==2000 and receipt['before']==b['before']
        changes=0
        peak=0
        for r,s in zip(a['logits'],b['logits'],strict=True):
            changes+=r.index(max(r))!=s.index(max(s))
            peak=max(peak,max(abs(x-y) for x,y in zip(r,s,strict=True)))
        result.append(dict(seed=b['seed'],retrained=receipt,
            same_initial=receipt['init_sha256']==old['init_sha256'],same_final=a['before']==b['before'],
            same_trace=receipt['losses_sha256']==old['losses_sha256'],changed_predictions=changes,
            max_abs_score_delta=peak))
    return dict(zip=digest(archive),checker=digest(Path(__file__)),setup=read(out/'setup.json'),
                original_setup=read(root/LAB/'mod7/reference/setup.json'),runs=result,log=log.splitlines(),
                same_pairing_scores=all(a['logits']==b['logits'] for a,b in zip(ref['results'],data['results'])),
                new_observation_sha256=digest(root/'my-scores.json'),evaluation_rows=900)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    archive,python=map(lambda s:Path(s).resolve(strict=True),sys.argv[1:3])
    with TemporaryDirectory(dir=archive.parent) as folder:
        result=rerun(archive,python,Path(folder))
    write(Path(__file__).with_suffix('.json'),result)
    print(result['same_pairing_scores'],sum(r['changed_predictions'] for r in result['runs']))
