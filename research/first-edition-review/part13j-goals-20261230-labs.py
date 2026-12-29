"""Count archived events, split UTF-8 and replay both independent endings on loopback."""
from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json
from part11_proof import ROOT,digest,save,sha,read

PAGE='docs/zh-cn/course/13-inference-deployment/model-service.md'
SELF=Path(__file__).resolve()
reader=import_module('part13-reader-replay-20261230')


def main():
    archive,files=reader.bundle(reader.BOOK)
    extra,record=reader.bundle(reader.CPU)
    folder='labs/80-model-service/'
    sources={k:sha(b) for k,b in files.items() if k.startswith(folder)}
    assert len(sources)==6
    page=(ROOT/PAGE).read_text('utf8')
    assert json.loads(page.split('\x60\x60\x60json\n')[1].split('\x60\x60\x60')[0])==json.loads(files[folder+'request.json'])
    cases={}
    with TemporaryDirectory(prefix='service-replay-') as tmp:
        root=Path(tmp)
        for k in sources:(root/Path(k).name).write_bytes(files[k])
        sys.path.insert(0,tmp)
        import client,test_loopback
        assert Path(client.__file__).parent==root
        bodies={}
        for name in ('nonstream','cancel','stream'):
            body=record[name+'/response.body']
            old=json.loads(record[name+'/result.json'])
            assert sha(body)==old['saved_body_sha256'] and len(body)==old['saved_body_bytes']
            assert old['text']==record[name+'/answer.txt'].decode().replace('\r\n','\n')
            assert not old['server_cleanup_observed']
            if name=='nonstream':
                got=client.nonstream_result(body)
                assert got['status']=='completed_length' and got['usage']['completion_tokens']==128
            else:
                assert dict(json.loads(record[name+'/response-headers.json']))['Transfer-Encoding']=='chunked'
                split=[]
                for width in (1,2,3,7,127,4096,len(body)):
                    events=list(client.sse_events(body[i:i+width] for i in range(0,len(body),width)))
                    state=client.ChatStream()
                    parts=[state.accept(*event) for event in events]
                    split.append((events,parts,state.record()))
                assert all(v==split[0] for v in split)
                events,parts,got=split[0]
                if name=='cancel':
                    assert len(events)==3 and parts==['','当然','可以'] and old['status']=='client_stopped'
                    assert got.pop('status')=='incomplete' and got['usage'] is None and not got['done']
                else:
                    assert len(events)==130 and not parts[0] and all(parts[1:127]) and not any(parts[127:])
                    assert json.loads(events[0][1])['choices'][0]['delta']=={'role':'assistant','content':None}
                    assert json.loads(events[-3][1])['choices'][0]['finish_reason']=='length'
                    assert json.loads(events[-2][1])['usage']['completion_tokens']==128 and events[-1][1]=='[DONE]'
                    assert 'f(1) = -1' in old['text'] and 'f(x) = -x^2 + 4' in old['text']
            assert all(old[k]==v for k,v in got.items())
            bodies[name]=dict(body=sha(body),answer=sha(old['text'].encode()),status=old['status'])
        key=('POST','/v1/chat/completions')
        assert body.endswith(b'data: [DONE]\n\n')
        for blank in (1,0):
            for zero in (1,0):
                label=f'{blank}-{zero}'
                given=body if blank else body[:-1]
                frame='chunked' if zero else 'missing-zero'
                out=root/label
                with test_loopback.fixture({key:(200,'text/event-stream',given,frame)}) as (port,seen),redirect_stdout(StringIO()):
                    code=client.run(json.loads(record['stream/request.json']),out,port=port,timeout=5)
                assert seen==[key] and (out/'response.body').read_bytes()==given
                row=read(out/'result.json')
                expected='client_error' if not zero else 'completed_length' if blank else 'incomplete'
                assert code==int(not(blank and zero)) and row['status']==expected
                assert row['text']==old['text'] and row['http_status']==200 and row['done']==bool(blank)
                assert row['finish_reason']=='length' and row['usage']['completion_tokens']==128 and row['content_events']==126
                assert zero or row['error_type']=='IncompleteRead'
                cases[label]=dict(size=len(given),events=129+blank,done=row['done'],status=expected,text=sha(row['text'].encode()))
    assert not root.exists()
    save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,extra=extra,sources=sources,
                   cases=cases,bodies=bodies,widths=[1,2,3,7,127,4096,'full']))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
