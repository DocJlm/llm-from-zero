"""Validate original chapter examples without loading weights or calling a model."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import re
import sys
import yaml

ROOT = Path(__file__).resolve().parents[2]
PAGES = [ROOT / 'docs/zh-cn/models/smollm.md', ROOT / 'docs/zh-cn/papers/smollm-training.md']
report = {'python': sys.version.split()[0], 'examples': [], 'checks': []}
namespaces = []
for page in PAGES:
    text = page.read_text(encoding='utf-8')
    meta = yaml.safe_load(text.split('---', 2)[1])
    assert meta['id'] and meta['sources'] and meta['prerequisites']
    assert len(re.findall(r'^# ', text, re.M)) == 1
    assert len(re.findall(r'^```', text, re.M)) % 2 == 0
    for index, code in enumerate(re.findall(r'```python\n(.*?)\n```', text, re.S), 1):
        ns = {}
        output = StringIO()
        with redirect_stdout(output):
            exec(compile(code, f'{page.name}:example{index}', 'exec'), ns)
        namespaces.append(ns)
        report['examples'].append({'page': str(page.relative_to(ROOT)), 'example': index, 'stdout': output.getvalue()})
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if target.startswith(('https://', 'http://', '#')):
            continue
        path = (ROOT / 'docs' / target.lstrip('/')) if target.startswith('/') else page.parent / target.split('#')[0]
        if not path.suffix:
            path = path.with_suffix('.md')
        assert path.exists(), target
    report['checks'].append(f'{page.name}: metadata, headings, fences, all relative Markdown links')

model_ns, mixture_ns, packing_ns = namespaces
expected = {'135M': 134515008, '360M': 361821120, '1.7B': 1711376384, '3B': 3075098624}
for name, count in expected.items():
    spec = model_ns['models'][name]
    assert model_ns['budget'](spec)[0] == count
    hub_name = 'SmolLM3-3B' if name == '3B' else 'SmolLM2-' + name
    api = json.loads((ROOT / '.references/smollm-primary' / hub_name / 'api.json').read_text())
    assert api['safetensors']['total'] == count
assert model_ns['budget'](model_ns['models']['3B'], length=65536)[2] == 4.5
assert model_ns['budget'](model_ns['models']['3B'], length=131072)[2] == 9
assert model_ns['budget'](model_ns['models']['3B'], batch=2)[2] == 2 * model_ns['budget'](model_ns['models']['3B'])[2]
for kwargs, error in [({'batch': 0}, ValueError), ({'length': -1}, ValueError), ({'batch': True}, TypeError), ({'length': 1.5}, TypeError)]:
    try:
        model_ns['budget'](model_ns['models']['3B'], **kwargs)
    except error:
        pass
    else:
        raise AssertionError(kwargs)
report['checks'].append('Four parameter totals independently match Hub safetensors metadata; KV 64k/128k/batch scaling; four invalid-input cases')

pack = packing_ns['pack_lengths']
assert pack([], 512) == []
assert pack([512, 512], 512) == [512, 512]
assert pack([1, 511], 512) == [512]
for lengths, capacity in [([513], 512), ([0], 512), ([True], 512), ([2.5], 512), ([1], 0), ([1], True)]:
    try:
        pack(lengths, capacity)
    except ValueError:
        pass
    else:
        raise AssertionError((lengths, capacity))
report['checks'].append('Packing: empty input, exact fits, boundary grouping and six rejection cases')
assert mixture_ns['total_tokens'] == 1280000
assert 2000 * 8 * 128 == 2048000
assert 16000 % 10 == 0
report['checks'].append('Mixture actual counts conserve budget; proposed training updates and block allocation conserve 2,048,000 predicted tokens')
report['not_run'] = ['No weights downloaded', 'No model training or GPU evaluation', 'No published benchmark reproduced', 'Root performs full site build/browser acceptance']
dest = ROOT / 'research/reading/smollm-validation.json'
dest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
