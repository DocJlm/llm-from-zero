"""Only recheck C404-C406 after supplying the omitted upstream module constant."""
from pathlib import Path
import ast
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIGINAL = HERE/'c4_release_probe.py'
FIRST = HERE/'results/c4-release-first-v1/report.json'
SPEC = HERE/'C4_SAMPLER_RECHECK_V1.md'


def main():
    first=json.loads(FIRST.read_bytes())
    assert [r['id'] for r in first['checks'] if not r['passed']]==['C404','C405','C406']
    for row in first['inputs']:
        b=(ROOT/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
    tree=ast.parse(ORIGINAL.read_text(encoding='utf8'))
    entry=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    env=next(n for n in ast.walk(entry) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='env' for t in n.targets))
    module_path=ROOT/'.references/multimodal-video-generation/cogvideox-sat-v1/code/sat/sgm/modules/diffusionmodules/sampling.py'
    module_tree=ast.parse(module_path.read_text(encoding='utf8'))
    constant=next(n for n in module_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DEFAULT_GUIDER' for t in n.targets))
    assert constant.lineno==23
    env.value.keywords.append(ast.keyword(arg='DEFAULT_GUIDER',value=constant.value))
    cases=next(n for n in ast.walk(entry) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cases' for t in n.targets))
    assert len(cases.value.elts)==7;cases.value.elts=cases.value.elts[3:6]
    enum=next(n for n in ast.walk(entry) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='enumerate')
    assert ast.literal_eval(enum.args[1])==401;enum.args[1]=ast.Constant(404)
    expected=[n for n in ast.walk(entry) if isinstance(n,ast.Compare) and any(isinstance(c,ast.Subscript) and isinstance(c.value,ast.Name) and c.value.id=='inputs' and isinstance(c.slice,ast.Constant) and c.slice.value=='expected_checks' for c in n.comparators)]
    assert len(expected)==1;expected[0].comparators=[ast.Constant(3)]
    position=next(i for i,n in enumerate(entry.body) if isinstance(n,ast.Try))
    metadata=ast.parse('''
report['inputs'] += [identity(HERE/'c4_sampler_recheck_v1.py'), identity(HERE/'C4_SAMPLER_RECHECK_V1.md'), identity(HERE/'results/c4-release-first-v1/report.json')]
report['recheck_scope'] = ['C404','C405','C406']
report['harness_change'] = 'Inject original sampling.py:23 DEFAULT_GUIDER; select failed three cases; source bodies and expectations unchanged'
report['prior_checks_rerun'] = 'only the three construction failures, no formerly passed case'
''').body
    entry.body[position:position]=metadata
    ast.fix_missing_locations(tree)
    environment={'__name__':'c4_recheck_harness','__file__':str(ORIGINAL)}
    exec(compile(tree,str(ORIGINAL),'exec'),environment)
    environment['main']()


if __name__=='__main__':main()
