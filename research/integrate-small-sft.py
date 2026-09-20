"""Verify and integrate frozen Lab54 chapter; preserve author and earlier QA files."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
freeze = ROOT / 'research/reading/sft-training-lab-freeze.json'
assert hashlib.sha256(freeze.read_bytes()).hexdigest() == '22ab89d95fb5b7dbab9d83b9a2caa66d9e1abe0cb20c5791e44cb3c0ee82e6e5'
manifest = json.loads(freeze.read_text(encoding='utf8'))
for group in ['artifacts', 'inherited_sources']:
    for row in manifest[group]:
        raw = (ROOT / row['path']).read_bytes()
        assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
author = ROOT / 'research/reading/sft-drafts/small-sft-training.md'
target = ROOT / 'docs/zh-cn/course/10-finetuning/small-sft-training.md'
with target.open('xb') as f:
    f.write(author.read_bytes())
for source, destination in [('check-reward-intro.mjs', 'check-small-sft.mjs'),
                            ('check-reward-intro-browser.py', 'check-small-sft-browser.py')]:
    text = (ROOT / 'research' / source).read_text(encoding='utf8')
    text = text.replace('preferences-and-reward-models', 'small-sft-training')
    text = text.replace('Integrated reward-model chapter:', 'Integrated small SFT chapter:')
    text = text.replace('default=4230', 'default=4232').replace('reward-intro-browser-', 'small-sft-browser-')
    with (ROOT / 'research' / destination).open('x', encoding='utf8', newline='\n') as f:
        f.write(text)
report = {'allPassed': True, 'artifacts': len(manifest['artifacts']),
          'inherited_sources': len(manifest['inherited_sources']), 'author_sha256': hashlib.sha256(author.read_bytes()).hexdigest(),
          'freeze_sha256': hashlib.sha256(freeze.read_bytes()).hexdigest(), 'status': 'integrated_awaiting_site_acceptance'}
with (ROOT / 'research/reading/sft-root-intake.json').open('x', encoding='utf8') as f:
    json.dump(report, f, indent=2)
print(json.dumps(report))
