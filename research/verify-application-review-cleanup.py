"""Real owned-child timeout plus an explicit cleanup-unknown protocol double."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'labs/94-task-state'))
from harness import collect_owned, Driver, diagnostics, CLEANUP_GRACE_SECONDS
from runtime import Inputs, write_json


def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', required=True, type=Path)
    out = p.parse_args().output.resolve(); out.mkdir(parents=True, exist_ok=False)
    begin = time.monotonic()
    process = subprocess.Popen([sys._base_executable, '-u', '-c',
        'import time; print("owned-child-started", flush=True); time.sleep(30)'],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    observed = collect_owned(process, 0.2)
    elapsed = time.monotonic()-begin
    for name in ['stdout', 'stderr']:
        (out/(name+'.bin')).write_bytes(observed.pop(name))
    actual = {'passed': observed['timed_out'] and observed['cleanup_complete'] and elapsed < 4,
              'pid': process.pid, 'exit_code': process.returncode, 'elapsed_seconds': elapsed, **observed}

    class UnconfirmedProcess:
        """No process launched. Both waits deliberately exhaust their supplied budgets."""
        pid = 0; returncode = None
        def __init__(self): self.timeouts = []; self.kills = 0
        def poll(self): return None
        def kill(self): self.kills += 1
        def communicate(self, timeout):
            self.timeouts.append(timeout)
            raise subprocess.TimeoutExpired('explicit protocol double', timeout, output=b'', stderr=b'')

    folder = out/'unconfirmed'; (folder/'workers').mkdir(parents=True)
    inputs = Inputs(ROOT/'labs/94-task-state')
    fake = UnconfirmedProcess()
    driver = Driver(inputs, None, folder, {'concurrent_stale_writer': False, 'exits': [], 'terminal_reopens': 1},
                    {}, time.monotonic()+0.2)
    def start(*args, **kwargs):
        handle = dict(process=fake, session='explicit-double', started=time.monotonic(), boundary='',
                      resume=False, role='normal', executable='no actual process')
        driver.handles.append(handle); return handle
    driver.start = start
    execution = driver.execute()
    diagnostic = diagnostics(None, folder, None, execution)
    unknown = {'passed': len(driver.handles) == 1 and fake.kills == 1 and len(fake.timeouts) == 2
               and fake.timeouts[-1] == CLEANUP_GRACE_SECONDS and not execution['cleanup_complete']
               and execution['failure']['type'] == 'cleanup_unknown' and diagnostic is None,
               'launched_real_processes': 0, 'start_calls': len(driver.handles), 'kill_calls': fake.kills,
               'timeouts': fake.timeouts, 'execution': execution, 'diagnostic': diagnostic}
    report = {'passed': actual['passed'] and unknown['passed'], 'real_owned_child': actual,
              'cleanup_unknown_double': unknown, 'model_calls': 0}
    write_json(out/'report.json', report)
    print(json.dumps({'passed': report['passed'], 'real_elapsed_seconds': elapsed, 'real_exit_code': process.returncode,
                      'unknown_skips_restart_and_database': unknown['passed']}))
    return 0 if report['passed'] else 1


if __name__ == '__main__': raise SystemExit(main())
