"""Run a fixed twelve-item public practice sheet on an owned loopback CPU server."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

REVISION = 'b29c606e28a01b1bc8c1351026a0fa6e616bf6c4'
WEIGHTS = '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
MODEL = 'qwen3-06b-q8'
ITEMS = [f'Q{i:02}' for i in range(1, 7)] + [f'E{i:02}' for i in range(7, 13)]


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, obj):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')


def run(args):
    cases_file = args.pack / 'cases.jsonl'
    cases = [json.loads(line) for line in cases_file.read_bytes().splitlines()]
    if [r['item_id'] for r in cases] != ITEMS:
        raise ValueError('Unexpected item IDs or order')
    if sha256(args.model.read_bytes()).hexdigest() != WEIGHTS:
        raise ValueError('Unexpected weights')
    cli = ['--model', str(args.model.resolve()), '--host', '127.0.0.1', '--port', str(args.port),
           '--alias', MODEL, '--parallel', '1', '--device', 'none', '--reasoning', 'off',
           '-c', '4096', '-t', '4']
    common = dict(model=MODEL, seed=42, temperature=0, max_tokens=256, n=1, stream=False)
    base = f'http://127.0.0.1:{args.port}'
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', args.port))
    version = subprocess.check_output([str(args.server.resolve()), '--version'], stderr=subprocess.STDOUT).decode('utf8','replace')
    if REVISION[:7] not in version:
        raise ValueError('Server version does not match the reviewed build')
    args.out.mkdir(parents=True, exist_ok=False)
    save(args.out / 'plan.json', dict(created=now(), items=ITEMS, attempts_per_item=1,
         purpose='public demonstration; visible items and rubric; independent conversations; no retries',
         request_defaults=common, endpoint=base + '/v1/chat/completions', revision=REVISION,
         executable_sha256=sha256(args.server.read_bytes()).hexdigest(), weights_sha256=WEIGHTS,
         server_args=['--model',args.model.name,*cli[2:]], hashes={name:sha256((args.pack/name).read_bytes()).hexdigest()
         for name in ['cases.jsonl','rubric.json']}, delivery_rule='HTTP 200, no error, one assistant answer, finish_reason stop, nonempty content'))
    with (args.out.parent / (args.out.name + '-server.log')).open('xb') as log:
        proc = subprocess.Popen([str(args.server.resolve()), *cli], stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError('Server exited before readiness')
                try:
                    with urlopen(base + '/health', timeout=2) as res:
                        if json.load(res).get('status') == 'ok':
                            break
                except OSError:
                    pass
                time.sleep(.4)
            else:
                raise TimeoutError('Server readiness')
            for case in cases:
                payload = dict(**common, messages=case['messages'])
                req = Request(base + '/v1/chat/completions', json.dumps(payload, ensure_ascii=False).encode(),
                              {'Content-Type':'application/json'})
                record = dict(item_id=case['item_id'], started=now(), request=payload)
                try:
                    with urlopen(req, timeout=120) as res:
                        record.update(http=res.status, body=res.read().decode('utf8'))
                except HTTPError as exc:
                    record.update(http=exc.code, body=exc.read().decode('utf8','replace'))
                except OSError as exc:
                    record['error'] = str(exc)
                record['ended'] = now()
                save(args.out / (case['item_id'] + '.json'), record)
                print(case['item_id'], record.get('http'), flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['server','model','pack','out']:
        parser.add_argument('--' + arg, required=True, type=Path)
    parser.add_argument('--port', type=int, default=18282)
    run(parser.parse_args())
