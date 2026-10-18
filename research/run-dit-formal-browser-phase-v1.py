"""Run one named Playwright CLI phase and preserve its unmodified output."""
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2 or not re.fullmatch(r'[a-z0-9-]+', sys.argv[1]):
    raise SystemExit('Pass one ASCII phase name')
phase = sys.argv[1]
folder = ROOT / 'output/playwright/dit1614-formal'
script = folder / (phase + '.js')
output = folder / (phase + '.json')
log = folder / (phase + '-cli.txt')
assert script.is_file() and not output.exists() and not log.exists()
command = f'npx --yes --package @playwright/cli playwright-cli --session dit1614formal run-code --filename output/playwright/dit1614-formal/{phase}.js'
result = subprocess.run(['cmd', '/d', '/c', command], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
log.write_bytes((result.stdout+'\n'+result.stderr).encode('utf-8'))
if '### Result' in result.stdout:
    tail = result.stdout.split('### Result', 1)[1].lstrip()
    report, _ = json.JSONDecoder().raw_decode(tail)
else:
    report = {'passed': False, 'error': 'CLI did not return a JSON result; inspect preserved output'}
report['cli_exit_code'] = result.returncode
output.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
print(json.dumps(report, ensure_ascii=False))
raise SystemExit(0 if result.returncode == 0 and report.get('passed', True) else 1)
