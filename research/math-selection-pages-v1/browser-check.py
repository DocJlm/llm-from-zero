"""Exercise local production pages in an existing isolated Playwright CLI session."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
label, cli = sys.argv[1:]
assert label in ('browser', 'metadata', 'controls')
code = (HERE / ('check-' + label + '.js')).read_text('utf8')
if label == 'metadata':
    rows = json.loads((ROOT/'research/catalog-editorial-repair-20261108.json').read_bytes())['reviewed_pages']
    expected = [{'slug':r['path'].removeprefix('docs/zh-cn/').removesuffix('.md'), 'add':r['add']} for r in rows]
    code = code.replace('__EXPECTED_FRONTMATTER__', json.dumps(expected, ensure_ascii=False))
result = subprocess.run(['node', cli, '-s=mathselection', 'run-code', code], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
log = result.stdout.decode('utf8', errors='replace')
(ROOT/'.references/math-selection-pages-v1'/(label+'-cli.log')).write_bytes(log.encode())
if result.returncode or '### Error' in log or '### Result\n' not in log:
    print(log[:3000])
    raise SystemExit(result.returncode or 1)
data, _ = json.JSONDecoder().raw_decode(log.split('### Result\n',1)[1].lstrip())
(HERE/(label+'.json')).write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())
print({k:len(v) if isinstance(v,list) else v for k,v in data.items()})
