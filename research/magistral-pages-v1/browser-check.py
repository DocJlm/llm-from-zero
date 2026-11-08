"""Run the saved browser exercise in the dedicated Playwright CLI session."""
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QA = ROOT / '.references' / HERE.name
label = sys.argv[1]
script = HERE / ('check-' + label + '.js')
cli = Path(sys.argv[2]).resolve()
completed = subprocess.run(['node', str(cli), '-s=magistralpages', 'run-code', script.read_text('utf8')],
                           cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
log = completed.stdout.decode('utf8', errors='replace')
(QA / (label + '-cli.log')).write_text(log, encoding='utf8')
if completed.returncode or '### Error' in log or '### Result\n' not in log:
    print(log[:2500])
    raise SystemExit(completed.returncode or 1)
result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
(HERE / (label + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in result.items()},ensure_ascii=False))
