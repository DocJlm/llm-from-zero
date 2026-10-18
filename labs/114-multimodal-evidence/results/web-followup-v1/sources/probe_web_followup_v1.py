"""Finite checks for the added bundle-detail endpoint and owned process-tree close.

The child processes only sleep. They are not ASR/VLM runs or a 300-second deadline test.
"""
from pathlib import Path
import base64,ctypes,json,os,subprocess,sys,threading,time,urllib.request,urllib.error
from web_service_v1 import WebService,Jobs,load_assets
from evidence_v1 import canonical,sha

HERE=Path(__file__).resolve().parent

def main():
    output=HERE/'results/web-followup-v1';output.mkdir(exist_ok=False)
    sources=output/'sources';sources.mkdir()
    for name in ('web_service_v1.py','web_workspace_v1.py','web_cli_v1.py','web-assets-v1.json',Path(__file__).name):
        (sources/name).write_bytes((HERE/name).read_bytes())
    checks=[];calls=[]
    def check(name,value,details=None):
        checks.append({'id':name,'passed':bool(value),'details':details})
        if not value:raise AssertionError(name)
    service=WebService(output/'workspace',initialize=True);service.start()
    def request(path,body=None):
        req=urllib.request.Request(service.origin+path,data=None if body is None else canonical(body),headers={'Authorization':'Bearer '+service.capability,'Content-Type':'application/json','Origin':service.origin})
        try:
            with urllib.request.urlopen(req,timeout=15) as r:status=r.status;raw=r.read()
        except urllib.error.HTTPError as e:status=e.code;raw=e.read()
        calls.append({'path':path,'status':status,'response_sha256':sha(raw),'response_bytes':len(raw)})
        return status,json.loads(raw)
    try:
        raw=(HERE/'material-b-v1/page-summary.png').read_bytes()
        status,adopt=request('/api/upload',{'assets':[{'asset_id':'EndpointPage','kind':'image','body_base64':base64.b64encode(raw).decode(),'sha256':sha(raw),'provenance':'original author page endpoint control'}],'expected_state_revision':0,'operation_id':'endpoint-upload'})
        check('control_upload',status==200)
        bid=adopt['result']['bundle_id'];status,detail=request('/api/bundle?bundle_id='+bid)
        check('current_bundle_by_id',status==200 and detail['views'][0]['metadata']['width']==1200)
        status,library=request('/api/library')
        check('detail_matches_library',detail==library['bundles'][0])
        status,invalid=request('/api/bundle?bundle_id=../private')
        check('invalid_bundle_refused',status==400,invalid.get('error_code'))
        status,_=request('/api/access',{'allowed_assets':[],'expected_state_revision':1,'operation_id':'endpoint-hide'})
        check('control_scope_change',status==200)
        status,hidden=request('/api/bundle?bundle_id='+bid)
        check('hidden_bundle_redacts_metadata',status==200 and hidden['views'][0]=={'view_id':'EndpointPage-full','source_id':'EndpointPage','visibility':'redacted'})
        manifest=json.loads((HERE/'web-assets-v1.json').read_text(encoding='utf-8'))
        check('current_static_manifest_validates',len(load_assets())==4,manifest)
    finally:service.close()
    # Exercise the actual Jobs._execute and close methods against our own known PIDs.
    control=output/'process-control';control.mkdir();pidfile=control/'child.pid'
    parent=control/'parent.py';parent.write_text("import subprocess,sys,time\nfrom pathlib import Path\np=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])\nPath(sys.argv[1]).write_text(str(p.pid),encoding='ascii')\ntime.sleep(60)\n",encoding='utf-8')
    jobs=Jobs(control,{})
    job={'operation_id':'owned-sleep-control','kind':'authored_process_control','request_sha256':sha(b'controlled sleep only'),'state':'running','process_owned':True}
    jobs.jobs[job['operation_id']]=job
    worker=threading.Thread(target=jobs._execute,args=(job,[sys.executable,str(parent),str(pidfile)],'control'),daemon=False)
    jobs.threads.append(worker);worker.start()
    try:
        deadline=time.monotonic()+10
        while not pidfile.exists() and time.monotonic()<deadline:time.sleep(.05)
        check('owned_nested_child_started',pidfile.exists())
        child_pid=int(pidfile.read_text());process=job['_process'];parent_pid=process.pid
        if os.name!='nt':raise RuntimeError('This followup PID liveness observation is Windows specific')
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];kernel.OpenProcess.restype=ctypes.c_void_p
        kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32];kernel.CloseHandle.argtypes=[ctypes.c_void_p]
        def active(pid):
            handle=kernel.OpenProcess(0x100000,False,pid)
            if not handle:return False
            try:return kernel.WaitForSingleObject(handle,0)==258
            finally:kernel.CloseHandle(handle)
        check('parent_and_child_live_before_close',active(parent_pid) and active(child_pid),{'parent_pid':parent_pid,'child_pid':child_pid})
        started=time.monotonic();jobs.close();elapsed=time.monotonic()-started
        check('owned_tree_stopped',process.poll() is not None and not active(child_pid),{'elapsed_seconds':elapsed,'parent_exit_code':process.returncode})
        check('worker_terminal_and_recorded',not worker.is_alive() and job['state']=='failed' and not job['process_owned'])
    finally:jobs.close()
    result={'passed':all(c['passed'] for c in checks),'checks':checks,'calls':calls,'control_processes':'authored sleeping Python parent and child; no model','full_deadline_wait_tested':False,'model_generation':False,'ASR_recognition':False}
    (output/'report.json').write_bytes(canonical(result)+b'\n');print(json.dumps({'passed':result['passed'],'checks':len(checks),'calls':len(calls),'output':str(output)},ensure_ascii=False))

if __name__=='__main__':main()
