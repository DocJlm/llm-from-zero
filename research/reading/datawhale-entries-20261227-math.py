"""Recheck the twelve paths and five figures. Do not save or execute any upstream file."""
from fractions import Fraction
from importlib import import_module
import json
from pathlib import Path,PurePosixPath
import re
import struct
from urllib.parse import unquote

SELF=Path(__file__).resolve()
source=import_module('datawhale-sites-20261227')
SIDEBAR=SELF.with_name('datawhale-entries-20261227-sidebar.json')


def samples():
    # Projection of y=(1,3) on the span of (1,1).
    y=(1,3)
    prediction=(sum(y)//2,)*2
    residual=[a-b for a,b in zip(y,prediction)]
    assert residual==[-1,1] and sum(residual)==0
    # For a square with rows (1,0) and (0,-1), e2^T A e2 is negative.
    diagonal=(1,-1)
    assert diagonal[0]*diagonal[1]!=0 and diagonal[1]<0
    # Factor storage: absorb singular values into the first factor.
    budget=[dict(k=k,original=4*6,packed=(4+6)*k,separate=(4+6+1)*k) for k in [2,3]]
    assert budget[0]['packed']<24<budget[1]['packed']
    # The tangent of x^2 at zero vanishes. These equally likely inputs do not.
    inputs=[-1,1]
    mu=sum(inputs)//len(inputs)
    values=[x*x for x in inputs]
    linear=[mu**2+2*mu*(x-mu) for x in inputs]
    assert values==[1,1] and linear==[0,0]
    # One step along the negative gradient of x^2+100y^2.
    step=Fraction(9,1000)
    updated=[1-step*v for v in [2,200]]
    assert updated==[Fraction(491,500),Fraction(-4,5)]
    return dict(prediction=prediction,residual=residual,diagonal=diagonal,budget=budget,
                inputs=inputs,squares=values,tangent=linear,rate=str(step),after=list(map(str,updated)))


def inspect():
    prev=json.loads(SIDEBAR.read_bytes())['books']['math-for-ai']
    doc=source.files()['math-for-ai']
    assert prev['commit']==doc['commit']
    paths={r['path']:r for r in doc['files']}
    selected={}
    for item in prev['links']:
        if item['status']!='non_tutorial':continue
        p=item['path']
        assert item['blob']==paths[p]['blob_sha']
        body=source.load(doc,paths[p])
        source.verify(body,paths[p])
        entry=dict(bytes=len(body),sha256=source.sha(body),blob=item['blob'],previous=item['notes'],images=[])
        for link in re.findall('<img src="([^"]+)"',body.decode('utf-8-sig')):
            f=unquote(link)
            candidates=[str(PurePosixPath(p).parent/f),'docs/'+f]
            key,=[k for k in candidates if k in paths]
            raw=source.load(doc,paths[key])
            source.verify(raw,paths[key])
            assert raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR'
            entry['images'].append(dict(path=key,blob=paths[key]['blob_sha'],bytes=len(raw),sha256=source.sha(raw),
                                       size=struct.unpack('>II',raw[16:24])))
        selected[p]=entry
    assert len(selected)==12 and sum(len(r['images']) for r in selected.values())==5
    return dict(program=source.sha(SELF.read_bytes()),repository=doc['repository'],commit=doc['commit'],
                sidebar=source.sha(SIDEBAR.read_bytes()),entries=selected,calculations=samples())


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    result=inspect()
    dest=SELF.with_suffix('.json')
    if dest.exists():
        assert json.loads(dest.read_bytes())==json.loads(json.dumps(result))
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write('\n')
    print(sum(x['bytes'] for x in result['entries'].values()),result['calculations'])
