"""Reproduce bounded evidence from a foreign cwd and verify refusal to overwrite."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
rows=[]
old=next(json.loads(line) for line in (ROOT/'research/reading/olmo-code-reading.jsonl').read_text(encoding='utf8').splitlines()
         if json.loads(line).get('id')=='olmo-code/olmo/train.py')
assert sha256((ROOT/old['path']).read_bytes()).hexdigest()==old['sha256']
with tempfile.TemporaryDirectory(prefix='llm0-olmo-review-') as foreign:
    for name in ['olmo-core-evidence','olmo-template-evidence']:
        script=ROOT/'research'/f'{name}.py'
        baseline=ROOT/'research/reading'/f'{name}.json'
        output=Path(foreign)/f'{name}.json'
        command=[sys.executable,'-X','utf8',str(script),'--output',str(output)]
        first=subprocess.run(command,cwd=foreign,capture_output=True,text=True,encoding='utf8',timeout=30)
        assert first.returncode==0,first.stderr
        assert output.read_bytes()==baseline.read_bytes(),name
        before=sha256(output.read_bytes()).hexdigest()
        repeat=subprocess.run(command,cwd=foreign,capture_output=True,text=True,encoding='utf8',timeout=30)
        assert repeat.returncode!=0 and sha256(output.read_bytes()).hexdigest()==before
        rows.append(dict(script=str(script.relative_to(ROOT)),script_sha256=sha256(script.read_bytes()).hexdigest(),
                         result=str(baseline.relative_to(ROOT)),result_sha256=before,foreign_cwd_byte_equal=True,
                         refused_overwrite=True,stderr=first.stderr.strip()))
with (ROOT/'research/reading/olmo-evidence-validation.json').open('x',encoding='utf8') as out:
    json.dump(dict(passed=True,old_train_source_sha_verified=old['sha256'],checks=rows),out,ensure_ascii=False,indent=2)
print(json.dumps(dict(passed=True,scripts=len(rows))))
