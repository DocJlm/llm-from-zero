"""Read both DDP archives and recompute all 54 scalar derivatives from the original masks."""
from fractions import Fraction as F
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import ast
import json
import math
import re
import subprocess
import sys
import torch
from part11_proof import ROOT,read,digest,git,sha,save
from part12_parallel import PIN,lab,record,unpack,key,REPLAY

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/data-parallel-training.md'
TABLE=ROOT/'docs/.vitepress/theme/data/ddp-coordinate.json'
SHARES=ROOT/'docs/.vitepress/theme/data/rank-shares.json'
SMALL='docs/public/labs/rank-shares/rank-shares.zip'


def flat(state):
    values=[v for name in ('embedding.weight','head.weight','head.bias') for v in state[name]['values']]
    assert len(values)==54 and all(map(math.isfinite,values))
    return values


def near(a,b):
    assert math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-12+1e-10*abs(b),(a,b)


def contributions(cfg,case,rank,row,helper):
    n=case['global_valid_targets']
    weights=flat(row['initial_after_ddp'])
    assert weights==[(j%7-3)/16 for j in range(54)]
    assert flat(row['initial_before_ddp'])==[x+rank/8 for x in weights]
    assert not row['optimizer']['state'] and row['global_targets']==n
    assert row['local_targets']==case['rank_valid_targets'][rank]
    g=[0.]*54
    for t,micro in enumerate(row['microbatches']):
        idx=2*rank+t
        assert micro['row_indices']==[idx] and micro['no_sync']==(t==0) and micro['requires_grad']
        sample=cfg['rows_in_full_batch_order'][idx]
        mask=case['masks_in_full_batch_order'][idx]
        assert micro['mask']==[mask]
        logits=torch.tensor(micro['logits'],dtype=torch.float64,requires_grad=True)
        total,ce=helper(logits,torch.tensor([sample['y']]),torch.tensor([mask]))
        assert total.requires_grad and ce.shape==(1,3)
        for a,b in zip(ce.detach()[0].tolist(),micro['ce'][0]):near(a,b)
        near(float(total.detach()),micro['loss_sum'])
        near(float(total.detach())*2/n,micro['backward_loss'])
        for token,target,valid,saved in zip(sample['x'],sample['y'],mask,micro['logits'][0],strict=True):
            # y = W e + b. For a masked position, dloss/dy is zero.
            e=weights[4*token:4*token+4]
            scores=[weights[48+i]+sum(e[j]*weights[24+4*i+j] for j in range(4)) for i in range(6)]
            assert scores==saved
            terms=[math.exp(v-max(scores)) for v in scores]
            for i,z in enumerate(terms):
                d=(z/sum(terms)-int(target==i))*valid*2/n
                g[48+i]+=d
                for j,h in enumerate(e):
                    g[24+4*i+j]+=d*h
                    g[4*token+j]+=d*weights[24+4*i+j]
        if t==0:
            for a,b in zip(g,flat(micro['gradients_after_backward'])):near(a,b)
        else:assert flat(micro['gradients_after_backward'])==flat(row['gradients'])
    return g


def table(cfg,base,helper):
    data={}
    replay=read(REPLAY.with_name(REPLAY.name+'-72.json'))['result']
    for case in cfg['cases']:
        name=case['id']
        ref=read(base/f'reference-{name}.json')
        ranks=[read(base/f'rank-{i}-{name}.json') for i in range(2)]
        parts=[contributions(cfg,case,i,row,helper) for i,row in enumerate(ranks)]
        for role,row in zip(('reference','rank-0','rank-1'),[ref,*ranks]):
            for field in ('gradients','updated_parameters'):
                assert key(row[field])==replay['arrays'][role+'/'+name][field]
        rows=[]
        for j in range(54):
            def pair(field):return [flat(r[field])[j] for r in ranks]
            before=pair('initial_before_ddp')
            initial=pair('initial_after_ddp')
            first=[flat(r['microbatches'][0]['gradients_after_backward'])[j] for r in ranks]
            sync=pair('gradients')
            updated=pair('updated_parameters')
            reference=flat(ref['gradients'])[j]
            expected=flat(ref['updated_parameters'])[j]
            near(sum(g[j] for g in parts)/2,reference)
            for i in (0,1):
                near(sync[i],reference)
                near(updated[i],expected)
                near(initial[i]-.1*sync[i],updated[i])
            rows.append(dict(before=before,initial=initial,first=first,sync=sync,updated=updated,
                             reference=reference,expected=expected))
        data[name[0]]=rows
    assert data['B'][0]['sync']==[0,0] and data['B'][48]['sync'][1]>0
    assert data['B'][53]['sync'][1]<0
    return data


