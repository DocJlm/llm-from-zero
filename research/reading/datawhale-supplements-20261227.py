"""Check six previously unindexed files against the pinned upstream manifests. No workflow execution."""
from collections import Counter
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]


def shape(entry):
    result={'type':entry['type']}
    if 'properties' in entry:
        result['properties']={k:shape(v) for k,v in entry['properties'].items()}
    if 'items' in entry:
        result['items']=shape(entry['items'])
    return result


def verify(files):
    import yaml
    notes=[json.loads(row) for row in HERE.with_suffix('.jsonl').read_bytes().splitlines()]
    assert len(notes)==len(files)==6
    for row,data in zip(notes,files,strict=True):
        manifest=ROOT/'research/manifests'/(row['repository'].replace('/','--')+'.json')
        doc=json.loads(manifest.read_bytes())
        assert (doc['repository'],doc['commit'])==(row['repository'],row['commit'])
        entry,=[f for f in doc['files'] if f['path']==row['path']]
        assert len(data)==entry['bytes']==row['bytes']
        assert sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==row['blob_sha']==entry['blob_sha']
        assert sha256(data).hexdigest()==row['sha256']
    lengths=[len(b.decode().splitlines()) for b in files[:-1]]
    assert lengths==[3,1,1,1,3]
    assert Counter(r['status'] for r in notes)=={'full_text_read':4,'non_tutorial':1,'partial':1}
    with ZipFile(BytesIO(files[-1])) as z:
        assert len(z.namelist())==2
        raw=[z.read(k) for k in z.namelist()]
        names={k:sha256(v).hexdigest() for k,v in zip(z.namelist(),raw)}
    assert list(names.values())==['f2627290626d261beb6f2ccd6ef0458a75f5d6fa31655936feb023e4c40523b4',
                                  '943219f561e3c5f8733c85e0d71fc7ab174f11e8942db4347177366d18d3e824']
    meta,flow=map(yaml.safe_load,raw)
    assert meta['main']['name']==flow['name'] and str(meta['main']['id'])==str(flow['id'])
    assert flow['mode']=='chatflow' and not meta['sub']
    nodes=flow['nodes']
    index={node['id']:node for node in nodes}
    assert len(index)==len(nodes)==9
    start,end,llm,*tools=nodes
    assert [n['type'] for n in nodes]==['start','end','llm']+['plugin']*6
    expected={(start['id'],n['id']) for n in tools}|{(n['id'],llm['id']) for n in tools}|{(llm['id'],end['id'])}
    assert len(flow['edges'])==13 and {(r['source_node'],r['target_node']) for r in flow['edges']}==expected
    def args(entries):
        return {s['name']:s['input']['value'] for s in entries}
    params=llm['parameters']
    configs=args(params['llmParam'])
    question=configs['prompt']
    inputs=params['node_inputs']
    assert len(inputs)==6 and {r['name'] for r in inputs}==set(re.findall(r'\{\{(\w+)\}\}',question))
    assert {r['input']['value']['ref_node'] for r in inputs}=={n['id'] for n in tools}
    checked={}
    for r in inputs:
        value=r['input']['value']
        target=index[value['ref_node']]
        other=target['parameters']['node_outputs'][value['path']]
        assert shape(r['input'])==shape(other),r['name']
        props=other['items']['properties']
        checked[r['name']]=len(props)
        if r['name']=='arxiv':
            assert set(props)=={'author','doi','id','link','published','summary','title'}
            assert all(s in question and s not in props for s in ['arxiv_title','arxiv_link'])
            assert str(args(target['parameters']['node_inputs'])['count'])=='5'
    assert sorted(checked.values())==[3,3,3,3,7,80]
    assert args(end['parameters']['node_inputs'])=={'output':{'ref_node':llm['id'],'path':'output'}}
    assert params['node_outputs']['output']['type']=='string'
    return dict(lengths=lengths,archive=names,nodes=len(index),edges=len(expected),fields=checked,
                dateOption=configs['spCurrentTime'],pluginRuns=0,modelRuns=0)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    base=Path(sys.argv[1])
    notes=[json.loads(row) for row in HERE.with_suffix('.jsonl').read_bytes().splitlines()]
    print(verify([(base/row['repository']/row['path']).read_bytes() for row in notes]))
