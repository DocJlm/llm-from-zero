"""Replay the field selections in one frozen teaching export, with invented rows only."""
from hashlib import sha1,sha256
from io import BytesIO
import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

import yaml

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
NOTES=SELF.with_suffix('.jsonl')
PRIOR=SELF.with_name('datawhale-supplements-20261227.jsonl')


def read_workflow():
    note=json.loads(NOTES.read_bytes())
    old=json.loads(PRIOR.read_bytes().splitlines()[-1])
    assert old['status']=='partial' and note['status']=='full_text_read'
    assert all(note[k]==old[k] for k in ('repository','commit','path','blob_sha','bytes','sha256'))
    manifest=ROOT/'research/manifests'/(old['repository'].replace('/','--')+'.json')
    # The author's sparse checkout omits this table. Never populate it for a single lookup.
    raw=manifest.read_bytes() if manifest.is_file() else subprocess.check_output(
        ['git','--no-replace-objects','show','HEAD:'+manifest.relative_to(ROOT).as_posix()],cwd=ROOT)
    assert sha256(raw).hexdigest()=='f5651facf92aa68e033c459c4ff541340ef12077147bae5e81a45774d7478b70'
    version=json.loads(raw)
    assert version['commit']==old['commit'] and version['repository']==old['repository']
    ref,=[f for f in version['files'] if f['path']==old['path']]
    data=(ROOT/'.references'/old['repository']/old['path']).read_bytes()
    assert len(data)==ref['bytes']==old['bytes']
    assert sha256(data).hexdigest()==old['sha256']
    assert sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==ref['blob_sha']==old['blob_sha']
    with ZipFile(BytesIO(data)) as z:
        assert len(z.infolist())==2 and z.testzip() is None
        first,second=[z.read(item) for item in z.infolist()]
    assert [sha256(x).hexdigest() for x in (first,second)]==note['member_sha256']
    lines=second.splitlines(keepends=True)
    assert len(first.splitlines())==11 and len(lines)==1471
    assert lines[262:609]==lines[819:1166]
    main,flow=yaml.safe_load(first),yaml.safe_load(second)
    assert main['main']['id']==flow['id'] and main['main']['name']==flow['name']
    return flow


def values(node,key):
    items=node['parameters'][key]
    result={p['name']:p['input']['value'] for p in items}
    assert len(items)==len(result)
    return result


def compare():
    flow=read_workflow()
    start,end,model,*plugins=flow['nodes']
    assert len(plugins)==6 and len(flow['edges'])==13
    assert {r['type'] for r in plugins}=={'plugin'}
    assert all(n['parameters']['settingOnError']['retryTimes']==0 for n in plugins)
    refs=values(model,'node_inputs')
    conf=values(model,'llmParam')
    assert conf['enableChatHistory'] is False and conf['spCurrentTime'] is False
    assert model['parameters']['fcParam']['pluginFCParam']['pluginList'][0]['api_name']=='get_current_datetime'
    assert all(p['ref_node']!=start['id'] for p in refs.values())
    assert values(end,'node_inputs')['output']=={'ref_node':model['id'],'path':'output'}
    paths={}
    for n in plugins:
        bind,=[key for key,v in refs.items() if v['ref_node']==n['id']]
        key=refs[bind]['path']
        params=n['parameters']
        outputs=params['node_outputs']
        assert key in outputs
        arg=next(i for i in model['parameters']['node_inputs'] if i['name']==bind)['input']
        assert arg['items']==outputs[key]['items']
        paths[bind]=key
        other=set(outputs)-{key}
        if bind=='GitHub':
            assert other=={'incomplete_results','total_count'}
            assert values(n,'node_inputs')==dict(q='AI',per_page=10,sort='updated')
            props=arg['items']['properties']
            assert len(props)==80 and {'private','visibility','license','html_url','url'}<=props.keys()
            assert 'spdx_id' in props['license']['properties']
        elif bind=='arxiv':
            assert other=={'total','code','log_id','message','msg'}
            assert values(n,'node_inputs')==dict(count=5,search_query='AI',sort_by=2)
            assert set(arg['items']['properties'])=={'author','doi','id','link','published','summary','title'}
        else:
            assert bind in ('articles','articles1','articles2','articles3')
            assert set(values(n,'node_inputs'))=={'rss_url'} and not other and key=='articles'
    assert len(paths)==6 and paths['GitHub']==paths['arxiv']=='items'
    # A counterexample to recovering surrounding fields from the selected path.
    def selected(which,**row):
        return json.dumps(row[paths[which]],sort_keys=True).encode()
    repos=[{'full_name':'example/unit'+str(i)} for i in range(10)]
    papers=[{'id':str(i)} for i in [1,2,3,4,4]]
    a=dict(items=repos,total_count=10,incomplete_results=False)
    b=dict(a,incomplete_results=True)
    c=dict(a,total_count=100)
    assert a!=b and b!=c and c!=a
    assert selected('GitHub',**a)==selected('GitHub',**b)==selected('GitHub',**c)
    assert selected('arxiv',items=papers,total=5)==selected('arxiv',items=papers,total=27)
    assert len(papers)==5 and len({x['id'] for x in papers})==4
    assert selected('arxiv',items=[],message='empty')==selected('arxiv',items=[],message='failed')
    print('checked 2 members, 6 selected lists, 3 indistinguishable groups, 4 distinct paper ids')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    compare()
