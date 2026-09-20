"""Accept the reviewed Lab52 candidate; preserve frozen author inputs and outputs."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
READ = ROOT / 'research/reading'
freeze = READ / 'diffusion-language-drafts/lab52-freeze.json'
assert hashlib.sha256(freeze.read_bytes()).hexdigest() == 'c3d4edad7894847867979359e7a5b474ab4034257df8b1a8459b32af0032f994'
manifest = json.loads(freeze.read_text(encoding='utf-8'))
for item in manifest['files']:
    path = ROOT / item['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], item['path']
    assert path.stat().st_size == item['bytes'], item['path']
source = READ / 'diffusion-language-drafts/diffusion-language-models.md'
expected = 'c75e45a94331c1a7c9493c07dc8399e13e0e0d3daed6697177da7ad485894576'
assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
text = source.read_text(encoding='utf-8')
assert text.count('::: details 解答') == 6 and text.count('\n:::\n') == 6
text = text.replace('::: details 解答', '<details>\n<summary>查看解答</summary>')
text = text.replace('\n:::\n', '\n</details>\n')
target = ROOT / 'docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md'
with target.open('x', encoding='utf-8', newline='\n') as stream:
    stream.write(text)
result = {'scope': 'full root chapter, five core Python files and README review; new-fixture 144 directional checks and 12 decode paths passed; website acceptance pending',
    'author_freeze_sha256': hashlib.sha256(freeze.read_bytes()).hexdigest(),
    'frozen_files_verified': len(manifest['files']), 'source': source.relative_to(ROOT).as_posix(),
    'source_sha256': expected, 'target': target.relative_to(ROOT).as_posix(),
    'target_initial_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'changes': ['Convert six VitePress details containers to explicit HTML details for consistent static and browser checks.']}
with (READ / 'diffusion-language-integration.json').open('x', encoding='utf-8') as stream:
    stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
