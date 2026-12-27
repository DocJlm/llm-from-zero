"""Audit the two frozen YAML members in memory. No plugin calls or workflow imports."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile
import yaml

SELF=Path(__file__).resolve()
NOTES=SELF.with_suffix('.jsonl')
MAPPING=[[196,215,174,193],[218,237,174,193],[240,259,174,193],[262,266,174,178],[497,501,429,433],[521,526,435,440],[614,618,174,178],[620,624,579,583],[715,746,615,646],[772,776,667,671],[790,802,685,697],[818,823,713,718],[824,1166,267,609],[1185,1189,667,671],[1203,1215,685,697],[1222,1238,175,191],[1239,1243,759,763],[1252,1285,1185,1218],[1287,1310,1220,1243],[1319,1352,1185,1218],[1354,1377,1220,1243],[1386,1419,1185,1218],[1421,1444,1220,1243]]


def check(file):
    note=json.loads(NOTES.read_bytes())
    old=SELF.with_name('datawhale-supplements-20261227.jsonl')
    earlier=json.loads(old.read_bytes().splitlines()[5])
    assert earlier['status']=='partial'
    assert all(note[k]==earlier[k] for k in ('repository','commit','path','bytes','blob_sha','sha256'))
    raw=file.read_bytes()
    assert len(raw)==note['bytes'] and sha256(raw).hexdigest()==note['sha256']
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==2 and not z.testzip()
        raw_meta,raw_flow=[z.read(name) for name in z.namelist()]
    assert sha256(raw_meta).hexdigest()=='f2627290626d261beb6f2ccd6ef0458a75f5d6fa31655936feb023e4c40523b4'
    assert sha256(raw_flow).hexdigest()=='943219f561e3c5f8733c85e0d71fc7ab174f11e8942db4347177366d18d3e824'
    lines=raw_flow.splitlines(keepends=True)
    assert len(raw_meta.splitlines())==11 and len(lines)==1471
    copies={}
    for a,b,c,d in MAPPING:
        assert a>172 and b-a==d-c and 1<=c<=d<a<=b<=len(lines)
        for dest,prior in zip(range(a,b+1),range(c,d+1),strict=True):
            assert dest not in copies and lines[dest-1]==lines[prior-1]
            copies[dest]=prior
    assert len(copies)==699 and len(MAPPING)==23
    expanded=[]
    for i,line in enumerate(lines,1):
        expanded.append(expanded[copies[i]-1] if i in copies else line)
    assert b''.join(expanded)==raw_flow
    meta=yaml.safe_load(raw_meta)
    flow=yaml.safe_load(raw_flow)
    assert str(meta['main']['id'])==str(flow['id']) and not meta['sub']
    start,end,llm,*plugins=flow['nodes']
    assert len(plugins)==6 and len(flow['edges'])==13
    assert 'USER_INPUT' in start['parameters']['node_outputs']
    params=llm['parameters']
    model={r['name']:r['input']['value'] for r in params['llmParam']}
    assert model['enableChatHistory'] is False
    requests={}
    selected={}
    for plugin in plugins:
        pid=plugin['id']
        request={r['name']:r['input']['value'] for r in plugin['parameters']['node_inputs']}
        assert all(type(v) in (int,str) for v in request.values())
        assert not any('{{' in str(v) for v in request.values())
        ref,=[r for r in params['node_inputs'] if r['input']['value']['ref_node']==pid]
        key=ref['input']['value']['path']
        fields=plugin['parameters']['node_outputs']
        assert ref['input']['items']==fields[key]['items']
        selected[ref['name']]=dict(path=key,other=sorted(set(fields)-{key}),
                                   items=len(fields[key]['items']['properties']))
        requests[ref['name']]=sorted(request)
        if ref['name']=='GitHub':
            assert request=={'q':'AI','per_page':10,'sort':'updated'}
            props=fields[key]['items']['properties']
            assert {'html_url','url','private','license','owner','full_name','score'}<=props.keys()
            assert 'html_url' in props['owner']['properties']
            assert 'spdx_id' in props['license']['properties']
        if ref['name']=='arxiv':
            assert request=={'count':5,'search_query':'AI','sort_by':2}
    assert set(re.findall(r'{{(.*?)}}',model['prompt']))==set(selected)
    assert selected['GitHub']['other']==['incomplete_results','total_count']
    assert set(selected['arxiv']['other'])=={'code','log_id','message','msg','total'}
    assert {item['input']['value']['ref_node'] for item in end['parameters']['node_inputs']}=={llm['id']}
    def sent(result):
        return result[selected['GitHub']['path']]
    samples=[dict(items=[],incomplete_results=False,total_count=0),
             dict(items=[],incomplete_results=True,total_count=0)]
    assert samples[0]!=samples[1] and sent(samples[0])==sent(samples[1])
    return dict(archive=note['sha256'],lines=len(lines),expandedFromPrior=len(copies),
        directlyInspected=len(lines)-len(copies),mapping=MAPPING,manifestLines=11,requests=requests,
        bindings=selected,sameListDifferentStatus=True,pluginCalls=0)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    result=dict(script=sha256(SELF.read_bytes()).hexdigest(),notes=sha256(NOTES.read_bytes()).hexdigest(),
                yaml=yaml.__version__,report=check(Path(sys.argv[1])))
    out=SELF.with_suffix('.json')
    if not out.exists():out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    assert result==json.loads(out.read_bytes())
    print(result['report']['bindings'])
