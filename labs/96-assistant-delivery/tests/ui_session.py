"""Owned local preview + interactive agent-browser driver; never archive a token."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from llm_study_assistant.runtime import Runtime
from llm_study_assistant.server import HTTPService


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--browser', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    sequence = 0
    with tempfile.TemporaryDirectory(prefix='lab96-ui-') as work:
        with Runtime(work, initialize=True) as app:
            service = HTTPService(app, port=0)
            secret = service.capability

            def emit(record):
                safe = json.dumps(record, ensure_ascii=False).replace(secret, '[REDACTED]')
                with (args.out / 'actions.jsonl').open('a', encoding='utf-8') as stream:
                    stream.write(safe + '\n')
                print(safe, flush=True)

            def browser(command, *, sensitive=False):
                nonlocal sequence
                sequence += 1
                # A newly spawned Windows daemon may inherit captured pipes.
                # Wait on the direct open command, without waiting for daemon EOF.
                options = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if command[0] == 'open' else dict(capture_output=True)
                try:
                    process = subprocess.run([str(args.browser), '--session', 'lab96-ui', *command],
                                             **options, text=True, encoding='utf-8', errors='replace',
                                             timeout=50, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
                except subprocess.TimeoutExpired:
                    emit(dict(sequence=sequence, command='sensitive' if sensitive else command, error='driver_timeout'))
                    raise RuntimeError('driver_timeout') from None
                emit(dict(sequence=sequence, command=['fill', 'capability', '[REDACTED]'] if sensitive else command,
                          exit_code=process.returncode, stdout=process.stdout, stderr=process.stderr))
                return process.returncode

            try:
                service.start()
                emit(dict(origin=service.origin, workspace='temporary, not archived', code_snapshot=app.code_sha))
                for command in (['open', service.origin + '/'], ['wait', '--load', 'networkidle'],
                                ['set', 'viewport', '1440', '1000'],
                                ['screenshot', str((args.out / '01-connection-desktop.png').resolve())],
                                ['snapshot', '-i'], ['errors'], ['console'],
                                ['eval', "JSON.stringify({content:document.body.innerText.trim().length,overlay:!!document.querySelector('vite-error-overlay,.vite-error-overlay'),width:innerWidth,scroll:document.documentElement.scrollWidth})"]):
                    if browser(command):
                        raise RuntimeError('initial_browser_check_failed')
                for line in sys.stdin:
                    request = json.loads(line)
                    if request.get('action') == 'close':
                        break
                    if request.get('action') == 'fill_capability':
                        browser(['fill', request['ref'], secret], sensitive=True)
                    else:
                        browser(request['browser'])
            finally:
                browser(['close'])
                service.close()
                emit(dict(closed=True, http_closed=not service.thread.is_alive(),
                          scheduler_closed=not service.scheduler.thread.is_alive()))


if __name__ == '__main__':
    main()