def shares():
    data=git(PIN,SMALL)
    assert sha(data)=='22ee22d341b6ad0a200931be0165506b1415e5481eee8b52939c2e25b423cac1'
    assert sha(data)+'  '+SMALL[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    saved=read(SHARES)
    with TemporaryDirectory(prefix='counts-') as tmp,ZipFile(BytesIO(data)) as z:
        top=Path(tmp).resolve()
        assert len(z.namelist())==len(set(z.namelist()))==11 and not z.testzip()
        for name in z.namelist():
            path=(top/name.removeprefix('rank-shares/')).resolve()
            assert name.startswith('rank-shares/') and path.is_relative_to(top) and not path.exists()
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(z.read(name))
        raw=read(top/'research/reading/rank-shares-20261211.json')
        assert raw['torch']=='2.7.1+cpu' and len(raw['cases'])==255 and raw['skipped']==['00000000']
        cmd=[sys.executable,'-B','-I','-S','labs/193-microbatch-reduction/rank_shares.py','11110000','--check']
        capture=json.loads(subprocess.check_output(cmd,cwd=top,timeout=120))
        for case in saved:
            bits=case['bits']
            if bits=='00000000':
                assert case['counts']==[0,0] and not case['rows']
                continue
            source=raw['cases'][bits]
            assert case['counts']==source['valid']
            for name,row in zip(('positions','batches','rank_mean_zero_if_empty'),case['rows'],strict=True):
                item=source['rules'][name]
                assert row['early']==[x[0] for x in item['no_sync']] and row['first']==item['grad'][0]
                denom=row['divisors']
                for index,d in enumerate(denom):
                    count=bits.count('1')
                    batches=[bits[j:j+2].count('1') for j in range(0,8,2)]
                    value={'positions':count,'batches':sum(x>0 for x in batches)*batches[index//2],
                           'rank_mean_zero_if_empty':2*case['counts'][index//4]}[name]
                    assert d==(value if bits[index]=='1' else 0)
                assert row['shares']==[str(sum((F(1,d) for d in denom[j:j+4] if d),F(0))) for j in (0,4)]
    assert not top.exists()
    return dict(path=SMALL,bytes=len(data),sha256=sha(data)),saved,capture['verify']


def samples():
    from torch.utils.data import DistributedSampler,DataLoader
    result={}
    for trim in (False,True):
        indices=[]
        used=[]
        for rank in range(2):
            sampler=DistributedSampler(range(5),num_replicas=2,rank=rank,shuffle=False,drop_last=trim)
            indices.append(list(sampler))
            used.append([int(v) for b in DataLoader(range(5),batch_size=2,sampler=sampler,drop_last=True) for v in b])
        assert indices==([[0,2],[1,3]] if trim else [[0,2,4],[1,3,0]])
        assert used==[[0,2],[1,3]]
        result[str(trim)]=[indices,used]
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert sys.version_info[:2]==(3,12) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    info,ref=record(72)
    code=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.S|re.M)
    assert len(code)==2
    env={}
    exec(code[0],env)
    tree=ast.parse(code[1])
    assert [n.name for n in tree.body if isinstance(n,ast.FunctionDef)]==['one_window']
    with unpack(72) as (top,_,_):
        folder=top/lab(72)
        result=table(read(folder/'config.json'),folder/'results/reference-linux-v1',env['masked_token_sum'])
    extra,old,verification=shares()
    if '--export' in sys.argv and not TABLE.exists():
        with TABLE.open('x',encoding='utf8',newline='\n') as out:
            out.write('{\n'+',\n'.join('  "'+k+'": [\n    '+',\n    '.join(json.dumps(x) for x in v)+'\n  ]' for k,v in result.items())+'\n}\n')
    assert read(TABLE)==result
    assert F(6+28,10)==F(17,5) and F(6+2+4,6)==2
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=result,scores=old,table=digest(TABLE),extra=extra,
                   shares=digest(SHARES),verification=verification,sampler=samples(),code=[sha(x.encode()) for x in code]))
