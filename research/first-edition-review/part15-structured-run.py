"""Compare four predeclared output settings on the same local CPU card task."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

REV = 'b29c606e28a01b1bc8c1351026a0fa6e616bf6c4'
WEIGHTS = '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
MODEL = 'qwen3-06b-q8'
LAB = Path(__file__).resolve().parents[2] / 'labs/85-structured-output'


def save(path, data):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def make_plan():
    task = json.loads((LAB/'task.json').read_bytes())
    schema = json.loads((LAB/'schema.json').read_bytes())
    card = task['material']
    content = (f"卡片 {card['id']}（{card['version']}）：{card['text']}\n"
               "根据卡片做一次普通梯度下降，只返回一个 JSON 对象，不加代码围栏。"
               "按所附 schema 填材料身份、当前位置梯度、更新后的参数值；calculation 写求导和更新两个算式。"
               "如卡片缺批大小，注明缺什么实际记录。\n"
               + json.dumps(schema, ensure_ascii=False, separators=(',',':')))
    messages = [dict(role='system',content='你是一名中文学习助手。'),dict(role='user',content=content)]
    constrained = dict(type='json_schema', json_schema=dict(name='study_step',schema=schema))
    conditions = [('plain',None,256),('json-object',dict(type='json_object'),256),
                  ('schema',constrained,256),('schema-short',constrained,24)]
    requests = {}
    for label, fmt, budget in conditions:
        payload = dict(model=MODEL,temperature=0,seed=42,n=1,stream=False,max_tokens=budget,messages=messages)
        if fmt is not None:
            payload['response_format'] = fmt
        requests[label] = payload
    return requests


def run(args):
    if sha256(args.model.read_bytes()).hexdigest() != WEIGHTS:
        raise ValueError('Unexpected model bytes')
    binary = args.server.resolve()
    version = subprocess.check_output([str(binary),'--version'], stderr=subprocess.STDOUT)
    if REV[:7].encode() not in version:
        raise ValueError('Unexpected server build')
    with socket.socket() as s:
        s.bind(('127.0.0.1',args.port))
    flags = ['--host','127.0.0.1','--port',str(args.port),'--alias',MODEL,'--device','none',
             '--parallel','1','--reasoning','off','-c','4096','-t','4']
    requests = make_plan()
    base = f'http://127.0.0.1:{args.port}'
    args.out.mkdir(parents=True,exist_ok=False)
    save(args.out/'plan.json',dict(created=timestamp(),model=args.model.name,weights_sha256=WEIGHTS,
         revision=REV,binary_sha256=sha256(binary.read_bytes()).hexdigest(),flags=flags,order=list(requests),
         endpoint=base+'/v1/chat/completions',attempts_per_setting=1,requests=requests,
         scope='one authored card; same messages, same server process and slot; no retry, no timing comparison',
         inputs={name:sha256((LAB/name).read_bytes()).hexdigest() for name in ['task.json','schema.json','validate.py']}))
    with (args.out.parent/(args.out.name+'-server.log')).open('xb') as log:
        process = subprocess.Popen([str(binary),'-m',str(args.model.resolve()),*flags],stdout=log,stderr=log)
        try:
            for _ in range(90):
                if process.poll() is not None:
                    raise RuntimeError('server exited')
                try:
                    with urlopen(base+'/health',timeout=2) as res:
                        if json.load(res).get('status') == 'ok':
                            break
                except OSError:
                    pass
                time.sleep(.5)
            else:
                raise TimeoutError('readiness')
            for label,payload in requests.items():
                record = dict(condition=label,started=timestamp())
                req = Request(base+'/v1/chat/completions',json.dumps(payload,ensure_ascii=False).encode(),
                              {'Content-Type':'application/json'})
                try:
                    with urlopen(req,timeout=100) as res:
                        record.update(http=res.status,body=res.read().decode('utf8'))
                except HTTPError as exc:
                    record.update(http=exc.code,body=exc.read().decode('utf8','replace'))
                except (URLError,TimeoutError) as exc:
                    record['error'] = str(exc)
                record['ended'] = timestamp()
                save(args.out/(label+'.json'),record)
                print(label,record.get('http'),flush=True)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['server','model','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--port',type=int,default=18385)
    run(parser.parse_args())
