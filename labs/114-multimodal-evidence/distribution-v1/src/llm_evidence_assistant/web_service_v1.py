"""Local Vue/HTTP adapter derived from Lab96's capability-authenticated boundary."""
from pathlib import Path
import base64,copy,hmac,json,os,re,secrets,signal,subprocess,sys,threading,time
from urllib.parse import urlsplit,unquote
from .legacy_bridge_v1 import Runtime,AppError,obj
from llm_study_assistant.server import Handler as OldHandler,LocalServer as OldServer,JSON_TYPE,error_status
from .evidence_v1 import need,exact_keys,canonical,sha,EvidenceError
from .packet_v4 import strict_json
from .workspace_v3 import sid
from .web_workspace_v1 import WebWorkspace
from .qwen_adapter_v2 import envelope,DEFAULTS as QWEN_SETTINGS
from .whisper_adapter_v1 import DEFAULTS as ASR_SETTINGS

HERE=Path(__file__).resolve().parent
def load_assets():
    manifest=strict_json((HERE/'web-assets-v1.json').read_bytes(),1048576);assets={}
    for item in manifest['files']:
        name=item['path'];need(name=='index.html' or re.fullmatch(r'assets/[A-Za-z0-9_.-]+',name),'frontend_path')
        raw=(HERE/'web-v1'/name).read_bytes();need(len(raw)==item['bytes'] and sha(raw)==item['sha256'],'frontend_digest')
        assets['/' if name=='index.html' else '/'+name]=(raw,item['media_type'])
    need('/' in assets,'frontend_missing');return assets

def child_command(python,module):
    return [python,'-X','utf8','-m',__package__+'.'+module] if __package__ else [python,'-X','utf8',str(HERE/(module+'.py'))]

class Jobs:
    def __init__(self,workspace,configuration):
        self.workspace=Path(workspace);self.configuration=configuration;self.lock=threading.RLock();self.jobs={};self.closed=False;self.threads=[]
        self.folder=self.workspace/'web-jobs';self.folder.mkdir(exist_ok=True)
        for p in self.folder.glob('*.json'):
            value=strict_json(p.read_bytes(),1048576)
            if value.get('state')=='running':value.update(state='interrupted_outcome_unknown',process_owned=False)
            self.jobs[value['operation_id']]=value
    def _save(self,job):
        name=sha(job['operation_id'].encode())+'.json';path=self.folder/name;temp=path.with_suffix('.pending')
        temp.write_bytes(canonical(job)+b'\n');temp.replace(path)
    def public(self):
        with self.lock:return [{k:v for k,v in j.items() if k in ('operation_id','kind','state','attempt_id','exit_code','error','process_owned')} for j in self.jobs.values()][-50:]
    def submit(self,kind,request):
        fields={'attempt_id','operation_id'} if kind=='qwen' else {'task_id','bundle_id','view_id','language','operation_id'}
        exact_keys(request,fields);sid(request['operation_id']);need(len(request['operation_id'])<=88,'invalid_id')
        config=self.configuration.get(kind);need(config is not None,'backend_not_configured');digest=sha(canonical({'kind':kind,'request':request}))
        with self.lock:
            need(not self.closed,'service_closed')
            old=self.jobs.get(request['operation_id'])
            if old:need(old['request_sha256']==digest,'operation_conflict');return {k:v for k,v in old.items() if k in ('operation_id','kind','state','attempt_id','exit_code','error')}
            need(not any(j['state']=='running' for j in self.jobs.values()),'worker_busy')
            stem=sha(request['operation_id'].encode());job={'kind':kind,'operation_id':request['operation_id'],'request_sha256':digest,'request':copy.deepcopy(request),'state':'running','process_owned':True}
            if kind=='qwen':
                with WebWorkspace(self.workspace) as app:app.model_input(request['attempt_id'])
                job['attempt_id']=request['attempt_id'];command=child_command(config['python'],'model_cli_v3')+['run','--workspace',str(self.workspace),'--attempt',request['attempt_id'],'--model-dir',config['model_dir'],'--operation-id',request['operation_id']]
            else:
                need(request['language'] in ('zh','en'),'invalid_language')
                with WebWorkspace(self.workspace) as app:
                    app.asr_input(request['bundle_id'],request['view_id'])
                    with app.store.snapshot() as con:app._task(con,request['task_id'],app._context(con)[0])
                payload={k:v for k,v in request.items() if k!='language'}|{'settings':{**ASR_SETTINGS,'language':request['language']}}
                req_path=self.folder/(stem+'.request');req_path.write_bytes(canonical(payload))
                command=child_command(config['python'],'asr_cli_v1')+['run','--workspace',str(self.workspace),'--request',str(req_path),'--source-dir',config['source_dir'],'--weights',config['weights']]
            self.jobs[request['operation_id']]=job;self._save(job)
            worker=threading.Thread(target=self._execute,args=(job,command,stem),daemon=False);self.threads.append(worker);worker.start()
            return {'operation_id':job['operation_id'],'state':'running','kind':kind}
    def _execute(self,job,command,stem):
        try:
            with (self.folder/(stem+'.stdout')).open('wb') as out,(self.folder/(stem+'.stderr')).open('wb') as err:
                with self.lock:
                    if self.closed:
                        job.update(state='interrupted_outcome_unknown',process_owned=False);self._save(job);return
                    process=subprocess.Popen(command,stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),start_new_session=os.name!='nt');job['_process']=process
                try:code=process.wait(timeout=300)
                except subprocess.TimeoutExpired:
                    self._stop_owned(process);code=process.wait(timeout=10);job['error']='wall_deadline_stop_requested'
            with self.lock:
                job.pop('_process',None);job.update(exit_code=code,state='completed' if code==0 else 'failed',process_owned=False);self._save(job)
        except Exception as exc:
            with self.lock:job.pop('_process',None);job.update(state='failed',error=type(exc).__name__,process_owned=False);self._save(job)
    def close(self):
        with self.lock:
            self.closed=True;processes=[j.get('_process') for j in self.jobs.values() if j.get('_process')]
        for p in processes:
            self._stop_owned(p)
        for p in processes:p.wait(timeout=10)
        for thread in self.threads:thread.join(timeout=12)
    @staticmethod
    def _stop_owned(process):
        if process.poll() is not None:return
        if os.name=='nt':
            subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        else:os.killpg(process.pid,signal.SIGTERM)

