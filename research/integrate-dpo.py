"""Accept the DPO revision with an explicit historical draft mapping."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()

def check(row, mapped=None):
    path = mapped or row['path']
    raw = (ROOT / path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row['sha256'], path
    if 'bytes' in row:
        assert len(raw) == row['bytes'], path

revision_path = 'research/reading/dpo-lab-chapter-revision-freeze.json'
assert sha(revision_path) == 'aff74c20977261d728e04f5ba9c8b3b53f34cd1f8e94a13e7095e745b101a805'
revision = json.loads((ROOT / revision_path).read_text(encoding='utf8'))
for row in revision['files']:
    check(row)
for key in ('prior_freeze', 'editor_review_freeze', 'unchanged_formal_report'):
    check(revision[key])
for row in revision['prior_files_and_dependencies_verified']:
    check({'path': row['verified_at'], 'sha256': row['sha256']})
editor = json.loads((ROOT / revision['editor_review_freeze']['path']).read_text(encoding='utf8'))
for group in ('products', 'input_identities_not_full_read_claim'):
    for row in editor[group]:
        check(row, revision['original_draft_archive_mapping'].get(row['path']))

author = ROOT / 'research/reading/dpo-drafts/direct-preference-optimization.md'
target = ROOT / 'docs/zh-cn/course/10-finetuning/direct-preference-optimization.md'
content = author.read_text(encoding='utf8')
replacements = {
    '第三个候选得到更多质量。': '第三个候选的概率增加了。',
    '第三候选吸收了质量。': '第三个候选的概率增加了。',
}
for before, after in replacements.items():
    assert content.count(before) == 1
    content = content.replace(before, after)
with target.open('x', encoding='utf8', newline='\n') as f:
    f.write(content)

for source, destination in [('check-small-sft.mjs', 'check-dpo.mjs'),
                            ('check-small-sft-browser.py', 'check-dpo-browser.py')]:
    text = (ROOT / 'research' / source).read_text(encoding='utf8')
    text = text.replace('small-sft-training', 'direct-preference-optimization')
    text = text.replace('Integrated small SFT chapter:', 'Integrated DPO chapter:')
    text = text.replace('default=4232', 'default=4234').replace('small-sft-browser-', 'dpo-browser-')
    with (ROOT / 'research' / destination).open('x', encoding='utf8', newline='\n') as f:
        f.write(text)

report = {
    'allPassed': True, 'revision_files': len(revision['files']),
    'prior_files_and_dependencies': len(revision['prior_files_and_dependencies_verified']),
    'editor_products': len(editor['products']),
    'editor_input_identities': len(editor['input_identities_not_full_read_claim']),
    'historical_draft_mapping': revision['original_draft_archive_mapping'],
    'author_sha256': hashlib.sha256(author.read_bytes()).hexdigest(),
    'formal_initial_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'formal_prose_changes': replacements,
    'status': 'integrated_pending_website_acceptance',
}
with (ROOT / 'research/reading/dpo-root-intake.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print(json.dumps(report, ensure_ascii=False))
