"""Add only fixed Pillow to the existing CPU environment for processor checks."""
from datetime import datetime,timezone
import importlib.metadata as metadata
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/connector-processor-environment-v1'


def packages():
    return {d.metadata['Name'].lower():d.version for d in metadata.distributions() if d.metadata.get('Name')}


def main():
    OUT.mkdir(exist_ok=False)
    before=packages()
    required={'transformers':'4.57.3','torch':'2.9.1+cpu','numpy':'2.3.5','tokenizers':'0.22.1','huggingface-hub':'0.36.0','safetensors':'0.7.0','jinja2':'3.1.6'}
    normalized={k.replace('_','-'):v for k,v in before.items()}
    for k,v in required.items():assert normalized[k]==v,(k,normalized.get(k))
    assert 'pillow' not in before
    (OUT/'before.json').write_text(json.dumps(before,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    args=[sys.executable,'-m','pip','install','--no-deps','--index-url','https://pypi.org/simple','Pillow==12.3.0']
    result=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=300)
    (OUT/'install.stdout.txt').write_text(result.stdout,encoding='utf-8')
    (OUT/'install.stderr.txt').write_text(result.stderr,encoding='utf-8')
    after=packages();(OUT/'after.json').write_text(json.dumps(after,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    record=dict(created_utc=datetime.now(timezone.utc).isoformat(),executable=sys.executable,arguments=args,exit_code=result.returncode,
                new_packages={k:v for k,v in after.items() if k not in before},
                changed_packages={k:dict(before=v,after=after.get(k)) for k,v in before.items() if after.get(k)!=v},
                weights_downloaded=False,models_executed=False)
    (OUT/'record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert result.returncode==0 and after.get('pillow')=='12.3.0' and not record['changed_packages']
    check=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
    (OUT/'pip-check.txt').write_text(check.stdout+check.stderr,encoding='utf-8')
    assert check.returncode==0
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__':main()
