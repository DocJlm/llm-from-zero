from pathlib import Path
import ctypes,json,os,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import read_jsonl,write_json
from neural_state import load_state,tree_hash,atomic_json
from independent_score import score
version=sys.argv[1] if len(sys.argv)>1 else 'v1';assert version in ('v1','v2')
suffix='-'+version if version!='v1' else ''
root=L/'queues'/('version-'+version);manifest=L/'queue-policies-v1/manifest.json';inputs=L/'data-v1/diagnostic/test/inputs.jsonl';events=[]

def invoke(label,case,max_events=None,fault=None,expected=0):
    label+=suffix
    out=root/case;cmd=[sys.executable,'-B','-X','utf8',str(L/'prefix_queue_cli.py'),'--policies',str(manifest),'--inputs',str(inputs),'--out',str(out)]
    if max_events is not None:cmd+=['--max-events',str(max_events)]
    if fault is not None:cmd+=['--fault-event',str(fault)]
    start=time.perf_counter();log=D/(label+'.log');handle=None;verification=None
    with log.open('xb') as stream:
        process=subprocess.Popen(cmd,cwd=R,stdout=stream,stderr=subprocess.STDOUT)
        if fault is not None:
            deadline=time.monotonic()+40
            while not (out/'fault.json').exists():
                if process.poll() is not None:raise RuntimeError('worker exited before fault readiness')
                if time.monotonic()>deadline:raise RuntimeError('fault readiness timeout; inspect original process, do not restart')
                time.sleep(.02)
            record=json.loads((out/'fault.json').read_text(encoding='utf8'))
            if os.name=='nt':
                dll=ctypes.WinDLL('kernel32',use_last_error=True)
                dll.OpenProcess.argtypes=[ctypes.c_uint,ctypes.c_int,ctypes.c_uint];dll.OpenProcess.restype=ctypes.c_void_p
                dll.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)];dll.GetExitCodeProcess.restype=ctypes.c_int
                dll.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint];dll.WaitForSingleObject.restype=ctypes.c_uint
                dll.CloseHandle.argtypes=[ctypes.c_void_p]
                handle=dll.OpenProcess(0x100000|0x1000,False,record['worker_pid']);assert handle,ctypes.get_last_error()
                code=ctypes.c_ulong();assert dll.GetExitCodeProcess(handle,ctypes.byref(code)) and code.value==259
                verification={'actual_worker_pid':record['worker_pid'],'launcher_pid':process.pid,'before_exit_code':code.value}
            atomic_json(out/'terminate.ready',{'worker_pid':record['worker_pid'],'event_index':record['computed_event']['index']})
        code=process.wait(timeout=45)
        if handle:
            assert dll.WaitForSingleObject(handle,30000)==0
            exit_code=ctypes.c_ulong();assert dll.GetExitCodeProcess(handle,ctypes.byref(exit_code))
            verification['actual_worker_terminal_exit']=exit_code.value;dll.CloseHandle(handle)
    report={'command':cmd,'exit_code':code,'expected_exit':expected,'seconds':time.perf_counter()-start,'actual_worker_verification':verification}
    write_json(D/(label+'.status.json'),report);events.append(report);print(label,code,flush=True);assert code==expected,label
    if verification:assert verification['actual_worker_terminal_exit']==expected
    return out

continuous=invoke('queue-continuous','continuous')
split=invoke('queue-first7','split',7)
mid=load_state(split/'state.pt');assert len(mid['events'])==7
write_json(D/('queue-split-cursor'+suffix+'.json'),{'events':len(mid['events']),'cursor':mid['cursor'],'pending_rows':sum(r['status']=='pending' for r in mid['rows']),
    'pending_tokens':sum(len(r['tokens']) for r in mid['rows'] if r['status']=='pending'),'state_hash':tree_hash(mid)})
invoke('queue-resume','split');before=load_state(split/'state.pt');invoke('queue-complete-reopen','split');after=load_state(split/'state.pt');assert tree_hash(before)==tree_hash(after)
reopen=json.loads(sorted((split/'invocations').glob('*.json'))[-1].read_text(encoding='utf8'))
assert reopen['new_events']==0 and not reopen['models_loaded'] and not reopen['new_model_calls']
fault=invoke('queue-self-terminate','fault',fault=7,expected=86)
committed=load_state(fault/'state.pt');assert len(committed['events'])==6
fault_record=json.loads((fault/'fault.json').read_text(encoding='utf8'));assert fault_record['uncommitted_tokens']==1
invoke('queue-after-terminal-recovery','fault')
a=load_state(continuous/'state.pt');b=load_state(split/'state.pt');c=load_state(fault/'state.pt')
assert tree_hash(a)==tree_hash(b)==tree_hash(c)
assert (continuous/'responses.jsonl').read_bytes()==(split/'responses.jsonl').read_bytes()==(fault/'responses.jsonl').read_bytes()
summary=json.loads((continuous/'summary.json').read_text(encoding='utf8'));graded=score(read_jsonl(inputs),read_jsonl(continuous/'responses.jsonl'))
write_json(root/'strict-score.json',graded)
write_json(D/('queue-check'+suffix+'.json'),{'all_committed_states_exact':True,'state_hash':tree_hash(a),'events':len(a['events']),
 'split_at_events':7,'crash_committed_events':6,'crash_computed_events':7,'completed_reopen_new_inference':0,
 'extra_uncommitted_computation':fault_record,'summary':summary,'strict_successes':graded['successes'],'denominator':graded['denominator'],
 'processes':events,'claim':'real CPU generation and snapshot replay; not concurrent training or measured distributed speedup'})
print(json.dumps({'events':len(a['events']),'score':[graded['successes'],graded['denominator']],'cost':summary['cost_committed'],
                  'discarded_prefix_tokens':summary['discarded_prefix_tokens']}),flush=True)
