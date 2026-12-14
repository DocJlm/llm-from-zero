"""Check small numerical examples from the quantization and attention figures on CPU."""
from fractions import Fraction
from itertools import permutations
from math import exp, fsum
from pathlib import Path
import struct
import sys

import systems_detached_media as cache
from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, digest

REPO = 'datawhalechina/llm-deploy'
PRIOR = 'd9ee620541ef87a25317dee6009ae4d5b286de20e14caabe9502a2e5e797dfe5'
LAB70 = ROOT/'labs/70-attention-tiles'
LAB77 = ROOT/'labs/77-affine-quantization'
sys.path[:0] = [str(LAB70),str(LAB77)]
import mechanisms as tiles
import affine_quantization as quant


def bits():
    sign = lambda u: -(u&127) if u&128 else u
    twos = lambda u: int.from_bytes(bytes([u]),'big',signed=True)
    assert sign(0b10110001)==twos(0b11001111)==-49
    assert sign(128)==0 and twos(128)==-128
    assert twos(0b00110001)/16==3.0625
    bits = int.from_bytes(struct.pack('>f',0.265625),'big')
    assert bits==(125<<23)+(1<<19)
    return dict(f32=hex(bits), add_ratio=90/3, float_vs_int_mult=37/2, int_mult=31/2)


def compressed():
    # Read from the displayed, already rounded numbers. Use hundredths throughout.
    w = [209,-98,148,9,5,-14,-108,212,-91,192,0,-103,187,0,153,149]
    centers = [-100,0,150,200]
    index = [min(range(4),key=lambda i:abs(x-centers[i])) for x in w]
    assert index == [3,0,2,1,1,1,0,3,0,3,1,0,3,1,2,2]
    table = struct.pack('<4f',*(a/100 for a in centers))
    packed = bytes(sum(i<<(2*(3-j)) for j,i in enumerate(index[k:k+4])) for k in range(0,16,4))
    raw = packed+table
    assert len(raw)==20
    unwrapped = [(b>>s)&3 for b in raw[:4] for s in [6,4,2,0]]
    assert unwrapped==index
    codebook = [round(struct.unpack_from('<4f',raw,4)[i]*100) for i in unwrapped]
    scale = Fraction(107,100)
    q = [quant.encode(Fraction(x,100),scale,-1,-2,1) for x in w]
    assert q==[1,-2,0,-1,-1,-1,-2,1,-2,1,-1,-2,1,-1,0,0]
    affine = [100*quant.decode(i,scale,-1) for i in q]
    def errors(restored, observed):
        err = [x-r for x,r in zip(w,restored,strict=True)]
        assert err==observed
        return dict(max_abs=float(max(map(abs,err))/100),
                    mse=float(sum(e*e for e in err)/160000))
    first = errors(codebook,[9,2,-2,9,5,-14,-8,12,9,-8,0,-3,-13,0,3,-1])
    second = errors(affine,[-5,9,41,9,5,-14,-1,-2,16,-22,0,4,-27,0,46,42])
    return dict(packed_bytes=len(packed), table_bytes=len(table), ratio=64/len(raw),
                codebook=first, affine=second, step=str(scale), zero=-1)


def vectors(xs):
    n = len(xs)
    return dict(q=[[1]], k=[[x] for x in xs],
                v=[[int(i==j) for i in range(n)] for j in range(n)],
                q_documents=[0], k_documents=[0]*n, key_valid=[True]*n,
                q_positions=[n-1],k_positions=list(range(n)),query_block=1)


def compare(xs):
    # Reconstruct the two-block concatenation in chapter 10.3, line 39.
    data = vectors(xs)
    left,right = xs[:2],xs[2:]
    m1,m2 = max(left),max(right)
    m = max(m1,m2)
    a,b = exp(m1-m),exp(m2-m)
    f1 = [exp(x-m1) for x in left]
    f2 = [exp(x-m2) for x in right]
    denominator = a*sum(f1)+b*sum(f2)
    candidate = [y/denominator for y in [*(a*v for v in f1),*f2]]
    corrected = [y/denominator for y in [*(a*v for v in f1),*(b*v for v in f2)]]
    ref = tiles.dense_forward(data,tiles.new_stats())['probabilities'][0]
    assert abs(fsum(ref)-1)<1e-14
    def distance(p):
        return max(abs(x-y) for x,y in zip(p,ref,strict=True))
    assert distance(corrected)<1e-14
    assert (distance(candidate)<1e-14)==(m2>=m1)
    if m1>m2:
        assert fsum(candidate)>1
    err = []
    for size in range(1,len(xs)+1):
        for reverse in [False,True]:
            for shift in [-1000,0,1000]:
                out = tiles.tiled_forward(data,tiles.new_stats(),size,reverse,shift)['output'][0]
                err.append(distance(out))
    assert max(err)<1e-14
    return dict(scores=xs,omitted_factor=b,observed_mass=round(fsum(candidate),12),
                corrected_mass=round(fsum(corrected),12),wrong=distance(candidate)>=1e-14,
                tests=len(err),within_tolerance=True)


def blocks():
    # Four slots. Both branches initially share the prefix, including its unfinished block.
    pool = {7:[1,2,3,4],1:[5,6,7]}
    first,second = [7,1],[7,1]
    pool[3] = pool[1].copy()
    first[-1] = 3
    pool[first[-1]].append(8)
    pool[second[-1]].append(80)
    def contents(path):
        return [n for i in path for n in pool[i]]
    assert contents(first)==list(range(1,9))
    assert contents(second)==list(range(1,8))+[80]
    assert first[0]==second[0] and first[1]!=second[1]
    assert len({*first,*second})==3
    return dict(one=first,two=second,distinct_blocks=len(pool),slots=12,slots_without_sharing=16)


if __name__=='__main__':
    with cache.detached():
        batch = ImageBatch(__file__,'handy-ollama-editor-20261214',PRIOR,range(1140,1159),repo=REPO)
        assert 'by-nc-sa/4.0' in batch.document(r'README\.md')
        src = batch.document(r'docs/chapter10/chapter10_3\.md').splitlines()
        assert '防止出现负数' in src[36] and '*f1, f2)' in src[38]
        cases = [compare(x) for x in permutations([1,2,3,4])]
        assert len(cases)==24 and sum(c['wrong'] for c in cases)==12
        assert sum(c['tests'] for c in cases)==576
        pins = {p.name:digest(p.read_bytes()) for p in map(Path,[tiles.__file__,quant.__file__,cache.__file__])}
        proof = dict(files=pins,bits=bits(),quantization=compressed(),split=cases,branches=blocks(),
                     prior_figure_ratios=dict(traffic=40.3/4.4,time=41.7/7.3),gpu_run=False)
        batch.finish(proof,expected_unique=19)
