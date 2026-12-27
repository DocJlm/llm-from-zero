"""Read the fixed OLMo 7B configuration path. No upstream code execution or persistent source copy."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import read,HERE,digest
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import ast
f=import_module('remaining-model-files-20261227')
def retrieve():
 group=read(f.LIST)['items'][8]
 proof=read(f.SELF.with_suffix('.json'))
 assert proof['input']==digest(f.LIST) and proof['driver']==digest(f.SELF)
 assert group['repo']=='allenai/OLMo-core'
 def fetch(pair):
  k,t=pair
  rec=next(x for x in proof['records'] if x['path']==t['path'] and x['group']==21)
  raw=f.blob(group['repo'],t[k])
  assert sha256(raw).hexdigest()==rec[k]
  return (k,t['path'].split('/')[-1]),raw.decode('utf8')
 with ThreadPoolExecutor(max_workers=3) as pool:
  files=dict(pool.map(fetch,[(k,t) for k in ('old','later') for t in group['entries'] if t['path'].endswith(('/block.py','/residual_stream.py','/config.py'))]))
 assert len(files)==6
 return group,files

from itertools import product
from math import sqrt
import json
import sys

SELF=Path(__file__).resolve()


def method(tree,owner,name):
    c,=[v for v in tree.body if isinstance(v,ast.ClassDef) and v.name==owner]
    return next(v for v in c.body if isinstance(v,ast.FunctionDef) and v.name==name)


def verify(files,key):
    cfg,block,residual=[ast.parse(files[key,path]) for path in ('config.py','block.py','residual_stream.py')]
    c2=method(cfg,'TransformerConfig','olmo2_7B')
    c3=method(cfg,'TransformerConfig','olmo3_7B')
    assert "block_name=kwargs.pop('block_name', TransformerBlockType.reordered_norm)" in ast.unparse(c2)
    assert 'cls.olmo2_7B(' in ast.unparse(c3) and 'block_name' not in ast.unparse(c3)
    build=method(cfg,'TransformerBlockConfig','build')
    arm,=[n for n in ast.walk(build) if isinstance(n,ast.If)
          and ast.unparse(n.test)=='self.name == TransformerBlockType.reordered_norm']
    assert ast.unparse(arm.body[0])=='return ReorderedNormTransformerBlock(**kwargs)'
    constructor=method(block,'TransformerBlock','__init__')
    args=constructor.args
    defaults={a.arg:ast.unparse(t) for a,t in zip(args.args[::-1],args.defaults[::-1])}
    defaults.update({a.arg:ast.unparse(t) for a,t in zip(args.kwonlyargs,args.kw_defaults) if t is not None})
    assert defaults['dropout']=='0.0'
    assert defaults['attention_residual_alpha']==defaults['feed_forward_residual_alpha']=='1.0'
    special=method(block,'ReorderedNormTransformerBlock','forward')
    base=method(block,'TransformerBlock','forward')
    actual=[ast.unparse(n) for n in special.body[-2:]]
    assert actual==['h = self.attention_residual_stream(x, self.attention_norm(self.attention(x, **kwargs)))',
                   'return self.feed_forward_residual_stream(h, self.feed_forward_norm(self.feed_forward(h)))']
    assert 'self.attention(self.attention_norm(x), **kwargs)' in ast.unparse(base)
    forward=method(residual,'ResidualStream','forward')
    assert ast.unparse(forward.body[-1])=='return torch.add(residual, self.dropout(x), alpha=self.alpha)'
    drop=key=='later'
    assert ('drop_mask=drop_mask' in ast.unparse(base))==drop
    assert 'drop_mask' not in ast.unparse(special)
    assert ('masked_dropout' in ast.unparse(build))==drop
    if drop:
        guard,=[n for n in build.body if isinstance(n,ast.If) and 'masked_dropout' in ast.unparse(n.test)]
        assert guard.lineno<arm.lineno and isinstance(guard.body[0],ast.Raise)
        assert ast.unparse(guard.test)=='self.masked_dropout and self.name != TransformerBlockType.default'
        assert 'if self.masked_dropout > 0.0 and self.training:' in ast.unparse(forward)
        sample=ast.unparse(method(residual,'ResidualStream','_masked_dropout'))
        assert 'keep_prob.unsqueeze(-1).broadcast_to(x.shape)' in sample
        assert 'torch.empty_like(x).bernoulli_(keep_prob)' in sample and 'multiplier / keep_prob' in sample
    return dict(ranges={k:[n.lineno,n.end_lineno] for k,n in (
        ('preset2',c2),('preset3',c3),('chooser',build),('default',base),('reordered',special),('add',forward))},
        reordered=sha256(ast.dump(special).encode()).hexdigest(),maskedTrainingInDefaultBlock=drop)


def exercise():
    x=(3,4)
    def add(x,y):
        return tuple(a+b for a,b in zip(x,y,strict=True))
    def norm(x):
        r=sqrt(sum(i*i for i in x)/len(x))
        return tuple(a/r for a in x)
    def branch(x):return (2*x[0],x[1])
    rows={'branchNormalized':add(x,norm(branch(x))),
          'inputNormalized':add(x,branch(norm(x))),
          'sumNormalized':norm(add(x,branch(x)))}
    assert len(set(rows.values()))==3
    # A separate dropout example. One selected token, two coordinates, survival probability 1/2.
    outcomes=[add(x,(4*a,8*b)) for a,b in product([0,1],repeat=2)]
    tied=[outcomes[0],outcomes[-1]]
    mean=lambda rows:tuple(sum(c)/len(c) for c in zip(*rows,strict=True))
    assert mean(outcomes)==mean(tied)==add(x,(2,4))
    assert outcomes.count(x)/len(outcomes)==.25 and tied.count(x)/len(tied)==.5
    return dict(order=rows,elementwise=outcomes,wholeToken=tied,commonMean=mean(outcomes))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    group,files=retrieve()
    rows={k:verify(files,k) for k in ('old','later')}
    assert rows['old']['reordered']==rows['later']['reordered']
    data=dict(program=digest(SELF),inputs=digest(f.SELF.with_suffix('.json')),
              refs={k:group[k] for k in rows},checked=rows,python=sys.version.split()[0],
              sourceBytes=sum(len(v.encode()) for v in files.values()),example=exercise(),executedUpstream=False)
    print(rows,data['example'])
    with SELF.with_suffix('.json').open('x',encoding='utf8') as out:
        json.dump(data,out,indent=2)
        out.write('\n')
