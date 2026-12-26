"""Inventory public sharded files with bounded reads. Do not fetch tensor bodies or execute model code."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha1, sha256
import json
from math import prod
from pathlib import Path
import re
from time import sleep
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve()
VERSIONS = {
    'v35': ('Qwen/Qwen3.5-35B-A3B', '2508b2437e382c605eb0fc52b83f5545960f6b4a'),
    'dec04': ('Qwen/Qwen4-35B-A3B', '849378c8db0d4537b7c6731738147378729d8920'),
    'dec07': ('Qwen/Qwen4-35B-A3B', 'e45bb9529f2e6c3f4c2c91984926a3e1619f296d'),
    'v4': ('Qwen/Qwen4-35B-A3B', 'c93e56b88723044caa5fb44d752795e41f7a0cc8'),
    'fp8': ('Qwen/Qwen4-35B-A3B-FP8', '96ea0a8503cae69ab63ba4710bce595e50d2998e'),
}
ROOT = 'https://huggingface.co/'
INDEX = 'model.safetensors.index.json'
WIDTH = {'F32':4, 'BF16':2, 'I64':8, 'F8_E4M3':1, 'F8_E8M0':1, 'U8':1, 'F16':2}


def sha(b):
    return sha256(b).hexdigest()


def read(path, cap, span=None):
    headers={'Accept-Encoding':'identity'}
    if span:
        lo,hi,whole=span
        assert 0<=lo<=hi<whole and hi-lo+1==cap<=2500000
        headers['Range']=f'bytes={lo}-{hi}'
    for i in range(4):
        try:
            with urlopen(Request(ROOT+path,headers=headers),timeout=28) as f:
                if span:
                    if f.status!=206 or f.headers.get('Content-Range')!=f'bytes {lo}-{hi}/{whole}':
                        raise ValueError('Unexpected response for '+path.split('/')[-1])
                if int(f.headers.get('Content-Length','0'))>cap:
                    raise ValueError('Unexpected size')
                data=f.read(cap+1)
                if len(data)>cap or (span and len(data)!=cap):
                    raise ValueError('Unexpected transfer size')
                return data
        except (OSError,ValueError) as err:
            if i==3:
                raise RuntimeError(path.split('/')[-1],type(err).__name__,getattr(err,'code',None)) from None
            sleep(1+i*2)


def metadata(label):
    repo,rev=VERSIONS[label]
    doc=json.loads(read('api/models/'+repo+'/revision/'+rev+'?blobs=true',2000000))
    assert doc['sha']==rev and doc['id']==repo
    files={r['rfilename']:r for r in doc['siblings']}
    assert len(files)==len(doc['siblings'])
    return files,doc['safetensors']


def raw(label,files,name):
    repo,rev=VERSIONS[label]
    item=files[name]
    assert item['size']<=8500000 and 'lfs' not in item
    data=read(f'{repo}/raw/{rev}/{name}',item['size'])
    assert len(data)==item['size']
    assert sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==item['blobId']
    return data


def unique(pairs):
    values=dict(pairs)
    if len(values)!=len(pairs):
        raise ValueError('Repeated key')
    return values


def get_header(label,entry):
    repo,rev=VERSIONS[label]
    size=entry['size']
    name=entry['rfilename']
    assert size==entry['lfs']['size'] and re.fullmatch(r'model[.a-z0-9-]+\.safetensors',name)
    path=f'{repo}/resolve/{rev}/{name}'
    prefix=read(path,8,(0,7,size))
    n=int.from_bytes(prefix,'little')
    assert 2<=n<=2500000 and n+8<size
    body=read(path,n,(8,7+n,size))
    header=json.loads(body,object_pairs_hook=unique)
    header.pop('__metadata__',None)
    intervals=[]
    for key,t in header.items():
        first,last=t['data_offsets']
        assert 0<=first<last and all(type(x)==int and x>0 for x in t['shape'])
        assert last-first==WIDTH[t['dtype']]*prod(t['shape']), (name,key,t['dtype'])
        intervals.append((first,last))
    cursor=0
    for first,last in sorted(intervals):
        assert first==cursor
        cursor=last
    assert cursor+n+8==size
    return dict(file=name,bytes=size,prefixBytes=n+8,tensors=len(header),
                header=sha(prefix+body),listed=entry['lfs']['sha256']),header


def group(key):
    if key.startswith('mtp.'):
        return 'mtp'
    if key.startswith('model.visual.'):
        return 'vision'
    if '.ngram_embedding.' in key:
        return 'ngram'
    if '.ple.' in key:
        return 'other_ple'
    assert key.startswith(('model.language_model.','lm_head.')),key
    return 'rest'


def summarize(label,files,api):
    raw_index=raw(label,files,INDEX)
    index=json.loads(raw_index,object_pairs_hook=unique)
    names=index['weight_map']
    shards=sorted(set(names.values()))
    assert set(shards)=={k for k in files if k.endswith('.safetensors')}
    config=raw(label,files,'config.json')
    card=raw(label,files,'README.md')
    text=json.loads(config)['text_config']
    rows={}
    tensors={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(get_header,label,files[name]):name for name in shards}
        for f in as_completed(jobs):
            filename=jobs[f]
            rec,data=f.result()
            assert rec['file']==filename
            rows[filename]=rec
            assert not set(data).intersection(tensors)
            for key in data:
                assert names[key]==filename
            tensors.update(data)
            if len(rows)%5==0 or len(rows)==len(shards):
                print(label,len(rows),len(shards),flush=True)
    assert tensors.keys()==names.keys()
    counts,bytes_by_group,elements,types=Counter(),Counter(),Counter(),Counter()
    scale=Counter()
    samples={}
    for key,t in sorted(tensors.items()):
        g=group(key)
        n=prod(t['shape'])
        length=n*WIDTH[t['dtype']]
        counts[g]+=1
        bytes_by_group[g]+=length
        types[t['dtype']]+=n
        elements[g]+=n
        if key.endswith(('.weight_scale_inv','.weight_scale')):
            scale[t['dtype']]+=n
        if (key.endswith(('shard_0.weight','shard_127.weight','layer_multipliers','ngram_heads_offsets',
                          'ngram_heads_vocab_sizes','ngram_embedding.weight_scale')) or
                key in ('model.language_model.layers.3.self_attn.indexer.index_qk_proj.weight',
                        'model.language_model.embed_tokens.weight','lm_head.weight')):
            samples[key]=dict(shape=t['shape'],dtype=t['dtype'],file=names[key])
    total=sum(bytes_by_group.values())
    overhead=sum(r['prefixBytes'] for r in rows.values())
    combined=sum(r['bytes'] for r in rows.values())
    assert total+overhead==combined
    assert total==index['metadata']['total_size']
    layers=text['layer_types']
    indexers=sorted(int(k.split('.')[3]) for k in tensors if k.startswith('model.language_model.layers.')
                    and k.endswith('.self_attn.indexer.index_qk_proj.weight'))
    result=dict(repository=VERSIONS[label][0],revision=VERSIONS[label][1],index=sha(raw_index),config=sha(config),
                card=sha(card),files=[rows[k] for k in shards],total=total,stored=combined,prefix=overhead,
                listed=api,tensors=counts,elements=elements,byDtype=types,byGroup=bytes_by_group,
                scaleElements=scale,examples=samples,layout=Counter(layers),indexers=indexers,
                ngramShapes=sorted([list(k)+[v] for k,v in Counter(tuple(t['shape']) for k,t in tensors.items()
                        if re.search(r'\.ngram_embedding\.shard_\d+\.weight$',k)).items()]))
    print(label,total,dict(types),dict(bytes_by_group),result['ngramShapes'],flush=True)
    return result


def run():
    metadata_by_version={k:metadata(k) for k in VERSIONS}
    main=metadata_by_version['v4'][0]
    diffs={}
    for earlier in ('dec04','dec07'):
        files=metadata_by_version[earlier][0]
        assert set(files)==set(main)
        diffs[earlier]={name:[files[name].get('lfs',{}).get('sha256',files[name]['blobId']),
                              main[name].get('lfs',{}).get('sha256',main[name]['blobId'])]
                        for name in sorted(main) if files[name]!=main[name]}
    profiles={k:summarize(k,*metadata_by_version[k]) for k in ('v4','v35','fp8')}
    return dict(versions=VERSIONS,profiles=profiles,updates=diffs,scanner=sha(HERE.read_bytes()))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    report=run()
    content=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    target=HERE.with_suffix('.json')
    if target.exists():
        assert target.read_text('utf8')==content
    else:
        with target.open('x',encoding='utf8',newline='\n') as out:
            out.write(content)
