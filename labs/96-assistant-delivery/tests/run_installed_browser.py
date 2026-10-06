"""Install a selected wheel into a fresh external venv and own its UI session."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    p = argparse.ArgumentParser(); p.add_argument('--wheel', required=True, type=Path)
    p.add_argument('--browser', required=True, type=Path); p.add_argument('--out', required=True, type=Path)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    lab = Path(__file__).resolve().parents[1]
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
    env['PYTHONUTF8'] = '1'
    setup = []
    with tempfile.TemporaryDirectory(prefix='lab96-installed-ui-') as temp:
        root = Path(temp); venv = root / 'venv'; work = root / 'reader-workspace'
        for command in ([sys.executable, '-m', 'venv', str(venv)],
                        [str(venv / 'Scripts/python.exe'), '-m', 'pip', 'install', str(args.wheel.resolve())]):
            result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, encoding='utf-8', timeout=180)
            setup.append(dict(command=command, exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
            (out/'setup.json').write_text(json.dumps(setup,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            assert result.returncode == 0, result.stderr
            print('SETUP', result.returncode, flush=True)
        driver = root / 'installed_ui_session.py'; fixture = root / 'n01.json'
        shutil.copy2(lab/'tests/installed_ui_session.py', driver)
        shutil.copy2(lab/'fixtures/network/n01.json', fixture)
        (out/'input-identity.json').write_text(json.dumps(dict(wheel_sha256=hashlib.sha256(args.wheel.read_bytes()).hexdigest(),
            driver_sha256=hashlib.sha256(driver.read_bytes()).hexdigest(), fixture_sha256=hashlib.sha256(fixture.read_bytes()).hexdigest(),
            application_from_source=False),indent=2)+'\n',encoding='utf-8')
        result = subprocess.run([str(venv/'Scripts/python.exe'), '-I', '-X', 'utf8', '-B', str(driver),
            '--work', str(work), '--fixture', str(fixture), '--browser', str(args.browser.resolve()), '--out', str(out)], cwd=root, env=env)
        assert result.returncode == 0
    print('INSTALLED UI SESSION CLOSED; temporary environment removed', flush=True)


if __name__ == '__main__': main()
