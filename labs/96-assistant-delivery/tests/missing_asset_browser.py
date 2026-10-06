"""P06: serve an actual copied static bundle with one JS file absent.

The isolated static server only serves the copied files. No API or successful
application state is fabricated. The original wheel is never modified.
"""
import argparse
import functools
import hashlib
import http.server
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import zipfile


def main():
    p = argparse.ArgumentParser(); p.add_argument('--wheel', type=Path, required=True)
    p.add_argument('--browser', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    original = hashlib.sha256(args.wheel.read_bytes()).hexdigest()
    actions = []

    def browser(command):
        options = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if command[0] == 'open' else dict(capture_output=True)
        result = subprocess.run([str(args.browser), '--session', 'lab96-missing', *command], **options,
                                text=True, encoding='utf-8', errors='replace', timeout=45,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        item = dict(command=command, exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr)
        actions.append(item)
        (args.out / 'actions.json').write_text(json.dumps(actions, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        print(json.dumps(item, ensure_ascii=False), flush=True)
        return result

    responses = []
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_): pass
        def send_response(self, code, message=None):
            responses.append(dict(path=self.path, status=code))
            super().send_response(code, message)

    with tempfile.TemporaryDirectory(prefix='lab96-missing-assets-') as temp:
        root = Path(temp)
        with zipfile.ZipFile(args.wheel) as z:
            manifest = json.loads(z.read('llm_study_assistant/web-assets-manifest.json'))
            missing = next(e['path'] for e in manifest['files'] if e['path'].endswith('.js'))
            for entry in manifest['files']:
                path = root / entry['path']; path.parent.mkdir(parents=True, exist_ok=True)
                raw = z.read('llm_study_assistant/web/' + entry['path'])
                assert hashlib.sha256(raw).hexdigest() == entry['sha256']
                path.write_bytes(raw)
        target = (root / missing).resolve(); assert target.is_relative_to(root.resolve())
        target.unlink()
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(root)))
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}); thread.start()
        try:
            browser(['open', f'http://127.0.0.1:{server.server_port}/'])
            browser(['wait', '--load', 'networkidle'])
            browser(['set', 'viewport', '1440', '1000'])
            browser(['screenshot', str((args.out / 'missing-js.png').resolve())])
            browser(['snapshot', '-i'])
            browser(['console']); browser(['errors'])
            result = browser(['eval', "JSON.stringify({body:document.body.innerText,controls:document.querySelectorAll('button,input,textarea').length,appChildren:document.getElementById('app').children.length})"])
            observed = json.loads(json.loads(result.stdout))
            assert any(r['path'] == '/' + missing and r['status'] == 404 for r in responses)
            passed = '尚未就绪' in observed['body'] and observed['controls'] == 0
            report = dict(case_id='P06', passed=passed, observed=observed, intentionally_removed=missing,
                          original_wheel_sha256=original, original_wheel_unchanged=hashlib.sha256(args.wheel.read_bytes()).hexdigest()==original,
                          static_copy_server_only=True, application_API_run=False, model_calls=0, actual_responses=responses)
        finally:
            browser(['close']); server.shutdown(); server.server_close(); thread.join(timeout=3)
        report['server_thread_closed'] = not thread.is_alive()
        (args.out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        print('P06', passed, flush=True)
        return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
