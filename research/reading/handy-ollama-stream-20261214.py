"""Test response framing with fixed fragments and exercise only the two timing wrappers on a virtual clock."""
import asyncio
import ast
from decimal import Decimal
import json
from types import SimpleNamespace
import xml.etree.ElementTree as ET

from systems_image_batch import ImageBatch

PRIOR='af4fc8172f42e7289b29f0a7abe83444f5f4297aa7ce3143ce002b157b35bd4c'
REPO='datawhalechina/handy-ollama'


def part(src,i,j):
    return '\n'.join(src.splitlines()[i-1:j])


def collect(chunks,chat):
    pending=b''
    ended=False
    pieces=[]
    for chunk in chunks:
        pending+=chunk
        while b'\n' in pending:
            line,pending=pending.split(b'\n',1)
            if ended:
                raise ValueError('after end')
            obj=json.loads(line.decode('utf8'))
            if 'error' in obj:
                raise ValueError('remote error')
            ended=obj['done']
            if type(ended) is not bool:
                raise ValueError('missing boolean')
            pieces.append(obj['message']['content'] if chat else obj['response'])
    if pending or not ended:
        raise ValueError('incomplete')
    return ''.join(pieces)


def wire(rows):
    return b''.join(json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()+b'\n' for o in rows)


def framing(page):
    out=[]
    for kind,lo,hi,end,stop in [('generate',89,94,109,122),('chat',314,322,326,341)]:
        a,b=[json.loads(part(page,i,j)) for i,j in [(lo,hi),(end,stop)]]
        chat=kind=='chat'
        extract=lambda obj:obj['message']['content'] if chat else obj['response']
        assert a['done'] is False and b['done'] is True and not extract(b)
        # Only one piece and the final object were shown. No reconstruction of omitted pieces.
        raw=wire([a,b])
        wanted=extract(a)
        assert collect([raw],chat)==wanted
        assert collect([bytes([v]) for v in raw],chat)==wanted
        for n in range(1,len(raw)):
            assert collect([raw[:n],raw[n:]],chat)==wanted
        last=dict(b)
        if chat:
            last['message']=dict(b['message'],content='。')
        else:
            last['response']='。'
        assert collect([wire([a,last])],chat)==wanted+'。'
        for packet,reason in [(wire([a]),'incomplete'),(raw[:-2],'incomplete'),(raw+wire([a]),'after end'),
                              (wire([a,dict(error='test')]),'remote error')]:
            try:
                collect([packet],chat)
            except ValueError as exc:
                assert str(exc)==reason
            else:
                raise AssertionError(reason)
        out.append(dict(kind=kind,source_lines=[[lo,hi],[end,stop]],bytes=len(raw),two_part_cuts=len(raw)-1,
                        one_byte_chunks=True,synthetic_final_content=True,negative_cases=4))
    one=json.loads(part(page,143,156))
    assert one['done'] and one['response']
    rows=[]
    for i,j in [(109,122),(143,156),(326,341)]:
        sample=json.loads(part(page,i,j))
        n=sample['eval_count']
        rates={k:format(Decimal(n)*10**9/sample[k],'.2f') for k in ['eval_duration','total_duration']}
        rows.append(dict(line=i,tokens=n,rates=rates))
    return out,rows


def clocks(page):
    code=part(page,324,343)
    tree=ast.parse(code)
    assert [n.name for n in tree.body]==['async_client_test','sync_test','async_test']
    results=[]
    for durations in [[2,2,2,2],[1,2,3,6],[6]]:
        seconds=0
        scheduled=iter(durations)
        def request(*args):
            return None,next(scheduled)
        async def concurrent(*args):
            nonlocal seconds
            n=next(scheduled)
            seconds=max(seconds,n)
            return None,n
        ctx=dict(asyncio=asyncio,time=SimpleNamespace(time=lambda:seconds),client=None,async_client=None,
                 request_example=request,async_request_example=concurrent)
        exec(compile(tree,'fixed-test-wrappers','exec'),ctx)
        args=('placeholder',[],len(durations))
        sync=ctx['sync_test'](*args)
        scheduled=iter(durations)
        deferred=asyncio.run(ctx['async_test'](*args))
        assert sync==sum(durations)/len(durations)
        assert deferred==max(durations)/len(durations)
        results.append(dict(artificial_seconds=durations,mean=sync,batch_time=seconds,
                            wall_per_request=deferred,throughput=len(durations)/seconds))
    return results


def java(batch):
    text=batch.document(r'docs/C4/3\. .*\.md')
    assert '<artifactld>' in text.splitlines()[97]
    xml=batch.document(r'notebook/C4/Java_API_example/springai_demo/pom\.xml')
    root=ET.fromstring(xml)
    ns={'p':'http://maven.apache.org/POM/4.0.0'}
    props=root.find('p:properties',ns)
    boot=root.findtext('p:parent/p:version',namespaces=ns)
    jdk=props.findtext('p:java.version',namespaces=ns)
    version=props.findtext('p:spring-ai.version',namespaces=ns)
    groups=[node.findtext('p:artifactId',namespaces=ns) for node in root.findall('.//p:dependency',ns)
            if node.findtext('p:groupId',namespaces=ns)=='org.springframework.ai']
    assert (boot,jdk,version)==('3.3.2','17','1.0.0-M1')
    assert set(groups)=={'spring-ai-ollama-spring-boot-starter','spring-ai-bom'}
    return dict(boot=boot,java=jdk,ai=version,artifacts=groups,compiled=False)


if __name__=='__main__':
    batch=ImageBatch(__file__,'handy-ollama-import-20261214',PRIOR,[*range(1057,1079),*range(1135,1139)],repo=REPO)
    checks,times=framing(batch.document(r'docs/C4/1\. .*\.md'))
    proof=dict(framing=checks,saved_timings=times,clock=clocks(batch.document(r'docs/C4/2\. .*\.md')),
               project=java(batch),model_calls=0)
    batch.finish(proof,expected_unique=24)