class Server(OldServer):
    def __init__(self,address,service):super().__init__(address,service);self.RequestHandlerClass=Handler

class WebService:
    def __init__(self,workspace,*,port=0,initialize=False,configuration=None,assets=None):
        self.assets=load_assets() if assets is None else assets;self.workspace=Path(workspace).resolve()
        need(type(port) is int and 0<=port<=65535,'invalid_port')
        if initialize:
            with Runtime(self.workspace,initialize=True):pass
        with WebWorkspace(self.workspace,enable=True):pass
        self.capability=secrets.token_urlsafe(32);self.server=Server(('127.0.0.1',port),self);self.port=self.server.server_address[1]
        self.authority='127.0.0.1' if self.port==80 else '127.0.0.1:'+str(self.port);self.origin='http://'+self.authority
        self.configuration=configuration or {};self.jobs=Jobs(self.workspace,self.configuration);self.thread=None
    def start(self):
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.05},daemon=False);self.thread.start()
    def close(self):
        if self.thread:self.server.shutdown();self.thread.join(timeout=2)
        self.server.server_close();self.jobs.close();self.capability=''
    def library(self,offset=0):
        with WebWorkspace(self.workspace) as app:result=app.library(offset)
        result['backends']={k:k in self.configuration for k in ('qwen','asr')};result['jobs']=self.jobs.public();return result

