"""Independent checks for Qwen4 tables, paths, header deltas and the two published token sequences."""
from ast import literal_eval
from base64 import b64decode
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import re

scan=import_module('qwen4-shards-20261227')
HERE=Path(__file__).resolve()
REPORT=scan.HERE.with_suffix('.json')


def vocab(key,files):
    name='tiktoken.model'
    repo,rev=scan.VERSIONS[key]
    entry=files[name]
    raw=scan.read(f'{repo}/resolve/{rev}/{name}',entry['size'])
    assert len(raw)==entry['size'] and scan.sha(raw)==entry['lfs']['sha256']
    rows={}
    for line in raw.splitlines():
        key0,value=line.split()
        item=int(value)
        assert item not in rows
        rows[item]=b64decode(key0,validate=True)
    assert len(rows)==len(set(rows.values()))==248044
    assert set(rows)==set(range(len(rows)))
    return raw,rows


def sequences(main,quant):
    b,ordinary=vocab('v4',main)
    q,small=vocab('fp8',quant)
    assert ordinary==small and b!=q and b.replace(b'\r\n',b'\n')==q
    assert len(b)-len(q)==b.count(b'\r\n')==248044
    paths=['README-tokenizer.md','tokenizer_config.json','encoding_qwen4.py']
    blobs={k:scan.raw('v4',main,k) for k in paths}
    assert all(main[k]['blobId']==quant[k]['blobId'] for k in paths)
    cfg=json.loads(blobs['tokenizer_config.json'])
    controls={int(k):v['content'].encode() for k,v in cfg['added_tokens_decoder'].items()}
    assert not ordinary.keys()&controls.keys() and controls[248068]==b'<think>'
    doc=blobs['README-tokenizer.md'].decode().splitlines()
    def fragment(first,last):
        ids=[]
        pieces=[]
        for line in doc[first-1:last]:
            i,token=line.split(maxsplit=1)
            ix=int(i)
            piece=literal_eval(token).encode()
            assert (ordinary[ix] if ix in ordinary else controls[ix])==piece
            ids.append(ix)
            pieces.append(piece)
        return ids,pieces
    left,a=fragment(50,85)
    right,bits=fragment(178,214)
    assert len(left)==36 and len(right)==37
    assert left[:27]==right[:27] and left[-6:]==right[-6:]
    assert all(v in ordinary for v in left[27:30]+right[27:31])
    assert left[27:30]==[361,26003,29] and right[27:31]==[220,13314,741,29]
    assert b''.join(a[27:30])==b''.join(bits[27:31])==b' <think>'
    assert left[-1]==right[-1]==248068 and b''.join(a)==b''.join(bits)
    return dict(hashes={k:scan.sha(v) for k,v in blobs.items()},vocab=[scan.sha(b),scan.sha(q)],
                rawBytes=[len(b),len(q)],entries=len(ordinary),rendered=scan.sha(b''.join(a)),
                lengths=[len(left),len(right)],segments=[left[27:30],right[27:31]],control=left[-1])


def check():
    src=json.loads(REPORT.read_bytes())
    assert src['scanner']==scan.sha(scan.HERE.read_bytes())
    p=src['profiles']
    for profile in p.values():
        assert profile['total']==sum(profile['byGroup'].values())
        assert profile['total']==sum(n*scan.WIDTH[k] for k,n in profile['byDtype'].items())
        assert profile['stored']==sum(t['bytes'] for t in profile['files'])
        assert profile['prefix']==sum(t['prefixBytes'] for t in profile['files'])
        assert profile['stored']==profile['total']+profile['prefix']
        assert sum(profile['tensors'].values())==sum(t['tensors'] for t in profile['files'])
        assert profile['layout']=={'linear_attention':30,'full_attention':10}
        assert Counter(profile['listed']['parameters'])+Counter(profile['scaleElements'])==Counter(profile['byDtype'])
    assert not p['v35']['indexers']
    for label in ['v4','fp8']:
        x=p[label]
        assert x['indexers']==list(range(3,40,4))
        assert x['ngramShapes']==[[1250028,128,128]]
        assert x['listed']['total']==56823261843
    diff=p['v4']['total']-p['v35']['total']
    ngram=1250028*128*128*2
    assert ngram==p['v4']['byGroup']['ngram']
    assert p['fp8']['byGroup']['ngram']==ngram//2+2
    assert p['fp8']['scaleElements']=={'BF16':1,'F32':2015232}
    fp8extra=p['fp8']['total']-p['v4']['total']//2
    # The baseline halves every byte count. Each retained I64 adds 8 - 4, not 8 - 1.
    assert fp8extra==3325241968+35*4+2015232*4+2
    return dict(extra=diff,table=ngram,rest=diff-ngram,fp8AboveHalf=fp8extra,
                headers=sum(x['prefix'] for x in p.values()))


def run():
    arithmetic=check()
    src=json.loads(REPORT.read_bytes())
    main=scan.metadata('v4')[0]
    quant=scan.metadata('fp8')[0]
    early=scan.metadata('dec04')[0]
    printed=sequences(main,quant)
    names=json.loads(scan.raw('v4',main,scan.INDEX))['weight_map']
    assert src['updates']['dec07'].keys()=={'README.md'}
    changed=set(src['updates']['dec04'])-{'README.md'}
    assert changed=={v for k,v in names.items() if k.startswith('mtp.')} and len(changed)==3
    rows=[]
    for filename in sorted(changed):
        old,old_header=scan.get_header('dec04',early[filename])
        new,now=scan.get_header('v4',main[filename])
        assert new==next(x for x in src['profiles']['v4']['files'] if x['file']==filename)
        assert old_header==now and old['listed']!=new['listed']
        count=sum(k.startswith('mtp.') for k in now)
        assert 0<count<len(now)
        rows.append(dict(file=filename,mtp=count,other=len(now)-count,oldHeader=old['header'],
                         sameHeaderBytes=old['header']==new['header']))
    return dict(source=scan.sha(REPORT.read_bytes()),code=scan.sha(HERE.read_bytes()),
                arithmetic=arithmetic,text=printed,mixed=rows)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    data=run()
    target=HERE.with_suffix('.json')
    if target.exists():
        assert json.loads(target.read_bytes())==data
    else:
        with target.open('x',encoding='utf8',newline='\n') as out:
            json.dump(data,out,ensure_ascii=False,indent=2)
            out.write('\n')
    print(data['arithmetic'],data['mixed'])
