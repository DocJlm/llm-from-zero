from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/application-client.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
reader=import_module('part13-reader-replay-20261230')
archive,book=reader.bundle(reader.BOOK)
extra,history=reader.bundle(reader.CPU)
prefix='labs/80-model-service/'
sources={k:sha(b) for k,b in book.items() if k.startswith(prefix)}
assert len(sources)==6
ids,envelope,wire,grading,result=map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S))
assert all(x['origin']=='authored_example' and x['executed'] is False for x in [ids,envelope,result])
assert wire==dict(messages=envelope['messages'],**envelope['generation'])
assert not (set(wire)&{'task_id','task_revision','control','content_criteria','adapter_contract'})
assert wire['stream'] and wire['n']==1 and wire['stream_options']=={'include_usage':True}
assert result['content_check']==grading and grading['criteria']==[True]*3
assert F(2)-F(1,10)*(2*2)==F(8,5)>0 and '1.6' in result['answer']
limits=envelope['control']
assert limits==dict(deadline_seconds=12,socket_operation_timeout_seconds=4,max_attempts=2,
                    retry_delay_seconds=1,retry_rule='only_transient_failure_with_not_sent_proven')
first,last=result['attempts']
assert result['task_id']==envelope['task_id'] and result['task_revision']==envelope['task_revision']==1
assert first['attempt_id']==result['task_id']+'/a1' and result['chosen_attempt_id']==last['attempt_id']==result['task_id']+'/a2'
assert first['client_request_id']!=last['client_request_id']
assert first['response_id'] is first['response_header_request_id'] is first['http_status'] is None
assert first['submission_evidence']=='not_sent_proven' and first['end_elapsed_seconds']==2
assert last['start_elapsed_seconds']==3 and last['end_elapsed_seconds']==9
assert all(last[k]==ids[k] for k in ('response_header_request_id','response_id','client_request_id'))
assert last['text']==result['answer'] and last['protocol_status']=='completed_stop'
assert result['decision_elapsed_seconds']==9.5<result['deadline_seconds']==12 and result['application_state']=='delivered'
assert all(r['usage'] is r['billing'] is None for r in result['attempts'])

observed={}
for kind in ('nonstream','cancel','stream'):
    folder=kind+'/'
    old=json.loads(history[folder+'result.json'])
    headers=json.loads(history[folder+'response-headers.json'])
    assert not [v for k,v in headers if k.lower()=='x-request-id'] and ['Server','llama.cpp'] in headers
    body=history[folder+'response.body']
    assert sha(body)==old['saved_body_sha256'] and len(body)==old['saved_body_bytes']
    pkt=body if kind=='nonstream' else body.splitlines()[0].removeprefix(b'data: ')
    assert json.loads(pkt)['id']==old['response_id']!='chatcmpl-'+old['request_id_sent']
    assert old['automatic_retries']==0 and not old['server_cleanup_observed']
    assert old['text']==history[folder+'answer.txt'].decode().replace('\r\n','\n')
    assert json.loads(history[folder+'request.json'])['messages'][-1]!=wire['messages'][-1]
    if kind=='cancel':
        assert old['text']=='当然可以' and old['status']=='client_stopped' and not old['done']
    else:assert old['status']=='completed_length'
    observed[kind]=dict(status=old['status'],header_id=None,body_sha256=sha(body),answer_sha256=sha(old['text'].encode()))

tests=[]
with TemporaryDirectory(prefix='delivery-') as tmp:
    root=Path(tmp)
    for k in sources:
        (root/Path(k).name).write_bytes(book[k])
    for stem,n in [('client',8),('loopback',11)]:
        _,log=reader.checked(root,'-m','unittest','discover','-s','.','-p','test_'+stem+'.py','-v')
        group=re.findall(r'^(test_\w+) .*? \.\.\. ok$',log,re.M)
        assert len(set(group))==len(group)==n and log.strip().endswith('OK')
        tests.extend(group)
    sys.path.insert(0,tmp)
    import client,test_loopback
    assert all(Path(m.__file__).parent==root for m in (client,test_loopback))
    request=dict(wire,stream=False)
    del request['stream_options']
    key=('POST','/v1/chat/completions')
    with test_loopback.fixture({key:(200,'application/json',b'{','length')}) as (port,seen),redirect_stdout(StringIO()):
        with patch.object(client.http.client.HTTPConnection,'request',side_effect=ConnectionError('before write')) as send:
            assert client.run(request,root/'before',port=port,timeout=4)==1
            send.assert_called_once()
        assert not seen
        assert client.run(request,root/'after',port=port,timeout=4)==1
        assert seen==[key]
    errors=[]
    for name in ['before','after']:
        path=root/name
        row=read(path/'result.json')
        assert row['status']=='client_error' and row['automatic_retries']==0 and not row['server_cleanup_observed']
        assert read(path/'request.json')==request and row['text']==(path/'answer.txt').read_text('utf8')==''
        data=(path/'response.body').read_bytes()
        assert sha(data)==row['saved_body_sha256']
        assert (path/'response-headers.json').exists()==(name=='after')
        errors.append([row['status'],row.get('http_status'),row['error_type'],len(data)])
    assert errors==[['client_error',None,'ConnectionError',0],['client_error',200,'JSONDecodeError',1]],errors
assert not root.exists()

# Independent expected states, expressed directly as a schedule and final verdicts.
cases={}
for ending in range(8):
    decision=[9.5,9.5,9.5,8,9.5,9.5,12,13][ending]
    state=['已交付','未通过','未通过','已取消','已取消','已交付','已超时','已超时'][ending]
    timeline=[0,2,3,5,7]+([8] if ending==3 else [])+[9,max(9.5,decision)]+([10] if ending==5 else [])
    rows=[]
    for t in timeline:
        protocol=('未收到' if t in (0,3) else '客户端出错' if t==2 else '收到响应头' if t==5 else
                  '部分文字' if t<9 else '长度终止' if ending==2 else '正常结束')
        content='未检查' if t<=9 else '不通过' if ending==1 else '通过'
        rows.append([t,max(0,12-t),'a1' if t<3 else 'a2',protocol,content,
                     state if t>=decision else '进行中',decision if t>=decision else None])
    cases[f'0/{ending}']=rows
for i in (1,2,3,4):
    t=[None,2,2,3,0][i]
    cases[f'{i}/0']=(cases['0/0'][:(2 if i==3 else 1)] if i!=4 else [])+[
        [t,12-t,'未发起' if i==4 else 'a1','未收到' if i==4 else '客户端出错','未检查','已取消' if i==3 else '未通过',t]]
assert sum(map(len,cases.values()))==66
extras=dict(archive=archive,extra=extra,pin=reader.PIN,sources=sources,observed=observed,tests=tests,
            errors=errors,packets=5,python=sys.version.split()[0])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
