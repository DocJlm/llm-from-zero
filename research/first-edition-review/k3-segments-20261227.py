"""Test only the fixed K3 content helpers and ordinary text BPE. No weights or image processing."""
import ast
import base64
from dataclasses import dataclass
from hashlib import sha256,sha1
from importlib import import_module,metadata
from pathlib import Path
from typing import Any,Optional
import tiktoken
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
TEXTS=import_module('model-texts-20261227')
REPORT=TEXTS.SELF.with_suffix('.json')
OLD=ROOT/'research/manifests/kimi-k3-hf-source.json'
BPE='b6c497a7469b33ced9c38afb1ad6e47f03f5e5dc05f15930799210ec050c5103'
FILES={'old':'49ff03305fdc4be26867972788d36150b67f8a9e852e62bb7959d87482223676',
       'later':'cdcc0a2bea8d7cd2035e03da923e0bedce441b2129c5f108fcacf22ba8e3228e'}
ITEMS=('EncodeSegment','_ImagePromptState','_segment','_text','_append_text','_render_content_segments')


def ordinary(row):
    name='tokenization_kimi.py'
    token,=[r for r in read(OLD)['files'] if r['path']==name]
    src=ROOT/token['cache']
    raw=src.read_bytes() if src.exists() else TEXTS.download(token['url'],token['bytes'])
    assert sha256(raw).hexdigest()==token['sha256']=='f28ea66e2d862a2a5814970b2ce40c2f7d8296ff09aed90a7e7def689b906944'
    parsed=ast.parse(raw)
    expr,=[n.value for n in ast.walk(parsed) if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='pat_str']
    assert isinstance(expr,ast.Call) and expr.func.attr=='join' and expr.func.value.value=='|'
    pattern='|'.join(ast.literal_eval(expr.args[0]))
    source='https://huggingface.co/api/models/'+row['repo']+'/revision/'
    import json
    names=['tiktoken.model',name]
    common=None
    for key in FILES:
        listing=json.loads(TEXTS.download(source+row[key]+'?blobs=true',1_000_000))
        assert listing['sha']==row[key]
        entries={e['rfilename']:e for e in listing['siblings'] if e['rfilename'] in names}
        assert set(entries)==set(names)
        if common is not None:assert common==entries
        common=entries
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==common[name]['blobId']
    info=common[names[0]]
    assert info['lfs']['sha256']==BPE and info['size']==2795286
    url='https://huggingface.co/'+row['repo']+'/resolve/'+row['old']+'/'+names[0]
    data=TEXTS.download(url,info['size'])
    assert sha256(data).hexdigest()==BPE
    pairs=[line.split() for line in data.splitlines() if line]
    tokens={base64.b64decode(a,validate=True):int(b) for a,b in pairs}
    assert len(tokens)==len(pairs)==163584 and sorted(tokens.values())==list(range(len(tokens)))
    enc=tiktoken.Encoding('K3-text-only',pat_str=pattern,mergeable_ranks=tokens,special_tokens={})
    return enc,dict(url=url,seen=common,ordinaryTokens=len(tokens),source=token['sha256'])


def helpers(side):
    path=TEXTS.CACHE/'12'/side/'encoding_k3.py'
    info=read(REPORT)['pairs']['12/encoding_k3.py'][side]
    src=path.read_bytes() if path.exists() else TEXTS.download(info['url'],info['size'])
    assert sha256(src).hexdigest()==info['sha256']==FILES[side]
    tree=ast.parse(src)
    parts=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ITEMS]
    assert tuple(n.name for n in parts)==ITEMS
    marker,=[n.value.value for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='IMAGE_PLACEHOLDER']
    # Only these reviewed definitions from the two exact hashes. No model module, imports or top-level calls.
    env=dict(__name__=__name__,Any=Any,Optional=Optional,dataclass=dataclass,IMAGE_PLACEHOLDER=marker)
    exec(compile(ast.Module(body=parts,type_ignores=[]),'<selected K3 helpers>','exec'),env)
    def split(content):
        state=env['_ImagePromptState'](['[图1]'] if isinstance(content,list) and any(
            part['type']=='image' for part in content) else [])
        arg=content if side=='old' else {'content':content}
        seq=env['_render_content_segments'](arg,state)
        state.assert_consumed()
        return [(x.text,x.allow_special) for x in seq]
    return split,{node.name:[node.lineno,node.end_lineno] for node in parts}


def main():
    row=read(TEXTS.LIST)['records'][12]
    assert row['repo']=='moonshotai/Kimi-K3' and row['old']==read(OLD)['revision']
    enc,sources=ordinary(row)
    funcs={k:helpers(k) for k in FILES}
    tests=[('北','京'),('大','模型'),('note','book'),('人','工智能'),('模','型'),('大','A')]
    trials=[]
    for a,b in tests:
        parts=[dict(type='text',text=v) for v in (a,b)]
        for shape,content in [('plain',a+b),('adjacent',parts),('image',[parts[0],{'type':'image'},parts[1]])]:
            runs={}
            for k,(split,_) in funcs.items():
                segments=split(content)
                ordinary_text=[val for val,special in segments if not special]
                if shape=='image':
                    assert segments==[(a,False),('[图1]',True),(b,False)]
                elif shape=='adjacent' and k=='old':
                    assert segments==[(a,False),(b,False)]
                else:
                    assert segments==[(a+b,False)]
                pieces=[enc.encode_ordinary(val) for val in ordinary_text]
                assert all(enc.decode(ids)==s for ids,s in zip(pieces,ordinary_text,strict=True))
                runs[k]=dict(parts=[v for v,_ in segments],textIds=pieces)
            changed=sum(runs['old']['textIds'],[])!=sum(runs['later']['textIds'],[])
            assert changed==(shape=='adjacent' and (a,b) not in [('大','模型'),('大','A')])
            trials.append(dict(text=a+b,kind=shape,changed=changed,outputs=runs))
    assert trials[1]['outputs']['old']['textIds']==[[1637],[2333]]
    assert trials[1]['outputs']['later']['textIds']==[[3372]]
    record=dict(program=digest(SELF),inputs=digest(REPORT),directory=digest(TEXTS.LIST),tokenizer=sources,
                versions={k:row[k] for k in FILES},ranges={k:v[1] for k,v in funcs.items()},
                runtime=metadata.version('tiktoken'),trials=trials,changed=sum(t['changed'] for t in trials),
                imageTokensEncoded=False,modelLoaded=False)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,record)
    assert read(out)==record
    for r in trials:
        if r['kind']=='adjacent':print(r['text'],[out['textIds'] for out in r['outputs'].values()])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
