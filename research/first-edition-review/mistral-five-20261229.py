"""Check the two independent provenance paths in Large 4 and the assignment vs union counts in Nano/Flash."""
from hashlib import sha256,sha1
from itertools import combinations
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from argparse import ArgumentParser

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
DATA=ROOT/'research/manifests'
OUT=SELF.with_suffix('.json')
BASE='mistral-large4-20261229'
FIVE='mistral-five-20261229'
CODE='2c43ed3aacd2a3891531b3309b8288c808a7c192'
BLOBS={'configuration':'27d497a6efcac6b1815d99e4cd466897bba7a82d','modeling':'42de157450ccfae8cb9539c52069c6773e7c35da'}
SNIPPET="""def read_two(tokens, values):
    return [values[i] for i in tokens]

positions_16 = [0, 2]
positions_39 = [1, 2]
values_17 = [8, 4, 2]
values_35 = [5, 7, 1]

print(read_two(positions_16, values_17))
print(read_two(positions_39, values_35))
print(read_two(positions_16, values_35))
"""


def read(n):
    return json.loads((DATA/(n+'.json')).read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def source():
    from urllib.request import urlopen
    output={}
    path='src/transformers/models/mistral_large4/'
    for key,oid in BLOBS.items():
        url=f'https://raw.githubusercontent.com/huggingface/transformers/{CODE}/{path}{key}_mistral_large4.py'
        with urlopen(url,timeout=25) as response:
            raw=response.read(500_000)
        assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
        lines=raw.decode().splitlines()
        if key=='configuration':
            assert '"reuse_but_indexer"' in lines[210] and '"store"' in lines[215]
            assert 'kv_source_layers' in lines[205] and 'indexer_types' in lines[209]
        else:
            for i,txt in [(454,'reuse_but_indexer'),(492,'indexer_types'),(538,'shared_kv_states'),
                          (556,'not self.is_kv_shared_layer'),(566,'self.expand_kv'),
                          (581,'prev_topk_indices'),(893,'prev_topk_indices=topk_indices')]:
                assert txt in lines[i-1]
        output[key]=dict(commit=CODE,git=oid,size=len(raw),sha256=digest(raw))
    return output


def owners(large):
    last=None
    traces=[]
    for layer,(kv,choice) in enumerate(zip(large['kv'],large['indexer'],strict=True)):
        if choice=='full':
            last=layer
        assert last is not None and choice in ('full','shared')
        assert kv<=layer and large['kv'][kv]==kv
        assert (layer==kv)==(layer in large['probes']['wkv_a_with_mqa.weight'])
        assert (last==layer)==(layer in large['probes']['indexer.wq_b.weight'])
        assert layer in large['probes']['wkv_b.weight']
        traces.append([layer,last,kv])
    assert len(traces)==72
    assert [traces[i] for i in [7,17,18,35,37,38,39,71]]==[
        [7,7,7],[17,16,17],[18,16,18],[35,35,35],[37,36,37],[38,36,38],[39,39,35],[71,71,35]]
    return traces


def experiment():
    output=subprocess.check_output([sys.executable,'-I','-B','-S','-c',SNIPPET]).decode().splitlines()
    assert output==['[8, 2]','[7, 1]','[5, 1]']
    large=read(BASE)
    samples=[]
    for entry in read(FIVE)['models']:
        k=entry['selected']
        size=entry['latent']*entry['hidden']*2
        slot_bytes=size//2+size//32
        assert slot_bytes*entry['routed']*entry['arithmetic']['layers']==entry['arithmetic']['routedBytes']
        for overlap in range(k+1):
            left=set(range(k))
            right=set(range(k-overlap,2*k-overlap))
            assert len(left&right)==overlap
            samples.append(dict(model=entry['name'],overlap=overlap,calls=len(left)+len(right),
                                unique=len(left|right),bytes=slot_bytes*len(left|right)))
    # Enumerate every ordered pair of two-of-eight selections in the course exercise.
    sets=[set(v) for v in combinations(range(8),2)]
    counts=[sum(len(a&b)==i for a in sets for b in sets) for i in [0,1,2]]
    assert counts==[420,336,28] and sum(counts)==784
    return dict(manifests={k:digest((DATA/(k+'.json')).read_bytes()) for k in [BASE,FIVE]},
                trace_columns=['layer','selector','compressed_kv'],traces=owners(large),
                program=digest(SELF.read_bytes()),example=digest(SNIPPET.encode()),outputs=output,
                overlap=samples,lab162_pairs=counts,modelInference=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    cli=ArgumentParser()
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    report=experiment()
    report['transformers']=source() if args.fetch else json.loads(OUT.read_bytes())['transformers']
    data=(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode()
    if args.write:
        assert args.fetch
        OUT.write_bytes(data)
    assert OUT.read_bytes()==data
    print(len(report['traces']),len(report['overlap']),report['lab162_pairs'],report['outputs'])
