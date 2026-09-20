"""Record bounded agent-browser UI observations; never imports or runs any lab."""
from pathlib import Path
import argparse
import json
import subprocess
from datetime import datetime, timezone

parser = argparse.ArgumentParser()
parser.add_argument('--label', required=True)
parser.add_argument('--stdin-file')
parser.add_argument('command', nargs=argparse.REMAINDER)
args = parser.parse_args()
command = ['npx.cmd', '--yes', 'agent-browser@0.38.1', '--session', 'llm0-affine-qa', *args.command]
result = subprocess.run(command, input=Path(args.stdin_file).read_text(encoding='utf-8') if args.stdin_file else None,
                        text=True, encoding='utf-8', capture_output=True, check=False)
item = {'label': args.label, 'utc': datetime.now(timezone.utc).isoformat(), 'command': command,
        'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
try:
    item['parsed'] = json.loads(result.stdout)
except json.JSONDecodeError:
    pass
target = Path('research/inference-affine-browser.json')
record = json.loads(target.read_text(encoding='utf-8')) if target.exists() else {
    'schema_version': 1, 'session': 'llm0-affine-qa', 'preview_port': 4282,
    'scope': '1306 UI only; no browser clipboard read, model or lab runs',
    'initial_startup': 'Preview session 56225 started, then immediate open/snapshot/errors/screenshot. Startup CLI snapshot output truncated at tool display; screenshot viewed. First mobile screenshot viewed.',
    'events': []}
record['events'].append(item)
target.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(result.stdout)
if result.stderr:
    print(result.stderr)
raise SystemExit(result.returncode)
