from pathlib import Path
D=Path(__file__).resolve().parent
s=(D/'check-queue.py').read_text('utf8').replace("root=L/'runs/queue-v1'","root=L/'runs/queue-v2'")
s=s.replace("D/'killed-queue.log'","D/'killed-queue-v2.log'").replace("D/'overlap-rejection.log'","D/'overlap-rejection-v2.log'").replace("D/'queue-checks.json'","D/'queue-checks-v2.json'")
s=s.replace("proc=subprocess.Popen(command,cwd=R", "kill_command=command[:4]+[str(D/'kill-target.py'),str(D/'kill-target-pid.json'),*command[4:]]\nproc=subprocess.Popen(kill_command,cwd=R")
s=s.replace("proc.kill();exit_code=proc.wait(timeout=15)","""worker=json.loads((D/'kill-target-pid.json').read_text('utf8'))
    if os.name=='nt':
        killed=subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
        (D/'kill-tree.log').write_bytes(killed.stdout+killed.stderr)
        assert killed.returncode==0,'owned process tree termination failed'
    else:proc.kill()
    exit_code=proc.wait(timeout=15)""")
s=s.replace("if proc.poll() is None:proc.kill();proc.wait(timeout=15)","""if proc.poll() is None:
        if os.name=='nt':subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
        else:proc.kill()
        proc.wait(timeout=15)""")
s=s.replace("before={p.name:sha(p)","""release_deadline=time.monotonic()+5
while True:
    try:
        with Lease(root/'crashed/queue.lock'):pass
        break
    except QueueBusy:
        if time.monotonic()>release_deadline:raise
        time.sleep(.02)
before={p.name:sha(p)""")
s=s.replace("'pid':proc.pid,'confirmed_live_before_kill'", "'pid':proc.pid,'worker_identity':worker,'confirmed_live_before_kill'")
with (D/'check-queue-v2.py').open('x',encoding='utf8',newline='\n') as f:f.write(s)
