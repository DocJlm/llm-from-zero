"""Re-run the nine unrecorded E cases with NumPy scalar JSON support only."""
from pathlib import Path
import ast
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIGINAL = HERE/'e_evaluation_probe.py'


def main():
    first=json.loads((HERE/'results/e-evaluation-first-v1/failure.json').read_bytes())
    for row in first['inputs']:
        b=(ROOT/row['path']).read_bytes()
        assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
    tree=ast.parse(ORIGINAL.read_text(encoding='utf8'))
    report_dump=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                 and n.func.attr=='dumps' and n.args and isinstance(n.args[0],ast.Name) and n.args[0].id=='report']
    assert len(report_dump)==1
    report_dump[0].keywords.append(ast.keyword(arg='default',value=ast.parse('lambda value: value.item()',mode='eval').body))
    entry=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    position=next(i for i,n in enumerate(entry.body) if isinstance(n,ast.Try))
    entry.body[position:position]=ast.parse('''
report['inputs'] += [identity(HERE/'E_REPORT_RECHECK_V1.md'), identity(HERE/'e_evaluation_report_recheck_v1.py'), identity(HERE/'results/e-evaluation-first-v1/failure.json')]
report['recheck_reason'] = 'First execution lost report to NumPy int32 JSON TypeError; no per-case acceptance was available'
report['harness_change'] = 'JSON default only: NumPy scalar .item(); source definitions and assertions unchanged'
''').body
    ast.fix_missing_locations(tree)
    env={'__name__':'e_report_recheck','__file__':str(ORIGINAL)}
    exec(compile(tree,str(ORIGINAL),'exec'),env)
    env['main']()


if __name__=='__main__':main()
