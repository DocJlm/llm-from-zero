"""Read exports as data only. No imports into the services, network calls or side effects."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import re
from zoneinfo import ZoneInfo

import yaml

import hello_agents_sources as refs
import systems_detached_media as cache
from systems_image_batch import ImageBatch

PRIOR = 'a6ede49bed339f90fde37d8858e76514ad4d7d73acc075a3ba7bdf537dfe1535'


def graph(dataset,nodes,edges):
    ids = {n.get('nodeId',n.get('id')):n.get('flowNodeType') or n['data']['type'] for n in dataset['nodes']}
    assert len(ids)==len(dataset['nodes'])==nodes and len(dataset['edges'])==edges
    ends = {edge[key] for edge in dataset['edges'] for key in ['source','target']}
    assert ends<=ids.keys()
    return dict(nodes=nodes,edges=edges,kinds=dict(sorted(Counter(ids.values()).items())),
                unconnected=sorted(ids[i] for i in ids.keys()-ends))


def policy(code):
    # Only a literal JSON array inside a return statement; never execute the JS.
    match = re.fullmatch(r'return\s*(\[.*\]);?',code.strip(),re.S)
    assert match
    items = json.loads(match[1])
    assert len(items)==3 and all(set(r)=={'doc_id','content'} for r in items)
    assert len({r['doc_id'] for r in items})==3
    return items


def workflow(z,documents):
    nodes = z['nodes']
    assert len(nodes)==12
    ix = {t['name']:i for i,t in enumerate(nodes)}
    kinds = [node['type'].split('.')[-1] for node in nodes]
    bindings = [(ix[source],key,ix[t['node']]) for source,outputs in z['connections'].items()
                for key,branches in outputs.items() for branch in branches for t in branch]
    assert len(bindings)==10 and len(ix)==len(nodes)
    main = [(kinds[x],kinds[y]) for x,role,y in bindings if role=='main']
    assert main==[('gmailTrigger','agent'),('code','vectorStoreInMemory'),('agent','gmail')]
    pars = [n['parameters'] for n in nodes]
    assert pars[11]['hasOutputParser'] is True and not any('parser' in k.lower() for x,k,y in bindings)
    assert 'shouldReply' in pars[11]['options']['systemMessage']
    assert pars[4]['message']=='={{ $json.output }}'
    assert pars[4]['subject']=="=Re:  {{ $('Gmail').item.json.Subject }}"
    assert pars[4]['sendTo']=="={{ $('Gmail').item.json.From }}" and ix['Gmail']==0
    assert pars[2]['sessionKey']=="={{ $('Gmail').item.json.threadId }}"
    assert pars[5]['memoryKey']['value']==pars[9]['memoryKey']['value']
    assert '$json.snippet' in pars[11]['text'] and 'Australia/Sydney' in pars[11]['text']
    original = policy(pars[8]['jsCode'])
    assert 'AEST' in original[0]['content']
    for j,doc in enumerate(documents):
        assert '$json.snippet' in doc and '{{ $json.output }}' in doc
        fenced = re.findall(r'^\x60{3}javascript\n(.*?)^\x60{3}',doc,re.M|re.S)
        parsed, = [policy(s) for s in fenced if 'work-schedule-001' in s]
        assert [x['doc_id'] for x in parsed]==[x['doc_id'] for x in original]
        assert (parsed==original)==(j==0)
    return dict(nodes=kinds,bindings=bindings,main=main,parser_link=False,
                same_store_value=True,knowledge_rows=len(original),yaml_version=yaml.__version__)


def samples():
    # Model only the documented field reads, not coercion/dispatch inside any provider.
    events = []
    for decision in [True,False]:
        obj = dict(shouldReply=decision,subject='amended',body='draft')
        for form,payload in [('object',obj),('json_string',json.dumps(obj)),('body',obj['body'])]:
            read = dict(output=payload)
            candidate = read['output']
            assert (candidate==obj['body'])==(form=='body')
            events.append(dict(decision=decision,representation=form,body_only=candidate==obj['body']))
    tz = ZoneInfo('Australia/Sydney')
    results = []
    for month,day in [(1,14),(7,15)]:
        instant = datetime(2026,month,day,6,30,tzinfo=timezone.utc)
        fixed = instant.astimezone(timezone(timedelta(hours=10)))
        named = instant.astimezone(tz)
        assert named.weekday()==fixed.weekday()==2
        results.append(dict(input=instant.isoformat(),fixed=fixed.isoformat(),regional=named.isoformat(),
                            changes_9_to_17=(9<=fixed.hour<17)!=(9<=named.hour<17)))
    assert [d['changes_9_to_17'] for d in results]==[True,False]
    return dict(data_only=events,local_zoneinfo=results)


def main():
    ids = [*range(2259,2285),*range(2483,2548)]
    b = ImageBatch(__file__,'hello-agents-context-20261214',PRIOR,ids,refs.REPO)
    cn = b.document(r'docs/chapter5/第五章 .+\.md')
    en = b.document(r'docs/chapter5/Chapter5-.+\.md')
    low = yaml.safe_load(b.document(r'code/chapter5/HelloAgent_difyCase\.yml'))['workflow']['graph']
    fast = json.loads(b.document(r'code/chapter5/HelloAgent_fastgptCase\.json'))
    export = json.loads(b.document(r'code/chapter5/HelloAgent_n8nCase\.json'))
    a,c = graph(low,31,29),graph(fast,36,34)
    classifier, = [v['data'] for v in low['nodes'] if v['data']['type']=='question-classifier']
    assert len(classifier['classes'])==a['kinds']['answer']==9
    assert not a['unconnected'] and c['unconnected']==['userGuide']
    for i in ids:
        item = b.corpus.media[i]
        anchors = [link for ref in item['source_references'] for link in refs.anchors(
            b.corpus.document(refs.REPO,ref['path']),ref['path'],item['path'])]
        assert len(anchors)==(2 if i>=2483 else 1)
        assert all((link.get('ref')=='main')==(i>=2483) for link in anchors)
    e = dict(dify=a,fastgpt=c,n8n=workflow(export,[cn,en]),simulation=samples(),
             raw_branch_references=130,relative_references=26,
             helpers={m.__name__:refs.provenance(m) for m in [cache,refs]})
    assert b.before['paths']==2015 and b.before['outside']==len(ids)==91
    b.finish(e,expected_unique=84)


if __name__=='__main__':
    with cache.detached(),refs.linked():
        main()
