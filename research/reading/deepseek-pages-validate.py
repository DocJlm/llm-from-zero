"""Execute the five independent Python examples and audit source identities."""
from pathlib import Path
import hashlib
import json
import math
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
pages = [ROOT/f'docs/zh-cn/{folder}/deepseek-{name}.md'
         for folder,name in [('models','v3'),('papers','v3'),('labs','mechanisms')]]
outputs=[]
answers=0
for page in pages:
    text = page.read_text(encoding='utf-8')
    count = len(re.findall(r'<details><summary>展开答案</summary>',text))
    assert count == 6, (page,count)
    answers += count
    for index,block in enumerate(re.findall(r'```python\s*\n(.*?)```',text,re.S),1):
        result = subprocess.run([sys.executable,'-X','utf8','-c',block],cwd=ROOT,
                                capture_output=True,text=True,encoding='utf-8',check=True,timeout=30)
        outputs.append({'page':str(page.relative_to(ROOT)),'block':index,'stdout':result.stdout,'stderr':result.stderr})
assert len(outputs) == 5
# Distinct arithmetic checks, independent of Lab14 helpers.
assert 2_664_000+119_000+5_000 == 2_788_000
assert 2_788_000*2 == 5_576_000
assert math.isclose(671e9*2/2**30,1249.8348951339722,rel_tol=1e-14)
assert 671e9*.5/1e9 == 335.5
assert math.isclose(40960/576,71.11111111111111,rel_tol=1e-14)
assert 2*61*131072*576*4/2**30 == 34.3125
assert math.isclose(2.5*.85/1.4,1.517857142857143,rel_tol=1e-14)
assert math.isclose(2.5*.55/1.4,.9821428571428572,rel_tol=1e-14)

manifest=json.loads((ROOT/'research/manifests/paper-deepseek-v3-v2.json').read_text(encoding='utf-8'))
pdf_sha=hashlib.sha256((ROOT/'.references/papers/deepseek-v3-v2/source.pdf').read_bytes()).hexdigest()
assert pdf_sha == manifest['sha256'] and len(pdf_sha)==64
assert pdf_sha in (ROOT/'research/reading/deepseek-v3-primary.md').read_text(encoding='utf-8')
result={'date':'2026-09-19','python':sys.version.split()[0],
        'pages':[{ 'path':str(p.relative_to(ROOT)), 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in pages],
        'independent_code_blocks':5,'answer_containers':answers,'extra_arithmetic_checks':8,
        'pdf_sha256_verified_with_manifest_and_notes':pdf_sha,'outputs':outputs,
        'limits':'Answer container count is not proof of correctness; 18 answers separately read and checked. No model training or GPU measurements.'}
(ROOT/'research/reading/deepseek-pages-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Passed 5 independent page blocks, 8 arithmetic checks and PDF identity; counted 18 answer containers.')
