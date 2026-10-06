"""Explicit transport and output-file faults; all processes here are protocol doubles."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'labs/94-task-state'))
from harness import Driver, diagnostics
from runtime import Inputs, write_json

p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True)
out = p.parse_args().output.resolve(); out.mkdir(parents=True, exist_ok=False)
inputs = Inputs(ROOT/'labs/94-task-state'); checks = []

class Process:
    pid = 0; returncode = None
    def __init__(self, mode): self.mode = mode; self.waits = []; self.kills = 0
    def poll(self): return self.returncode
    def kill(self): self.kills += 1
    def communicate(self, timeout):
        self.waits.append(timeout)
        if self.mode == 'normal': self.returncode = 0; return b'', b''
        if self.mode == 'first_io' or len(self.waits) % 2 == 0: raise OSError('authored pipe drain error')
        raise subprocess.TimeoutExpired('protocol double', timeout, output=b'partial', stderr=b'err')

for mode in ['drain_io', 'first_io', 'output_file_io']:
    directory = out/mode; (directory/'workers').mkdir(parents=True)
    first = Process('normal' if mode == 'output_file_io' else mode); second = Process('normal')
    driver = Driver(inputs, None, directory, {'concurrent_stale_writer': False, 'exits': [], 'terminal_reopens': 0}, {}, time.monotonic()+1)
    def start(*args, **kwargs):
        for index, process in enumerate([first, second]):
            driver.handles.append(dict(process=process, session=f'double-{index}', started=time.monotonic(), boundary='',
                                       resume=False, role='normal', executable='no actual process'))
        return driver.handles[0]
    driver.start = start
    original_write = Path.write_bytes
    def write_bytes(path, data):
        if mode == 'output_file_io' and path.name == 'double-0.stdout.bin': raise OSError('authored output file failure')
        return original_write(path, data)
    try:
        with patch.object(Path, 'write_bytes', write_bytes): execution = driver.execute()
        diagnostic = diagnostics(None, directory, None, execution) if not execution['cleanup_complete'] else 'not opened by this check'
        error = None
    except Exception as exc: execution = None; diagnostic = 'driver did not return'; error = f'{type(exc).__name__}: {exc}'
    wanted_waits = 1 if mode == 'output_file_io' else 2
    passed = (execution is not None and len(first.waits) == wanted_waits and len(second.waits) == 1
              and len(execution['workers']) == 2 and (directory/'parent.json').exists())
    if mode != 'output_file_io':
        passed = passed and first.kills == 1 and execution['failure']['type'] == 'cleanup_unknown' and diagnostic is None
    else:
        passed = passed and first.kills == 0 and bool(execution['failure']) and bool(execution['workers'][0].get('collection_error'))
    checks.append(dict(name=mode, passed=bool(passed), first_waits=first.waits, first_kills=first.kills,
                       second_waits=second.waits, error=error, execution=execution, diagnostic=diagnostic))
report = {'passed': all(x['passed'] for x in checks), 'scope': 'authored transport/filesystem doubles; zero real processes, models or databases',
          'source_sha256': hashlib.sha256((ROOT/'labs/94-task-state/harness.py').read_bytes()).hexdigest(), 'checks': checks}
write_json(out/'report.json', report)
print(json.dumps({'passed': report['passed'], 'checks': [{k:c[k] for k in ['name','passed','first_kills','error']} for c in checks]}))
raise SystemExit(0 if report['passed'] else 1)
