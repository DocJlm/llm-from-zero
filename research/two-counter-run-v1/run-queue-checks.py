from pathlib import Path
import copy,ctypes,hashlib,json,os,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json
from prefix_queue import load_checkpoint,load_json
model=L/'neural-runs/core-v1/continuous/inference.pt';inputs=D/'queue-requests.jsonl';root=L/'queues/run-v1';root.mkdir(parents=True,exist_ok=False)
events=[]
def command(label,out,extra=None,kill=False):
    args=[sys.executable,'-B','-X','utf8',str(L/'prefix_queue_cli.py'),'run','--model',str(model),'--requests',str(inputs),'--out',str(out),*(extra or [])]
    log=D/(label+'.log');started=time.monotonic()
    with log.open('xb') as stream:
        p=subprocess.Popen(args,cwd=R,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        verification=None
        if kill:
            assert os.name=='nt';deadline=time.monotonic()+90;ready=None
            while time.monotonic()<deadline:
                try:ready=load_json(out/'fault-ready.json')
                except (FileNotFoundError,PermissionError):pass
                if ready:break
                if p.poll() is not None:raise AssertionError('worker exited before fault readiness: '+log.read_text(encoding='utf8')[-2500:])
                time.sleep(.05)
            assert ready is not None,'worker still pending but fault not observed within bounded test'
            assert ready['worker_pid']==p.pid or ready['parent_pid']==p.pid,'unexpected worker lineage'
            dll=ctypes.WinDLL('kernel32',use_last_error=True)
            dll.OpenProcess.argtypes=[ctypes.c_uint,ctypes.c_int,ctypes.c_uint];dll.OpenProcess.restype=ctypes.c_void_p
            dll.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)];dll.GetExitCodeProcess.restype=ctypes.c_int
            dll.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];dll.TerminateProcess.restype=ctypes.c_int
            dll.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint];dll.WaitForSingleObject.restype=ctypes.c_uint
            dll.CloseHandle.argtypes=[ctypes.c_void_p];dll.CloseHandle.restype=ctypes.c_int
            handle=dll.OpenProcess(0x100000|0x1000|0x1,False,ready['worker_pid']);assert handle,ctypes.get_last_error()
            try:
                code=ctypes.c_ulong();assert dll.GetExitCodeProcess(handle,ctypes.byref(code)) and code.value==259
                verification={'launcher_pid':p.pid,'actual_worker_pid':ready['worker_pid'],'before_exit_code':code.value,'parent_pid':ready['parent_pid']}
                assert dll.TerminateProcess(handle,86),ctypes.get_last_error();assert dll.WaitForSingleObject(handle,30000)==0
                after=ctypes.c_ulong();assert dll.GetExitCodeProcess(handle,ctypes.byref(after)) and after.value==86;verification['after_exit_code']=after.value
            finally:dll.CloseHandle(handle)
        code=p.wait(timeout=90)
    assert code==(86 if kill else 0),(label,code,log.read_text(encoding='utf8')[-2500:])
    event={'label':label,'exit_code':code,'seconds':time.monotonic()-started,'process_verification':verification};events.append(event);write_json(D/(label+'.status.json'),event)
    print(label,'completed',code,flush=True)
    return None if kill else json.loads(log.read_text(encoding='utf8'))

continuous=root/'continuous';split=root/'split';interrupted=root/'interrupted'
command('queue-continuous',continuous)
command('queue-first7',split,['--max-transactions','7'])
partial=load_checkpoint(split/'state.json');assert partial['transactions']==7 and partial['current'] is not None
write_json(D/'split-state-at7.json',partial)
command('queue-resume',split)
command('queue-terminate',interrupted,['--fault-after-response'],kill=True)
fault=load_json(interrupted/'fault-ready.json');committed=load_checkpoint(interrupted/'state.json')
assert committed['cursor']==0 and fault['candidate_transactions']==fault['committed_transactions']+1 and (interrupted/'rows/000000.json').exists()
write_json(D/'state-before-crash-resume.json',committed)
resumed=command('queue-crash-resume',interrupted);assert resumed['orphan_preserved'] is not None
before=hashlib.sha256((continuous/'state.json').read_bytes()).hexdigest();noop=command('queue-complete-reopen',continuous)
assert noop['new_transactions']==0 and all(v==0 for v in noop['new_runtime_cost'].values()) and before==hashlib.sha256((continuous/'state.json').read_bytes()).hexdigest()
reference=read_jsonl(D/'queue-reference.jsonl')
def compare(a,b):
    assert len(a)==len(b);maximum=0.
    for x,y in zip(a,b):
        assert x['request_id']==y['request_id'];left=x['response'];right=y['response']
        assert {k:v for k,v in left.items() if k!='events'}=={k:v for k,v in right.items() if k!='events'}
        assert len(left['events'])==len(right['events'])
        for e,f in zip(left['events'],right['events']):
            assert {k:v for k,v in e.items() if k!='logprob'}=={k:v for k,v in f.items() if k!='logprob'}
            if 'logprob' in e:maximum=max(maximum,abs(e['logprob']-f['logprob']))
    assert maximum<3e-6;return maximum
out=[read_jsonl(p/'responses.jsonl') for p in [continuous,split,interrupted]]
errors={'continuous_vs_core':compare(reference,out[0]),'split_vs_continuous':compare(out[0],out[1]),'crash_vs_continuous':compare(out[0],out[2])}
states=[load_checkpoint(p/'state.json') for p in [continuous,split,interrupted]]
assert all(s['cursor']==6 and s['current'] is None and s['logical_cost']==states[0]['logical_cost'] and s['transactions']==states[0]['transactions'] for s in states)
write_json(D/'queue-check.json',{'passed':True,'requests':6,'token_ids_and_control_kinds_exact':True,'raw_probabilities_retained_with_tolerance':errors,
 'committed_logical_costs_equal':True,'transactions':states[0]['transactions'],'logical_cost':states[0]['logical_cost'],
 'runtime_costs':{name:s['runtime_cost'] for name,s in zip(['continuous','split','interrupted'],states)},'fault':fault,'complete_reopen':noop,
 'processes':events,'claim':'Actual fixed-weight greedy CPU inference; KV reused within invocation, not persisted across processes. Committed results plus measured orphan computation; no blanket byte-identical state claim.'})
print({'passed':True,'logical_cost':states[0]['logical_cost'],'probability_differences':errors},flush=True)
