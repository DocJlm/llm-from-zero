"""Multimodal extension of the actual Lab96 SQLite workspace and writer boundary."""
from __future__ import annotations
from contextlib import contextmanager
from pathlib import Path
import base64,copy,json,re,time,uuid
from .legacy_bridge_v1 import Store,AppError,validate
from .evidence_v1 import EvidenceError,need,exact_keys,canonical,sha,inspect_bytes,image_location,audio_location,bounded_bytes,local_file
from .packet_v4 import FileBundle,build_packet,check_candidate,strict_json,full_selector,text_size

NAMESPACE='lab114.mm.v1'
def uid(prefix):return prefix+'-'+uuid.uuid4().hex
def sid(value):need(type(value) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,95}',value),'invalid_id')
def revision(value):need(type(value) is int and value>=0,'invalid_revision')

class SQLiteBundle:
    def __init__(self,app,con,bundle_id,state):
        need(type(bundle_id) is str and re.fullmatch('[0-9a-f]{64}',bundle_id),'invalid_bundle_id')
        self.app=app;self.con=con;record=app._get(con,'bundle',bundle_id)
        self.catalog_bytes=app._blob(con,record['catalog_blob'])
        need(sha(self.catalog_bytes)==bundle_id,'catalog_changed')
        self.catalog=strict_json(self.catalog_bytes,20*1024*1024)
        self.assets={a['asset_id']:a for a in self.catalog['assets']};self.views={v['view_id']:v for v in self.catalog['views']}
        self.allowed=frozenset(state['allowed_assets']);self.heads=dict(state['current_heads'])
    def verify_asr_derivation(self,record):
        need(hasattr(self.app,'_verify_asr_derivation'),'asr_context_required')
        self.app._verify_asr_derivation(self.con,record,sha(self.catalog_bytes))
    def read_catalog_bytes(self):return self.catalog_bytes
    def read_view_bytes(self,view_id):return self.app._blob(self.con,self.views[view_id]['identity']['sha256'])
    def resolve(self,candidate,*,read_historical=False):
        exact_keys(candidate,{'view_id','expected_source_sha256','selector'})
        need(type(candidate['view_id']) is str and candidate['view_id'] in self.views,'unknown_view')
        view=self.views[candidate['view_id']];source=self.assets[view['source_id']]
        need(source['asset_id'] in self.allowed,'source_forbidden')
        need(candidate['expected_source_sha256']==source['identity']['sha256']==view['source_sha256'],'source_binding')
        visibility='current' if self.heads.get(source['asset_id'])==source['identity']['sha256'] else 'historical'
        need(visibility=='current' or read_historical is True,'source_stale')
        need(inspect_bytes(self.app._blob(self.con,source['identity']['sha256']),source['kind'])[0]==source['identity'],'source_changed')
        need(inspect_bytes(self.read_view_bytes(view['view_id']),source['kind'])[0]==view['identity'],'view_changed')
        kind=candidate['selector'].get('kind') if type(candidate['selector']) is dict else None;need(kind==source['kind'],'invalid_selector_kind')
        location=(image_location if kind=='image' else audio_location)(view,candidate['selector'])
        return {'locator_status':'valid','semantic_support':'unreviewed','visibility':visibility,'view_id':view['view_id'],
                'source_id':source['asset_id'],'source_sha256':source['identity']['sha256'],'view_sha256':view['identity']['sha256'],
                'source_decoded_identity_sha256':source['identity']['decoded_identity_sha256'],**location}

