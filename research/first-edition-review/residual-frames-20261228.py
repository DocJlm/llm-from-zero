from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
from lab_archive_20261228 import PIN,source,extract,call,sha,save

SELF=Path(__file__).resolve()
from collections import Counter
import json
import numpy as np

LAB='142-music-hierarchy'


def rows(p):
    return list(map(json.loads,p.read_bytes().splitlines()))


def changes(folder):
    artifact=read(folder/'my-codebooks/quantization.json')
    learn=read(folder/'my-codebooks/codebooks.json')
    assert len(learn['books'])==8 and artifact['train_vectors']==32620
    counts=Counter()
    raised=Counter()
    sums=Counter()
    max_increase={}
    ties=Counter()
    worse_worlds=Counter()
    worlds=rows(folder/'my-data/worlds.jsonl')
    labels=rows(folder/'my-codebooks/codes.jsonl')
    assert len(worlds)==len(labels)==len(artifact['worlds'])==192
    for w,c,summary in zip(worlds,labels,artifact['worlds'],strict=True):
        assert w['id']==c['world_id']==summary['world_id'] and w['split']==c['split']==summary['split']
        assert c['world_sha256']==w['content_sha256'] and c['codebook_id']==learn['codebook_id']
        split=w['split']
        residual=np.array(w['features'])
        counts[split]+=len(residual)
        assert residual.shape==(summary['frames'],8)
        ids=np.array(c['codes'])
        for layer,centers in enumerate(learn['books'],1):
            key=(split,layer)
            before=np.einsum('ij,ij->i',residual,residual)/8
            options=np.array(centers)
            assert not np.any(np.all(options==0,axis=1))
            dist=np.stack([np.mean((residual-v)**2,axis=1) for v in options],axis=1)
            chosen=ids[:,layer-1]
            assert np.array_equal(np.argmin(dist,axis=1),chosen)
            residual=residual-options[chosen]
            after=np.einsum('ij,ij->i',residual,residual)/8
            assert abs(after.mean()-summary['layer_MSE'][layer-1])<1e-12
            difference=after-before
            raised[key]+=int((difference>1e-14).sum())
            ties[key]+=int((np.abs(difference)<=1e-14).sum())
            sums[key]+=float(after.sum())
            worse_worlds[key]+=int(after.mean()>before.mean()+1e-14)
            idx=int(np.argmax(difference))
            if float(difference[idx])>max_increase.get(key,{}).get('increase',0):
                max_increase[key]=dict(world=w['id'],frame=idx,code=int(chosen[idx]),before=float(before[idx]),
                    after=float(after[idx]),increase=float(difference[idx]),allMSE=dist[idx].tolist())
    assert counts['train']==32620
    return {split:dict(frames=count,layers=[
        dict(layer=l,meanMSE=sums[split,l]/count,raisedFrames=raised[split,l],ties=ties[split,l],
             raisedWorldMeans=worse_worlds[split,l],largestRise=max_increase.get((split,l))) for l in range(1,9)])
        for split,count in sorted(counts.items())}


def exercise(work):
    pack=extract(work,LAB,LAB+'/music-hierarchy-v1.zip',prefix=LAB+'/',keep=lambda p:Path(p).suffix in ('.py','.json','.jsonl'))
    hashes={}
    for script,name,old,args in (
        ('build-data','my-data','data-v1',[]),
        ('check-data','my-data-check','data-check-v1',['--data','my-data']),
        ('run-reference','my-reference','reference-v1',[]),
        ('resource-budget','my-budget','budget-v1',[]),
        ('fit-codebooks','my-codebooks','codebooks-v1',['--data','my-data']),
        ('check-codebooks','my-codebook-check','codebook-check-v1',['--data','my-data','--codebooks','my-codebooks']),
        ('check-model','my-model-check','model-check-v2',['--data','my-data','--codebooks','my-codebooks'])):
        print(script,flush=True)
        call(work,script+'.py',*args,'--output',name,stdlib=name in ('my-data','my-data-check','my-reference','my-budget'))
        manifest=lambda sub:{p.name:digest(p) for p in (work/sub).iterdir() if p.suffix in ('.json','.jsonl')}
        before=manifest(old)
        current=manifest(name)
        assert set(before)==set(current) and current,(script,list(before),list(current))
        hashes[name]=dict(current=current,identical=[p for p in sorted(current) if before[p]==current[p]])
        if old not in ('model-check-v2','codebook-check-v1'):
            assert before==current,script
    checks=read(work/'my-model-check/results.json')
    assert checks['passed'] and len(checks['checkpoint_negative_cases'])==18
    assert checks['longest_contiguous_updates_per_stage']==3
    measured=changes(work)
    for split,stats in measured.items():
        print(split,stats['frames'],[row['raisedFrames'] for row in stats['layers']],flush=True)
    return dict(pack=pack,hashes=hashes,stats=measured,parameters=checks['parameters'],calls=checks['calls'],
                modelChecks=len(checks['checks']),badCheckpoints=len(checks['checkpoint_negative_cases']),numpy=np.__version__)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='量化 核算-') as temp:result=exercise(Path(temp).resolve())
    assert not Path(temp).exists()
    save(SELF,['music-hierarchy'],result)
