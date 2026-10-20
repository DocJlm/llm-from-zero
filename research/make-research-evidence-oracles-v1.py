from pathlib import Path
import hashlib
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/116-evidence-reading'
OUT = ROOT / 'research/research-evidence-ui-oracles-v1'
OUT.mkdir(exist_ok=False)
spec = importlib.util.spec_from_file_location('lab116_arithmetic', LAB / 'check_arithmetic_v1.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
def identity(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
source = LAB / 'numeric-inputs-v1.json'
inputs = json.loads(source.read_text(encoding='utf-8'))
sources = [identity(source), identity(LAB / 'check_arithmetic_v1.py'), identity(LAB / 'results/reference-v1/arithmetic/report.json')]
oracles = {'scope': 'four existing pure-function calls for finite teaching states; not upstream analysis code or model execution',
           'sources': sources, 'cases': [{'p': p, 'relation': relation, 'result': module.formula_comparison(p, str(p if relation == 'same' else 0))}
                                       for p in [1, 2] for relation in ['same', 'orthogonal']]}
(OUT / 'oracles.json').write_text(json.dumps(oracles, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
data = {'input': inputs, 'sources': sources, 'primary_source': 'https://arxiv.org/abs/2106.09685v2',
        'locations': {'rates': 'v2 p5 §4.2 and footnote5', 'formula': 'v2 p23–24 appendix G'},
        'model_execution': False}
target = ROOT / 'docs/.vitepress/theme/data/research-evidence-examples.json'
assert not target.exists()
target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'pure_function_calls': 4, 'upstream_execution': False, 'sources': len(sources)}))