class Handler(OldHandler):
    server_version='llm-evidence'
    def _reply(self,status,value,media_type='application/json; charset=utf-8'):
        body=value if isinstance(value,bytes) else canonical(value);self.close_connection=True;self.send_response(status)
        for key,value in {'Content-Type':media_type,'Content-Length':str(len(body)),'Connection':'close','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
            'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}.items():self.send_header(key,value)
        self.end_headers();self.wfile.write(body)
    def _boundary(self,is_api):
        service=self.server.service
        for name in ('Host','Origin','Authorization','Content-Type'):need(len(self.headers.get_all(name,[]))<=1,'ambiguous_headers')
        need(sum(len(k.encode())+len(v.encode()) for k,v in self.headers.items())<=16384,'ambiguous_headers')
        need(self.headers.get('Host') in ({service.authority,'127.0.0.1:80'} if service.port==80 else {service.authority}),'host_mismatch')
        need(self.headers.get('Origin') in (None,service.origin),'origin_mismatch')
        if is_api:need(bool(service.capability) and hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+service.capability).encode()),'unauthorized')
        need(not self.headers.get_all('Transfer-Encoding',[]),'unsupported_transfer_encoding');lengths=self.headers.get_all('Content-Length',[])
        need(len(lengths)<=1 and (not lengths or re.fullmatch(r'[0-9]{1,10}',lengths[0])),'ambiguous_length')
        if self.command=='GET':need(not lengths or int(lengths[0])==0,'unexpected_body');return None
        need(self.command=='POST','method_not_allowed');need(bool(lengths),'missing_length');length=int(lengths[0]);cap=96*1024*1024 if self.path=='/api/upload' else 1048576
        need(length<=cap,'request_body_limit');need(JSON_TYPE.fullmatch(self.headers.get('Content-Type','')),'unsupported_media_type')
        raw=self.rfile.read(length);need(len(raw)==length,'incomplete_request_body');return strict_json(raw,cap)
    def _dispatch(self):
        try:self._dispatch_evidence()
        except EvidenceError as exc:raise AppError(exc.code) from exc
        except (ValueError,TypeError,KeyError) as exc:raise AppError('invalid_request') from exc
    def _dispatch_evidence(self):
        service=self.server.service;need(len(self.path)<=4096,'not_found');target=urlsplit(self.path)
        need(not target.scheme and not target.netloc and not target.fragment,'not_found');path=unquote(target.path,encoding='utf-8',errors='strict')
        need('\\' not in path and '\x00' not in path and '..' not in path.split('/'),'not_found')
        is_api=path.startswith('/api/');body=self._boundary(is_api)
        if not is_api:
            need(self.command=='GET' and not target.query and path in service.assets,'not_found');raw,media=service.assets[path];self._reply(200,raw,media);return
        if self.command=='GET':
            if path=='/api/library':
                q=self._query(target.query,{'offset'});self._reply(200,service.library(self._number(q.get('offset'),0,10000)));return
            with WebWorkspace(service.workspace) as app:
                if path=='/api/bundle':self._reply(200,app.bundle_detail(**self._query(target.query,{'bundle_id'})));return
                getters={'/api/attempt':(app.read_attempt,{'attempt_id'}),'/api/note':(app.read_note,{'note_id','revision_id'}),'/api/note-history':(app.note_history,{'note_id'}),'/api/operation':(app.operation,{'operation_id'}),'/api/asr':(app.read_asr,{'run_id','artifact'}),'/api/model':(app.read_model,{'run_id','artifact'}),'/api/media':(app.read_media,{'bundle_id','view_id'})}
                need(path in getters,'not_found');fn,fields=getters[path];q=self._query(target.query,fields);value=fn(**q)
                if path=='/api/media':self._reply(200,value['bytes'],'image/png' if value['bytes'].startswith(b'\x89PNG') else 'audio/wav');return
                self._reply(200,value);return
        need(self.command=='POST' and not target.query,'method_not_allowed')
        if path=='/api/task':
            exact_keys(body,{'task_id','title','operation_id'})
            with Runtime(service.workspace,writable=True) as runtime:value=runtime.create_task(obj('task_create',**body))
        elif path in ('/api/generate','/api/transcribe'):
            value=service.jobs.submit('qwen' if path=='/api/generate' else 'asr',body)
        else:
            with WebWorkspace(service.workspace,writable=True) as app:
                actions={'/api/upload':(app.upload,{'assets','expected_state_revision','operation_id'}),'/api/derive':(app.derive_view,{'bundle_id','view_id','new_view_id','selector','expected_state_revision','operation_id'}),
                    '/api/prepare':(app.prepare,{'task_id','bundle_id','plan','derivations','operation_id'}),'/api/review':(app.review,{'attempt_id','expected_candidate_sha256','expected_review_revision','claim_reviews','no_claims_reason','operation_id'}),
                    '/api/save':(app.save_note,{'attempt_id','note_id','expected_note_revision','title','annotation','operation_id'}),'/api/access':(app.set_access,{'allowed_assets','expected_state_revision','operation_id'})}
                if path=='/api/candidate':
                    exact_keys(body,{'attempt_id','answer','operation_id'});packet=app.model_input(body['attempt_id']);raw=envelope(canonical(body['answer']),packet['packet_sha256'])
                    value=app.submit_candidate(body['attempt_id'],raw,body['operation_id'])
                else:
                    need(path in actions,'not_found');fn,fields=actions[path];exact_keys(body,fields);value=fn(**body)
        self._reply(200,value)
