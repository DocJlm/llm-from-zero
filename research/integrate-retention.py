"""Integrate the reviewed retention chapter without changing frozen author files."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
freeze = ROOT / 'research/reading/retention-review-freeze.json'
assert hashlib.sha256(freeze.read_bytes()).hexdigest() == 'a1be38020dff79103ee41dde4e98d31015f9eeed5ec4d3a365eac7f740a527ca'
package = json.loads(freeze.read_text('utf-8'))
for item in package['products'] + package['source_identities']:
    raw = (ROOT / item['path']).read_bytes()
    assert len(raw) == item['bytes'] and hashlib.sha256(raw).hexdigest() == item['sha256'], item['path']
candidate = ROOT / 'research/reading/retention-drafts/checking-retained-abilities.md'
assert hashlib.sha256(candidate.read_bytes()).hexdigest() == '78338a5d7864fbee610e6c98faf7bd6fbc4e9fc1f594c216a2b8226f64f0e8ef'
text = candidate.read_text('utf-8')
edits = {
    '固定新旧任务和计分合同': '固定新旧任务和计分规则',
    '比较合同包括': '需要固定的比较条件包括',
    '相关样本会让按12次独立试验理解的把握过强。': '把相关样本当成12次独立试验，可能高估结论的把握。',
}
for before, after in edits.items():
    assert text.count(before) == 1, before
    text = text.replace(before, after)
target = ROOT / 'docs/zh-cn/course/10-finetuning/checking-retained-abilities.md'
with target.open('x', encoding='utf-8', newline='\n') as f:
    f.write(text)
for src, dest in [('check-distillation.mjs', 'check-retention.mjs'), ('check-distillation-browser.py', 'check-retention-browser.py')]:
    content = (ROOT / 'research' / src).read_text('utf-8')
    content = content.replace('learning-from-a-teacher', 'checking-retained-abilities')
    content = content.replace('Integrated distillation chapter:', 'Integrated retention chapter:')
    content = content.replace('default=4236', 'default=4238').replace('distillation-browser-', 'retention-browser-')
    with (ROOT / 'research' / dest).open('x', encoding='utf-8', newline='\n') as f:
        f.write(content)
result = {'status': 'integrated_pending_site_review', 'products_verified': len(package['products']),
          'sources_verified': len(package['source_identities']), 'freeze_sha256': hashlib.sha256(freeze.read_bytes()).hexdigest(),
          'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
          'initial_formal_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'root_text_edits': edits}
with (ROOT / 'research/reading/retention-root-intake.json').open('x', encoding='utf-8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(result, ensure_ascii=False))
