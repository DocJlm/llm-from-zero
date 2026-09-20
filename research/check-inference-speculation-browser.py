"""Record bounded 1308 browser actions only; never import or run a lab."""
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
if args.command and args.command[0] == 'eval' and not args.stdin_file:
    raise ValueError('All eval code must use --stdin-file and eval --stdin')
command = ['npx.cmd', '--yes', 'agent-browser@0.38.1', '--session', 'llm0-speculation-qa', *args.command]
result = subprocess.run(command, input=Path(args.stdin_file).read_text(encoding='utf-8') if args.stdin_file else None,
                        text=True, encoding='utf-8', capture_output=True, check=False)
item = {'label': args.label, 'utc': datetime.now(timezone.utc).isoformat(), 'command': command,
        'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
if args.stdin_file:
    item['stdin_code'] = Path(args.stdin_file).read_text(encoding='utf-8')
try:
    item['parsed'] = json.loads(result.stdout)
except json.JSONDecodeError:
    pass
target = Path('research/inference-speculation-browser.json')
record = json.loads(target.read_text(encoding='utf-8')) if target.exists() else {
    'schema_version': 1, 'session': 'llm0-speculation-qa', 'preview_port': 4286,
    'scope': '1308 UI only; 1307 pager transition only; no clipboard read, algorithm, model or lab runs',
    'startup': {'preview_session': 10820, 'open': 'Direct CLI first launch, exit 0; title and intended URL visible',
                'snapshot': 'Immediate direct CLI snapshot -i had full chapter and navigation',
                'errors': 'Immediate errors command exit 0 with empty output',
                'screenshot': 'research/screenshots/inference-speculation-startup.png'},
    'events': []}
record['events'].append(item)
target.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(result.stdout)
if result.stderr:
    print(result.stderr)
raise SystemExit(result.returncode)
