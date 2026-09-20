"""Integrate the reviewed 1009 candidate; keep author and experimental bytes intact."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
freeze = ROOT / 'research/reading/merging-lab-freeze.json'
expected = '18db3e349a4c7f1cb417d2394204c5507c889419bd326f8543a697a4f3da0a5a'
assert hashlib.sha256(freeze.read_bytes()).hexdigest() == expected
package = json.loads(freeze.read_bytes())
for item in package['artifacts'] + package['sources']:
    raw = (ROOT/item['path']).read_bytes()
    assert len(raw) == item['bytes'] and hashlib.sha256(raw).hexdigest() == item['sha256'], item['path']
candidate = ROOT / 'research/reading/merging-drafts/combining-adapted-models.md'
candidate_sha = 'c5182eab7241ffe08c4f27de559dbb41088d371f2e11403644471f4a984a664c'
assert hashlib.sha256(candidate.read_bytes()).hexdigest() == candidate_sha
content = candidate.read_text('utf-8')
content = content.replace('  - course-choosing-adaptation\n', '  - course-choosing-adaptation\n  - course-checking-retained-abilities\n', 1)
before = '下一步是把目标任务和原有任务放在一起检查。'
after = '下一步是[把目标任务和原有任务放在一起检查](/zh-cn/course/10-finetuning/checking-retained-abilities)。'
assert content.count(before) == 1
content = content.replace(before, after)
target = ROOT / 'docs/zh-cn/course/10-finetuning/combining-adapted-models.md'
with target.open('x', encoding='utf-8', newline='\n') as handle:
    handle.write(content)
for src, dest in [('check-retention.mjs', 'check-merging.mjs'), ('check-retention-browser.py', 'check-merging-browser.py')]:
    script = (ROOT/'research'/src).read_text('utf-8')
    script = script.replace('checking-retained-abilities', 'combining-adapted-models')
    script = script.replace('Integrated retention chapter:', 'Integrated model merging chapter:')
    script = script.replace('default=4238', 'default=4240').replace('retention-browser-', 'merging-browser-')
    with (ROOT/'research'/dest).open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(script)
record = {'status': 'integrated_pending_browser_review', 'author_freeze_sha256': expected,
          'author_candidate_sha256': candidate_sha, 'direct_identities_verified': len(package['artifacts'])+len(package['sources']),
          'initial_formal_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
          'root_edits': ['related metadata and final paragraph link to retained abilities chapter'],
          'lab_changes': False}
with (ROOT/'research/reading/merging-root-intake.json').open('x', encoding='utf-8', newline='\n') as handle:
    json.dump(record, handle, ensure_ascii=False, indent=2)
    handle.write('\n')
print(json.dumps(record, ensure_ascii=False))
