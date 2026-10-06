"""Make the separate pinned CPU environment needed to encode/check the original images."""
import json
from pathlib import Path
import subprocess
import sys
import os

ROOT=Path.cwd(); LAB=ROOT/'labs/97-image-inputs'; ENV=ROOT/'.venv-image-input'
OUT=ROOT/'research/image-input-environment-v1'
assert not ENV.exists() and not OUT.exists()
assert sys.version_info[:2]==(3,13) and os.name=='nt'
pillow=json.loads((ROOT/'research/manifests/multimodal-image-input-primary-v1.json').read_bytes())
pw=next(x for r in pillow['sources'] if r['id']=='pillow-pypi-12.3.0' for x in r['selected_archives'] if x['filename'].endswith('cp313-cp313-win_amd64.whl'))
numpy=json.loads((ROOT/'research/manifests/multimodal-image-input-array-png-v1.json').read_bytes())
nw=next(r['selected_wheel'] for r in numpy['sources'] if r['id']=='numpy-pypi-2.3.5')
lock='# CPython3.13 Windows x64 CPU wheels; verified against fixed official PyPI metadata.\n'
lock+='pillow==12.3.0 --hash=sha256:'+pw['digests']['sha256']+'\n'
lock+='numpy==2.3.5 --hash=sha256:'+nw['digests']['sha256']+'\n'
(LAB/'requirements-win-cpu.lock.txt').write_text(lock,encoding='utf-8')
(LAB/'requirements.txt').write_text('pillow==12.3.0\nnumpy==2.3.5\n',encoding='utf-8')
OUT.mkdir()
records=[]
environment={**os.environ,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8'}
commands=[[sys.executable,'-m','venv',str(ENV)],
          [str(ENV/'Scripts/python.exe'),'-m','pip','install','--index-url','https://pypi.org/simple',
           '--require-hashes','--only-binary=:all:','--report',str(OUT/'pip-report.json'),'-r',str(LAB/'requirements-win-cpu.lock.txt')],
          [str(ENV/'Scripts/python.exe'),'-X','utf8','-B','-c',
           'import sys,platform,json,numpy,PIL;from PIL import features; print(json.dumps(dict(python=sys.version,executable=sys.executable,platform=platform.platform(),numpy=numpy.__version__,pillow=PIL.__version__,zlib=features.version_codec("zlib"))));assert numpy.__version__=="2.3.5" and PIL.__version__=="12.3.0"']]
for command in commands:
    r=subprocess.run(command,cwd=ROOT,capture_output=True,timeout=180,env=environment,
                     creationflags=subprocess.CREATE_NO_WINDOW)
    step=len(records)+1
    for stream in ['stdout','stderr']: (OUT/f'{step}-{stream}.bin').write_bytes(getattr(r,stream))
    records.append(dict(command=command,exit_code=r.returncode,stdout=r.stdout.decode('utf-8',errors='backslashreplace'),
                        stderr=r.stderr.decode('utf-8',errors='backslashreplace'),raw_output_saved=True))
    (OUT/'commands.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'step':len(records),'exit_code':r.returncode}),flush=True)
    assert r.returncode==0,r.stderr
environment=json.loads(records[-1]['stdout'])
(OUT/'environment.json').write_text(json.dumps(environment,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(environment,ensure_ascii=False),flush=True)
