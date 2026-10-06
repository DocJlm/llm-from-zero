"""Fresh external install for the bounded repair acceptance, never source imports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
for name in ['wheel', 'out', 'browser']: p.add_argument('--'+name, required=True, type=Path)
p.add_argument('--save-check', action='store_true')
a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
env = {k: v for k, v in os.environ.items() if k.upper() not in ['PYTHONPATH', 'PYTHONHOME']}
env['PYTHONUTF8'] = '1'
setup = []
with tempfile.TemporaryDirectory(prefix='lab96-review-install-') as scratch:
    scratch = Path(scratch); venv = scratch/'venv'; python = venv/'Scripts/python.exe'
    for command in [[sys.executable, '-m', 'venv', str(venv)], [str(python), '-m', 'pip', 'install', str(a.wheel.resolve())]]:
        result = subprocess.run(command, cwd=scratch, env=env, capture_output=True, text=True, encoding='utf-8', timeout=180)
        setup.append(dict(command=command, exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out/'setup.json').write_text(json.dumps(setup, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        assert result.returncode == 0; print('SETUP', result.returncode, flush=True)
    driver = scratch/'driver.py'; shutil.copyfile(root/'research/application-review-installed-session.py', driver)
    old = json.loads((root/'labs/96-assistant-delivery/results/installed-browser-v2/UI-cancelled.json').read_bytes())
    reviewed = next(v for v in old['attempts'] if (v.get('review') or {}).get('overall') == 'supported')
    view = scratch/'reviewed.json'; view.write_text(json.dumps(reviewed, ensure_ascii=False), encoding='utf-8')
    identity = dict(wheel_sha256=hashlib.sha256(a.wheel.read_bytes()).hexdigest(),
                    driver_sha256=hashlib.sha256(driver.read_bytes()).hexdigest(),
                    reviewed_view_sha256=hashlib.sha256(view.read_bytes()).hexdigest(), application_from_source=False)
    (out/'input-identity.json').write_text(json.dumps(identity, indent=2)+'\n', encoding='utf-8')
    result = subprocess.run([str(python), '-I', '-X', 'utf8', '-B', str(driver), '--work', str(scratch/'workspace'),
        '--out', str(out), '--browser', str(a.browser.resolve()), '--reviewed', str(view),
        *(['--save-check'] if a.save_check else [])], cwd=scratch, env=env)
    assert result.returncode == 0
print('INSTALLED REPAIR SESSION CLOSED; temporary environment removed', flush=True)
