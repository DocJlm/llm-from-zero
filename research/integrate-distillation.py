"""Accept the completed distillation candidate and prepare site-specific checks."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'research/reading/distillation-lab-freeze.json'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='bcb069e3ad9c08f333f1e5c89cbee37eb264c26bc0c1972f929e8ba01b9628d9'
frozen=json.loads(source.read_text(encoding='utf8'))
for row in frozen['products']+frozen['dependencies']:
    raw=(ROOT/row['path']).read_bytes()
    assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
candidate=ROOT/'research/reading/distillation-drafts/learning-from-a-teacher.md'
assert hashlib.sha256(candidate.read_bytes()).hexdigest()=='29df874b2b09a4c2df96ceeabcb4bd7d14d948043db70e02d578c2fbe7b37bc1'
target=ROOT/'docs/zh-cn/course/10-finetuning/learning-from-a-teacher.md'
with target.open('x',encoding='utf8',newline='\n') as f:
    f.write(candidate.read_text(encoding='utf8'))
for src,dst in [('check-dpo.mjs','check-distillation.mjs'),('check-dpo-browser.py','check-distillation-browser.py')]:
    content=(ROOT/'research'/src).read_text(encoding='utf8')
    content=content.replace('direct-preference-optimization','learning-from-a-teacher')
    content=content.replace('Integrated DPO chapter:','Integrated distillation chapter:')
    content=content.replace('default=4234','default=4236').replace('dpo-browser-','distillation-browser-')
    if dst.endswith('.mjs'):
        content=content.replace('(html.match(/<summary>/g)||[]).length!==6',
                                '(html.match(/<summary>展开解答<\\/summary>/g)||[]).length!==6')
    with (ROOT/'research'/dst).open('x',encoding='utf8',newline='\n') as f:
        f.write(content)
out={'status':'integrated_pending_site_review','author_freeze_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
     'products':len(frozen['products']),'dependencies':len(frozen['dependencies']),
     'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
     'initial_formal_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
     'scope':'Full root manuscript/lab source reading is documented separately; no content acceptance inferred from identity alone'}
with (ROOT/'research/reading/distillation-root-intake.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out))
