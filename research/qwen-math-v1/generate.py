"""Run four fixed bilingual prompts with the published chat template and a pinned CPU quantization."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import time
from urllib.request import Request, urlopen
from urllib.error import URLError
from tokenizers import Tokenizer
from jinja2.sandbox import ImmutableSandboxedEnvironment

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/'labs/189-whole-boxes'


def fetch(url, body=None):
    data=json.dumps(body).encode() if body is not None else None
    with urlopen(Request(url,data=data,headers={'Content-Type':'application/json'}),timeout=150) as response:
        return json.load(response)


def main(port, budget):
    manifest=json.loads((ROOT/'research/manifests/qwen-math-20261115.json').read_bytes())
    snapshot=ROOT/manifest['snapshot']
    chat,_,quant=manifest['models']
    for entry in (chat,quant):
        for file in entry['files']:
            with (snapshot/entry['repo'].split('/')[1]/file['path']).open('rb') as f:
                assert hashlib.file_digest(f,'sha256').hexdigest()==file['sha256']
    folder=snapshot/chat['repo'].split('/')[1]
    tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json'))
    template=json.loads((folder/'tokenizer_config.json').read_bytes())['chat_template']
    render=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True).from_string(template)
    engine=ROOT/'.references/bigcode-fim/llama'
    exe=engine/'llama-server.exe'
    engine_hash=hashlib.sha256(exe.read_bytes()).hexdigest()
    validated_engine=json.loads((ROOT/'labs/188-code-hole/generated.json').read_bytes())
    assert engine_hash==validated_engine['exe_sha256']
    weight=next(f for f in quant['files'] if f['path'].endswith('.gguf'))
    args=['--host','127.0.0.1','--port',str(port),'-c','512','-t','2','-ngl','0','-np','1','--no-warmup','--no-webui']
    url=f'http://127.0.0.1:{port}'
    records=[]
    with socket.socket() as s:s.bind(('127.0.0.1',port))
    with (snapshot/'inference.log').open('wb') as log:
        process=subprocess.Popen([str(exe),'-m',str(snapshot/quant['repo'].split('/')[1]/weight['path']),*args],
                                 stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline=time.monotonic()+120
            while True:
                if process.poll() is not None:raise RuntimeError(process.returncode)
                try:
                    if fetch(url+'/health')['status']=='ok':break
                except URLError:pass
                if time.monotonic()>deadline:raise TimeoutError('loading model')
                time.sleep(.5)
            for case in json.loads((LAB/'problems.json').read_bytes()):
                prompt=render.render(messages=[dict(role='user',content=case['text'])],tools=None,add_generation_prompt=True)
                assert prompt.startswith('<|im_start|>system\nPlease reason step by step,') and prompt.endswith('<|im_start|>assistant\n')
                ids=tokenizer.encode(prompt,add_special_tokens=False).ids
                assert tokenizer.decode(ids,skip_special_tokens=False)==prompt
                result=fetch(url+'/completion',dict(prompt=ids,n_predict=budget,temperature=0,seed=189,cache_prompt=False,return_tokens=True))
                assert result['tokens_evaluated']==len(ids)
                out=result['content']
                decoded=tokenizer.decode(result['tokens'],skip_special_tokens=True)
                assert decoded==out,(decoded,out)
                records.append(dict(id=case['id'],prompt=prompt,input_ids=ids,output=out,output_ids=result['tokens'],
                                    predicted=result['tokens_predicted'],stop=result['stop_type']))
                print(case['id'],result['stop_type'],result['tokens_predicted'],repr(out[-85:]),flush=True)
        finally:
            if process.poll() is None:process.terminate()
            process.wait(timeout=30)
    report=dict(checkpoint=quant['repo'],quant_revision=quant['revision'],weight_sha256=weight['sha256'],
                tokenizer_revision=chat['revision'],engine=validated_engine['engine'],exe_sha256=engine_hash,
                temperature=0,seed=189,max_new_tokens=budget,context=512,records=records)
    target=LAB/('outputs.json' if budget==256 else 'outputs-128.json')
    target.write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=41889)
    parser.add_argument('--budget',type=int,choices=[128,256],default=256)
    args=parser.parse_args()
    main(args.port,args.budget)
