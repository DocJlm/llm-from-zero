"""Generate one line for the two cup functions with pinned CPU weights and explicit input IDs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'labs/188-code-hole'


def read(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = Request(url, data=data, headers={'Content-Type':'application/json'})
    with urlopen(request, timeout=120) as r:
        return json.load(r)


def measure(port):
    manifest = json.loads((ROOT/'research/manifests/starcoder2-3b-q4km.json').read_bytes())
    snapshot = ROOT/manifest['snapshot']
    weights = next(r for r in manifest['files'] if r['path'].endswith('.gguf'))
    weight_path = snapshot/weights['path']
    import hashlib
    with weight_path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==weights['sha256']
    engine = snapshot.parent/'llama'
    release = json.loads((engine/'release.json').read_bytes())
    exe = next(engine.rglob('llama-server.exe'))
    version = subprocess.check_output([str(exe),'--version'],stderr=subprocess.STDOUT).decode().strip()
    cases = json.loads((LAB/'cases.json').read_bytes())
    encodings = json.loads((LAB/'encodings.json').read_bytes())
    tokenizer = Tokenizer.from_file(str(snapshot.parent/'starcoder2-3b/tokenizer.json'))
    args = ['--host','127.0.0.1','--port',str(port),'--ctx-size','256','--threads','2',
            '--gpu-layers','0','--parallel','1','--no-warmup','--no-webui']
    base = f'http://127.0.0.1:{port}'
    with socket.socket() as check:
        check.bind(('127.0.0.1',port))
    results = []
    with (snapshot/'inference.log').open('wb') as log:
        proc = subprocess.Popen([str(exe),'-m',str(weight_path),*args],stdout=log,stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline = time.monotonic()+120
            while True:
                if proc.poll() is not None: raise RuntimeError(f'local model exited {proc.returncode}')
                try:
                    if read(base+'/health')['status']=='ok': break
                except (HTTPError,URLError): pass
                if time.monotonic()>deadline: raise TimeoutError('model loading')
                time.sleep(.4)
            for case in cases:
                for mode in ('native','misspelled','prefix'):
                    if mode=='prefix':
                        text=case['prefix']
                        ids=tokenizer.encode(text,add_special_tokens=False).ids
                    else:
                        row=next(r for r in encodings if r['model']=='starcoder2-3b' and r['case']==case['id'] and r['native']==(mode=='native'))
                        text,ids=row['text'],row['ids']
                    payload=dict(prompt=ids,n_predict=32,temperature=0,seed=188,stop=['\n'],cache_prompt=False,
                                 return_tokens=True)
                    raw=read(base+'/completion',payload)
                    assert raw['tokens_evaluated']==len(ids),(raw['tokens_evaluated'],ids)
                    assert tokenizer.encode(text,add_special_tokens=False).ids==ids
                    decoded=tokenizer.decode(raw['tokens'],skip_special_tokens=False)
                    if raw['stop_type']=='word':
                        assert decoded.partition(raw['stopping_word'])[0]==raw['content']
                    results.append(dict(case=case['id'],mode=mode,input_ids=ids,input_text=text,
                                        output=raw['content'],stop_type=raw['stop_type'],stopping_word=raw['stopping_word'],
                                        predicted=raw['tokens_predicted'],evaluated=raw['tokens_evaluated'],
                                        tokens=raw.get('tokens',[])))
                    print(case['id'],mode,repr(raw['content']),raw['stop_type'],flush=True)
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=30)
    report=dict(model=manifest['repo'],revision=manifest['revision'],weight_sha256=weights['sha256'],
                engine=release,version=version,server_arguments=args,exe_sha256=sha256(exe.read_bytes()).hexdigest(),
                sampling=dict(temperature=0,seed=188,n_predict=32,stop=['\n']),records=results)
    (LAB/'generated.json').write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=41887)
    measure(parser.parse_args().port)
