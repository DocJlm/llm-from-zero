"""Persistent model runs; no calls to a model while a database writer is held."""
import base64,copy,time
from .workspace_v3 import Workspace,SQLiteBundle,uid,sid
from .evidence_v1 import need,canonical,sha,EvidenceError
from .packet_v4 import verify_packet,check_candidate
from .qwen_adapter_v1 import options,envelope,termination,LOCK

class ModelWorkspace(Workspace):
    def model_input(self,attempt_id):
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);a=self._attempt(con,attempt_id,owner)
            need(self._visibility(con,a['packet_id'],state)=='current','model_source_not_current')
            packet=self._get(con,'packet',a['packet_id'])['packet']
            verify_packet(SQLiteBundle(self,con,a['bundle_id'],state),packet,a['packet_id']);return packet

    def start_model(self,attempt_id,settings,execution_kind,operation_id):
        settings=options(settings);need(execution_kind in ('local_model','authored_control'),'invalid_execution_kind')
        def mutate(con,owner,policy,state):
            a=self._attempt(con,attempt_id,owner)
            need(self._get(con,'candidate',attempt_id,False) is None,'attempt_already_answered')
            need(self._get(con,'model_run',attempt_id,False) is None,'attempt_already_started')
            packet=self._get(con,'packet',a['packet_id'])['packet'];verify_packet(SQLiteBundle(self,con,a['bundle_id'],state),packet,a['packet_id'])
            run={'run_id':attempt_id,'attempt_id':attempt_id,'owner_id':owner,'task_id':a['task_id'],'packet_id':a['packet_id'],
                'settings':settings,'execution_kind':execution_kind,'model':LOCK['model'],'revision':LOCK['revision'],'state':'started','created_at_ns':time.time_ns()}
            self._put(con,'model_run',attempt_id,run)
            return {'run_id':attempt_id,'state':'started'},a['task_id'],a['packet_id']
        return self._run('start_model',operation_id,{'attempt_id':attempt_id,'settings':settings,'execution_kind':execution_kind},mutate)

    def finish_model(self,run_id,raw,artifacts,report,operation_id):
        sid(run_id);need(type(raw) is bytes and len(raw)<=1024*1024,'model_output_too_large')
        need(type(artifacts) is dict and len(artifacts)<=8,'invalid_artifacts')
        for name,body in artifacts.items():
            need(type(name) is str and name in {'prompt.txt','inputs.npz','messages.json','raw-decoded.txt','generated-ids.json'},'invalid_artifact_name')
            need(type(body) is bytes and len(body)<=20*1024*1024,'artifact_too_large')
        need(type(report) is dict and len(canonical(report))<=1024*1024,'invalid_model_report')
        def mutate(con,owner,policy,state):
            run=self._get(con,'model_run',run_id);need(run['owner_id']==owner,'model_scope')
            a=self._attempt(con,run['attempt_id'],owner);need(self._get(con,'model_result',run_id,False) is None,'model_result_exists')
            need(report.get('execution_kind')==run['execution_kind'],'model_origin_binding')
            reason=report.get('termination');need(reason in ('eos','length','empty','other','error','abandoned'),'invalid_termination')
            if reason not in ('error','abandoned'):
                need(report.get('max_new_tokens')==run['settings']['max_new_tokens'],'model_option_binding')
                need(termination(report.get('generated_ids'),report['max_new_tokens'])==reason,'termination_binding')
            result={'run_id':run_id,'owner_id':owner,'packet_id':a['packet_id'],'raw_sha256':self._add_blob(con,raw),
                'raw_bytes':len(raw),'artifacts':{k:self._add_blob(con,v) for k,v in artifacts.items()},'report':copy.deepcopy(report),
                'state':'generation_failed' if reason in ('error','abandoned') else 'output_not_accepted','created_at_ns':time.time_ns()}
            if reason=='eos':
                try:
                    candidate_raw=envelope(raw,a['packet_id']);packet=self._get(con,'packet',a['packet_id'])['packet']
                    check=check_candidate(SQLiteBundle(self,con,a['bundle_id'],state),packet,a['packet_id'],candidate_raw)
                    need(self._get(con,'candidate',a['attempt_id'],False) is None,'attempt_already_answered')
                    digest=self._add_blob(con,candidate_raw)
                    self._put(con,'candidate',a['attempt_id'],{'attempt_id':a['attempt_id'],'owner_id':owner,'packet_id':a['packet_id'],
                        'raw_sha256':digest,'origin':run['execution_kind'],'model_run_id':run_id,'model_raw_sha256':result['raw_sha256'],'check':check})
                    result.update(state='candidate_'+check['mechanical_status'],candidate_sha256=digest)
                except EvidenceError as exc:result['output_error']=exc.code
            self._put(con,'model_result',run_id,result)
            return {'run_id':run_id,'state':result['state'],'termination':reason},a['task_id'],a['packet_id']
        request={'run_id':run_id,'raw_sha256':sha(raw),'artifact_sha256':{k:sha(v) for k,v in artifacts.items()},'report_sha256':sha(canonical(report))}
        return self._run('finish_model',operation_id,request,mutate)

    def read_model(self,run_id,artifact=None):
        sid(run_id)
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);run=self._get(con,'model_run',run_id);need(run['owner_id']==owner,'model_scope')
            self._task(con,run['task_id'],owner);visibility=self._visibility(con,run['packet_id'],state)
            if visibility=='redacted':return {'run_id':run_id,'visibility':'redacted'}
            result=self._get(con,'model_result',run_id,False)
            response={'visibility':visibility,'run':run,'result':result,'state':result['state'] if result else 'started_result_missing'}
            if artifact is not None:
                need(type(artifact) is str and result is not None,'artifact_unavailable')
                digest=result['raw_sha256'] if artifact=='response.raw' else result['artifacts'].get(artifact)
                need(digest is not None,'artifact_unavailable');response['body_base64']=base64.b64encode(self._blob(con,digest)).decode('ascii')
            return response

    def submit_candidate(self,attempt_id,raw,operation_id):
        # A started model attempt cannot later be silently converted to an operator attempt.
        with self.store.snapshot() as con:need(self._get(con,'model_run',attempt_id,False) is None,'model_attempt_reserved')
        return super().submit_candidate(attempt_id,raw,operation_id)
