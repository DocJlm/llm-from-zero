"""Execute the integrated lab's one contextual Python fragment."""
from pathlib import Path
import importlib.util
import json
import re
import torch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('kda_published', ROOT / 'labs/31-kimi-linear/kda_memory.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
page = (ROOT / 'docs/zh-cn/labs/kimi-linear.md').read_text(encoding='utf-8')
blocks = re.findall(r'```python\n(.*?)```', page, re.S)
assert len(blocks) == 1
q, k, v, alpha, beta, initial = module.demo_inputs()
expected, _ = module.recurrent(q, k, v, alpha, beta, initial)
scope = dict(q=q, k=k, v=v, alpha=alpha, beta=beta, state=initial.clone(), torch=torch)
outputs = []
for t in range(len(q)):
    scope['t'] = t
    exec(compile(blocks[0], 'published lab contextual snippet', 'exec'), scope)
    outputs.append(scope['output'])
torch.testing.assert_close(torch.stack(outputs), expected, atol=0, rtol=0)
text = (ROOT / 'docs/zh-cn/models/kimi-linear.md').read_text(encoding='utf-8')
assert r'\,\operatorname{softplus}' in text and r'\,operatorname' not in text
result = {'status': 'passed', 'python_blocks': 1, 'context': 'six demo positions with documented tensors/state',
          'all_six_outputs_equal_reference': True, 'softplus_typesetting_corrected': True}
(ROOT / 'research/kimi-linear-published-snippets.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print('One integrated contextual Python block executed across all six positions; outputs exact.')