class Workspace:
    def __init__(self,path,*,writable=False,enable=False):
        self.store=Store(path,writable=writable or enable)
        try:
            if enable:self._enable()
            with self.store.snapshot() as con:self._context(con)
        except BaseException:self.store.close();raise
    def close(self):self.store.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    @contextmanager
    def transaction(self):
        with self.store.transaction() as con:
            try:yield con
            except EvidenceError as exc:raise AppError(exc.code) from exc
    def _legacy(self,con):
        config=validate(self.store.pointed(con,'current_configuration','current'),'RuntimeConfig','record_schema')
        policy=validate(self.store.get(con,'policy','current'),'Policy','record_schema')
        need(config['actor_id']==policy['actor_id'],'owner_binding');return config['actor_id'],policy
    def _enable(self):
        with self.transaction() as con:
            owner,_=self._legacy(con)
            existing=con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'mm_%'").fetchall()
            if existing:
                need({r[0] for r in existing}=={'mm_records','mm_heads','mm_blobs'},'extension_schema');self._context(con);return
            con.execute('CREATE TABLE mm_records(kind TEXT NOT NULL,id TEXT NOT NULL,payload BLOB NOT NULL,sha256 TEXT NOT NULL,PRIMARY KEY(kind,id))')
            con.execute('CREATE TABLE mm_heads(kind TEXT NOT NULL,id TEXT NOT NULL,target TEXT NOT NULL,PRIMARY KEY(kind,id),FOREIGN KEY(kind,target) REFERENCES mm_records(kind,id))')
            con.execute('CREATE TABLE mm_blobs(sha256 TEXT PRIMARY KEY,body BLOB NOT NULL)')
            self._put(con,'schema','current',{'version':NAMESPACE,'owner_id':owner})
            state={'revision':0,'allowed_assets':[],'current_heads':{}}
            self._put(con,'state','r0',state);self._point(con,'state','current','r0')
    def _get(self,con,kind,key,required=True):
        row=con.execute('SELECT payload,sha256 FROM mm_records WHERE kind=? AND id=?',(kind,key)).fetchone()
        need(row is not None or not required,'record_missing')
        if row is None:return None
        raw=bytes(row['payload']);need(sha(raw)==row['sha256'],'record_digest')
        return strict_json(raw,48*1024*1024)
    def _put(self,con,kind,key,value):
        raw=canonical(value);need(len(raw)<=48*1024*1024,'record_too_large')
        need(self._get(con,kind,key,False) is None,'immutable_record_conflict')
        con.execute('INSERT INTO mm_records VALUES (?,?,?,?)',(kind,key,raw,sha(raw)))
    def _point(self,con,kind,key,target):
        con.execute('INSERT INTO mm_heads VALUES (?,?,?) ON CONFLICT(kind,id) DO UPDATE SET target=excluded.target',(kind,key,target))
    def _head(self,con,kind,key,required=True):
        row=con.execute('SELECT target FROM mm_heads WHERE kind=? AND id=?',(kind,key)).fetchone()
        need(row is not None or not required,'record_missing')
        return self._get(con,kind,row[0]) if row else None
    def _blob(self,con,digest):
        row=con.execute('SELECT body FROM mm_blobs WHERE sha256=?',(digest,)).fetchone();need(row is not None,'blob_missing')
        body=bytes(row[0]);need(sha(body)==digest,'blob_digest');return body
    def _add_blob(self,con,body):
        need(type(body) is bytes and len(body)<=20*1024*1024,'blob_too_large');digest=sha(body)
        if con.execute('SELECT 1 FROM mm_blobs WHERE sha256=?',(digest,)).fetchone():need(self._blob(con,digest)==body,'blob_digest');return digest
        total=con.execute('SELECT COALESCE(SUM(length(body)),0) FROM mm_blobs').fetchone()[0]
        need(total+len(body)<=128*1024*1024,'blob_store_full')
        con.execute('INSERT INTO mm_blobs VALUES (?,?)',(digest,body));return digest
    def _context(self,con):
        owner,policy=self._legacy(con)
        exists=con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='mm_records'").fetchone();need(exists is not None,'extension_not_enabled')
        need(self._get(con,'schema','current')=={'version':NAMESPACE,'owner_id':owner},'extension_owner_or_version')
        return owner,policy,self._head(con,'state','current')
    def _task(self,con,task_id,owner):
        need(type(task_id) is str and 0<len(task_id)<=128,'invalid_task')
        task=validate(self.store.get(con,'tasks',task_id),'Task','record_schema');need(task['owner_id']==owner,'task_scope');return task
    def _visibility(self,con,packet_id,state):
        packet=self._get(con,'packet',packet_id)['packet']
        for b in packet['bindings']:
            if b['source_location']['source_id'] not in state['allowed_assets']:return 'redacted'
        return 'historical' if any(state['current_heads'].get(b['source_location']['source_id'])!=b['source_location']['source_sha256'] for b in packet['bindings']) else 'current'
    def _receipt_view(self,con,receipt,owner,state):
        need(receipt['owner_id']==owner,'operation_scope')
        if receipt['task_id']:self._task(con,receipt['task_id'],owner)
        visibility=self._visibility(con,receipt['packet_id'],state) if receipt['packet_id'] else 'current'
        if visibility=='redacted':return {'namespace':NAMESPACE,'operation_id':receipt['operation_id'],'outcome':'committed','visibility':'redacted'}
        return {**copy.deepcopy(receipt),'visibility':visibility}
    def _run(self,action,operation_id,arguments,mutate):
        sid(operation_id);request={'action':action,**arguments};digest=sha(canonical(request))
        with self.transaction() as con:
            owner,policy,state=self._context(con)
            old=self._get(con,'operation',operation_id,False)
            if old:
                need(old['request_sha256']==digest,'operation_conflict')
                return self._receipt_view(con,old,owner,state)
            result,task_id,packet_id=mutate(con,owner,policy,state)
            receipt={'namespace':NAMESPACE,'operation_id':operation_id,'owner_id':owner,'request_sha256':digest,
                     'action':action,'task_id':task_id,'packet_id':packet_id,'result':result,'outcome':'committed','created_at_ns':time.time_ns()}
            self._put(con,'operation',operation_id,receipt)
            return self._receipt_view(con,receipt,owner,self._head(con,'state','current'))
    def _state_write(self,con,state):
        key='r'+str(state['revision']);self._put(con,'state',key,state);self._point(con,'state','current',key)
    def adopt_bundle(self,folder,catalog_sha256,expected_state_revision,operation_id):
        revision(expected_state_revision);need(isinstance(folder,(str,Path)),'invalid_path');folder=str(Path(folder).resolve())
        def mutate(con,owner,policy,state):
            need(state['revision']==expected_state_revision,'state_revision_conflict')
            raw=bounded_bytes(local_file(folder,'catalog.json'));need(sha(raw)==catalog_sha256,'catalog_changed')
            catalog=strict_json(raw,20*1024*1024);need(catalog.get('schema')=='lab114.bundle.v1','unknown_schema')
            heads={a['asset_id']:a['identity']['sha256'] for a in catalog['assets']}
            files=FileBundle(folder,catalog_sha256,heads,heads);blobs={sha(raw):raw}
            for asset in catalog['assets']:
                body=bounded_bytes(local_file(folder,asset['path']));need(inspect_bytes(body,asset['kind'])[0]==asset['identity'],'source_changed');blobs[sha(body)]=body
            for view in catalog['views']:
                files.resolve({'view_id':view['view_id'],'expected_source_sha256':view['source_sha256'],'selector':full_selector(view)})
                body=files.read_view_bytes(view['view_id']);need(sha(body)==view['identity']['sha256'],'view_changed');blobs[sha(body)]=body
            need(sum(map(len,blobs.values()))<=64*1024*1024,'bundle_too_large')
            for body in blobs.values():self._add_blob(con,body)
            if self._get(con,'bundle',catalog_sha256,False) is None:self._put(con,'bundle',catalog_sha256,{'owner_id':owner,'catalog_blob':catalog_sha256})
            new=copy.deepcopy(state);new['revision']+=1
            new_ids=set(heads)-set(state['current_heads']);new['allowed_assets']=sorted(set(state['allowed_assets'])|new_ids);new['current_heads'].update(heads)
            self._state_write(con,new)
            return {'bundle_id':catalog_sha256,'state_revision':new['revision'],'assets':len(heads),'unique_blobs':len(blobs)},None,None
        return self._run('adopt_bundle',operation_id,{'folder':folder,'catalog_sha256':catalog_sha256,'expected_state_revision':expected_state_revision},mutate)
    def set_access(self,allowed_assets,expected_state_revision,operation_id):
        revision(expected_state_revision);need(type(allowed_assets) is list and all(type(x) is str for x in allowed_assets) and len(set(allowed_assets))==len(allowed_assets),'invalid_access')
        def mutate(con,owner,policy,state):
            need(state['revision']==expected_state_revision,'state_revision_conflict');need(set(allowed_assets)<=set(state['current_heads']),'unknown_asset')
            new={**state,'revision':state['revision']+1,'allowed_assets':sorted(allowed_assets)};self._state_write(con,new)
            return {'state_revision':new['revision']},None,None
        return self._run('set_access',operation_id,{'allowed_assets':allowed_assets,'expected_state_revision':expected_state_revision},mutate)
    def prepare(self,task_id,bundle_id,plan,derivations,operation_id):
        def mutate(con,owner,policy,state):
            self._task(con,task_id,owner);bundle=SQLiteBundle(self,con,bundle_id,state)
            packet=build_packet(bundle,bundle_id,{'allowed_assets':state['allowed_assets'],'current_heads':state['current_heads']},plan,derivations)
            pid=packet['packet_sha256'];aid=uid('attempt')
            self._put(con,'packet',pid,{'owner_id':owner,'packet':packet})
            self._put(con,'attempt',aid,{'attempt_id':aid,'owner_id':owner,'task_id':task_id,'packet_id':pid,'bundle_id':bundle_id,'state':'prepared','model_execution':'not_started'})
            return {'attempt_id':aid,'packet_sha256':pid,'state':'prepared'},task_id,pid
        return self._run('prepare',operation_id,{'task_id':task_id,'bundle_id':bundle_id,'plan':plan,'derivations':derivations},mutate)
    def _attempt(self,con,attempt_id,owner):
        sid(attempt_id);attempt=self._get(con,'attempt',attempt_id);need(attempt['owner_id']==owner,'attempt_scope');self._task(con,attempt['task_id'],owner);return attempt
    def submit_candidate(self,attempt_id,raw,operation_id):
        need(type(raw) is bytes and len(raw)<=32768,'candidate_too_large')
        def mutate(con,owner,policy,state):
            a=self._attempt(con,attempt_id,owner);need(self._get(con,'candidate',attempt_id,False) is None,'attempt_already_answered')
            packet=self._get(con,'packet',a['packet_id'])['packet'];bundle=SQLiteBundle(self,con,a['bundle_id'],state)
            check=check_candidate(bundle,packet,a['packet_id'],raw)
            digest=self._add_blob(con,raw)
            self._put(con,'candidate',attempt_id,{'attempt_id':attempt_id,'owner_id':owner,'packet_id':a['packet_id'],'raw_sha256':digest,'origin':'operator_supplied','check':check})
            return {'attempt_id':attempt_id,'candidate_sha256':digest,'mechanical_status':check['mechanical_status']},a['task_id'],a['packet_id']
        return self._run('submit_candidate',operation_id,{'attempt_id':attempt_id,'raw_sha256':sha(raw),'raw_bytes':len(raw)},mutate)
    def _writable_candidate(self,con,attempt_id,owner,state):
        a=self._attempt(con,attempt_id,owner);visibility=self._visibility(con,a['packet_id'],state)
        need(visibility!='redacted','source_forbidden');need(visibility=='current','source_stale')
        c=self._get(con,'candidate',attempt_id);need(c['check']['mechanical_status']=='passed','candidate_not_passed')
        raw=self._blob(con,c['raw_sha256']);answer=strict_json(raw)
        # Recheck the actual stored input evidence in this write transaction.
        bundle=SQLiteBundle(self,con,a['bundle_id'],state);packet=self._get(con,'packet',a['packet_id'])['packet']
        now=check_candidate(bundle,packet,a['packet_id'],raw);need(now['mechanical_status']=='passed',now.get('code','candidate_not_passed'))
        return a,c,answer
    def review(self,attempt_id,expected_candidate_sha256,expected_review_revision,claim_reviews,no_claims_reason,operation_id):
        revision(expected_review_revision)
        def mutate(con,owner,policy,state):
            need(policy['allow_review'],'review_forbidden');a,c,answer=self._writable_candidate(con,attempt_id,owner,state)
            need(c['raw_sha256']==expected_candidate_sha256,'candidate_binding')
            previous=self._head(con,'review',attempt_id,False);rev=previous['revision'] if previous else 0;need(rev==expected_review_revision,'review_revision_conflict')
            need(type(claim_reviews) is list,'review_coverage');indices=[];verdicts=set()
            for item in claim_reviews:
                exact_keys(item,{'claim_index','verdict','reason'});need(type(item['claim_index']) is int,'review_coverage');indices.append(item['claim_index'])
                need(item['verdict'] in ('supported','partial','unsupported','unknown'),'invalid_verdict');text_size(item['reason'],4096,'invalid_reason');verdicts.add(item['verdict'])
            count=len(answer['claims']);need(sorted(indices)==list(range(count)),'review_coverage')
            if count:need(no_claims_reason is None,'invalid_reason')
            else:text_size(no_claims_reason,4096,'invalid_reason')
            overall='not_applicable' if count==0 else next(v for v in ['unsupported','partial','unknown','supported'] if v in verdicts)
            rid=uid('review');record={'review_id':rid,'attempt_id':attempt_id,'owner_id':owner,'candidate_sha256':c['raw_sha256'],'packet_id':a['packet_id'],
                  'revision':rev+1,'claim_reviews':copy.deepcopy(claim_reviews),'no_claims_reason':no_claims_reason,'overall':overall,'created_at_ns':time.time_ns()}
            self._put(con,'review',rid,record);self._point(con,'review',attempt_id,rid)
            return {'review_id':rid,'revision':rev+1,'overall':overall},a['task_id'],a['packet_id']
        return self._run('review',operation_id,{'attempt_id':attempt_id,'expected_candidate_sha256':expected_candidate_sha256,'expected_review_revision':expected_review_revision,'claim_reviews':claim_reviews,'no_claims_reason':no_claims_reason},mutate)
    def save_note(self,attempt_id,note_id,expected_note_revision,title,annotation,operation_id):
        sid(note_id);revision(expected_note_revision);text_size(title,400,'invalid_title');need(type(annotation) is str and len(annotation.encode('utf-8'))<=8192,'invalid_annotation')
        def mutate(con,owner,policy,state):
            need(policy['allow_note_write'],'note_write_forbidden');a,c,answer=self._writable_candidate(con,attempt_id,owner,state)
            previous=self._head(con,'note',note_id,False)
            if previous:need(previous['owner_id']==owner and previous['task_id']==a['task_id'],'note_scope')
            rev=previous['revision'] if previous else 0;need(rev==expected_note_revision,'note_revision_conflict')
            review=self._head(con,'review',attempt_id,False);key=uid('note-revision')
            note={'note_id':note_id,'revision_id':key,'owner_id':owner,'task_id':a['task_id'],'revision':rev+1,'attempt_id':attempt_id,
                  'packet_id':a['packet_id'],'candidate_sha256':c['raw_sha256'],'answer':answer,'title':title,'annotation':annotation,'annotation_origin':'reader',
                  'review_snapshot':copy.deepcopy(review) if review else {'overall':'unreviewed'},'operation_id':operation_id,'created_at_ns':time.time_ns()}
            self._put(con,'note',key,note);self._point(con,'note',note_id,key)
            return {'note_id':note_id,'revision_id':key,'revision':rev+1,'saved_review_state':note['review_snapshot']['overall']},a['task_id'],a['packet_id']
        return self._run('save_note',operation_id,{'attempt_id':attempt_id,'note_id':note_id,'expected_note_revision':expected_note_revision,'title':title,'annotation':annotation},mutate)
    def operation(self,operation_id):
        sid(operation_id)
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);receipt=self._get(con,'operation',operation_id,False)
            return {'namespace':NAMESPACE,'operation_id':operation_id,'outcome':'not_found'} if receipt is None else self._receipt_view(con,receipt,owner,state)
    def read_attempt(self,attempt_id):
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);a=self._attempt(con,attempt_id,owner);visibility=self._visibility(con,a['packet_id'],state)
            if visibility=='redacted':return {'attempt_id':attempt_id,'visibility':'redacted'}
            c=self._get(con,'candidate',attempt_id,False)
            current_state='prepared' if c is None else 'candidate_passed' if c['check']['mechanical_status']=='passed' else 'candidate_rejected'
            result={'state':current_state,'visibility':visibility,'attempt':a,'packet':self._get(con,'packet',a['packet_id'])['packet'],'candidate':c,'review':self._head(con,'review',attempt_id,False)}
            if c:
                raw=self._blob(con,c['raw_sha256']);result['candidate_body_base64']=base64.b64encode(raw).decode('ascii')
                try:result['candidate_text_preview']=raw.decode('utf-8')
                except UnicodeError:result['candidate_text_preview']=None
            return result
    def read_note(self,note_id,revision_id=None):
        sid(note_id)
        if revision_id is not None:sid(revision_id)
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);note=self._get(con,'note',revision_id) if revision_id else self._head(con,'note',note_id)
            need(note['note_id']==note_id and note['owner_id']==owner,'note_scope');self._task(con,note['task_id'],owner)
            visibility=self._visibility(con,note['packet_id'],state)
            return {'note_id':note_id,'visibility':'redacted'} if visibility=='redacted' else {'visibility':visibility,'note':note}
    def read_media(self,bundle_id,view_id):
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);bundle=SQLiteBundle(self,con,bundle_id,state)
            need(type(view_id) is str and view_id in bundle.views,'unknown_view');view=bundle.views[view_id]
            location=bundle.resolve({'view_id':view_id,'expected_source_sha256':view['source_sha256'],'selector':full_selector(view)},read_historical=True)
            return {'location':location,'bytes':bundle.read_view_bytes(view_id)}
    def status(self):
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con)
            return {'namespace':NAMESPACE,'owner_id':owner,'state':state,'legacy_allow_review':policy['allow_review'],'legacy_allow_note_write':policy['allow_note_write']}
