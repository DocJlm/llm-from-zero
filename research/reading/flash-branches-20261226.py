"""Verify the three pinned manifests and selected non-weight files. No inference or network."""
from collections import Counter
from fractions import Fraction
from hashlib import sha1,sha256
import json
from pathlib import Path
import re

SELF=Path(__file__).resolve()
HERE=SELF.parents[2]/'.references/flash-branches-20261226'
IDS=['314113f8a7dadb388215396ba5fbee2c610a04d6',
     '08c8657f02291e11b6f6b63e0e16014f8e748518',
     '1589ebaad349c28fa53ee02584ff0b48c1728522']
NAMES=['config.json','inference/model.py','inference/config.json','encoding/encoding.py',
       'encoding/README.md','encoding/test_encoding.py','README.md','chat_template.jinja','LICENSE',
       'model.safetensors.index.json']
WEIGHTS=NAMES[-1]


def digest(body):
    return sha256(body).hexdigest()


def same_snapshot():
    descriptions=[]
    unique={}
    index=[]
    shards=[]
    for suffix,commit,count in zip(['','-1017','-1214'],IDS,[90,84,85],strict=True):
        raw=(HERE/('deepseek'+suffix+'.json')).read_bytes()
        meta=json.loads(raw)
        assert meta['id']=='deepseek-ai/DeepSeek-V4.1-Flash'+suffix
        assert meta['sha']==commit and meta['cardData']['license']=='mit'
        files={r['rfilename']:r for r in meta['siblings']}
        assert len(files)==len(meta['siblings'])==count
        selection={}
        for name in NAMES:
            row=files[name]
            oid=row['blobId']
            assert 'lfs' not in row and re.fullmatch(r'[a-f0-9]{40}',oid)
            body=(HERE/oid).read_bytes()
            assert len(body)==row['size'] and sha1(f'blob {len(body)}\0'.encode()+body).hexdigest()==oid
            unique[oid]=body
            selection[name]=dict(blob=oid,bytes=len(body),sha256=digest(body))
        def load(name):
            return unique[selection[name]['blob']]
        assert load('LICENSE').startswith(b'MIT License')
        config=json.loads(load('config.json'))
        text=config['text_config']
        assert text['num_hidden_layers']==json.loads(load('inference/config.json'))['n_layers']==40
        assert text['candidate_source_layer_id']==20 and text['index_topk']==512
        assert config['vision_config']['num_hidden_layers']==32
        idx=json.loads(load(WEIGHTS))
        assert idx['metadata']['total_size']==510286023000
        mapping=idx['weight_map']
        index.append(mapping)
        names={f'model-{n:05}-of-00048.safetensors' for n in range(1,49)}
        assert names==set(mapping.values())=={name for name in files if name.endswith('.safetensors')}
        items={name:dict(sha256=files[name]['lfs']['sha256'],bytes=files[name]['size']) for name in sorted(names)}
        assert all(row['bytes']==files[k]['lfs']['size'] for k,row in items.items())
        shards.append(items)
        assert len(mapping)==96085
        descriptions.append(dict(repository=meta['id'],commit=commit,paths=count,declared_license='mit',
               selected=selection,weight_map_count=len(mapping),tensor_bytes=idx['metadata']['total_size'],
               shards=len(items),listed_shard_bytes=sum(f['bytes'] for f in items.values()),
               lfs_inventory=digest(json.dumps(items,sort_keys=True).encode())))
    assert len(unique)==18
    identical=[name for name in NAMES if len({r['selected'][name]['blob'] for r in descriptions})==1]
    assert {'config.json','inference/model.py','inference/config.json','LICENSE'}<=set(identical)
    assert index[0]==index[1] and index[1].keys()==index[2].keys()
    assert len({v['sha256'] for group in shards for v in group.values()})==144
    earlier,newer=index[1:]
    moved=[k for k in earlier if earlier[k]!=newer[k]]
    suffixes=['attn.wo.bias','attn.wo.weight','attn.wqkv.bias','attn.wqkv.weight',
              'mlp.w1.weight','mlp.w2.weight','norm1.weight','norm2.weight']
    assert set(moved)=={f'vision.blocks.{block}.{s}' for block in range(32) for s in suffixes}
    assert Counter(earlier[k] for k in moved)=={'model-00001-of-00048.safetensors':256}
    for k in moved:
        n=int(k.split('.')[2])
        assert newer[k]==f'model-{n+3:05}-of-00048.safetensors'
    diff={k:v['bytes']-shards[1][k]['bytes'] for k,v in shards[2].items()}
    length_delta=dict(grow=sum(v>0 for v in diff.values()),equal=sum(v==0 for v in diff.values()),
                      shrink=sum(v<0 for v in diff.values()),total=sum(diff.values()))
    assert length_delta==dict(grow=32,equal=15,shrink=1,total=4632)
    doc=unique[descriptions[2]['selected']['README.md']['blob']].decode().splitlines()
    assert '| 61.1 | 39.2 |' in doc[46] and '| 46.5 | 11.3 |' in doc[47]
    assert 'Claude Code' in doc[54] and 'parallel tool calling' in doc[56] and 'authoritative' in doc[66]
    return dict(versions=descriptions,distinct_objects=len(unique),bytes=sum(map(len,unique.values())),
                identical=identical,names_moved=len(moved),vision_per_block=len(suffixes),
                length_change=length_delta,distinct_lfs_hashes=144,weights_downloaded=False)


def pages():
    kimi=(HERE/'kimi.html').read_bytes()
    deepseek=(HERE/'deepseek.html').read_bytes()
    assert '3.5 小时缩短到 1.8 小时' in kimi.decode() and b'2026-12-25' in kimi
    assert '10 个 K3.2 Flash' in kimi.decode() and '72 个场景' in kimi.decode()
    assert '未来几周内上线 API' in kimi.decode()
    assert b'parallel tool calls' in deepseek and b'v4.1_261214_perf_time_en.png' in deepseek
    data=json.loads((HERE/'browser.json').read_bytes())['data']
    assert data==[['elapsed',200,[3279,1380,1536,646]],['kimi-pages',200,[1600,2344,853,1250]]]
    times=[Fraction(35,10),Fraction(18,10)]
    saved=times[0]-times[1]
    return dict(article_sha256=dict(kimi=digest(kimi),deepseek=digest(deepseek)),
                rendered=[dict(label=name,size=size,sha256=digest((HERE/(name+'.png')).read_bytes()))
                          for name,status,size in data],
                demo=dict(hours=['3.5','1.8'],minutes_saved=int(saved*60),speedup=str(times[0]/times[1]),
                          fraction_saved=str(saved/times[0])),
                # Visual transcription of these four cells, not a common-harness evaluation.
                kimi_chart_tenths={'Terminal-Bench 4.1':[606,611],'Terminal-Bench-Science 0.1':[471,465]})


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    print(json.dumps(dict(program=digest(SELF.read_bytes()),model=same_snapshot(),articles=pages()),indent=2))
