"""Native ASR results become registry-verified derived evidence, never operator notes."""
import base64,copy,time
from .workspace_model_v2 import ModelWorkspace
from .workspace_v3 import SQLiteBundle,uid,sid
from .packet_v4 import strict_json,full_selector,text_size
from .evidence_v1 import need,canonical,sha,EvidenceError
from .whisper_adapter_v1 import options,LOCK

class ASRWorkspace(ModelWorkspace):
    def _asr_source(self,con,bundle_id,view_id,state,historical=False):
        bundle=SQLiteBundle(self,con,bundle_id,state)
        need(type(view_id) is str and view_id in bundle.views,'unknown_view');view=bundle.views[view_id]
        need(view['identity']['decoded']['kind']=='audio' and view['identity']['decoded']['rate_hz']==16000,'asr_requires_16000_audio')
        selector=full_selector(view)
        location=bundle.resolve({'view_id':view_id,'expected_source_sha256':view['source_sha256'],'selector':selector},read_historical=historical)
        return location,selector,bundle.read_view_bytes(view_id)

    def _asr_visibility(self,run,state):
        source=run['source_location']
        if source['source_id'] not in state['allowed_assets']:return 'redacted'
        return 'current' if state['current_heads'].get(source['source_id'])==source['source_sha256'] else 'historical'

    def _receipt_view(self,con,receipt,owner,state):
        result=super()._receipt_view(con,receipt,owner,state)
        if receipt['action'] in ('start_asr','finish_asr'):
            run=self._get(con,'asr_run',receipt['result']['run_id']);visibility=self._asr_visibility(run,state)
            if visibility=='redacted':return {'namespace':receipt['namespace'],'operation_id':receipt['operation_id'],'outcome':'committed','visibility':'redacted'}
            result['visibility']=visibility
        return result

    def asr_input(self,bundle_id,view_id):
        with self.store.snapshot() as con:
            _,_,state=self._context(con);location,selector,raw=self._asr_source(con,bundle_id,view_id,state)
            return {'location':location,'selector':selector,'raw':raw}

    def start_asr(self,task_id,bundle_id,view_id,settings,execution_kind,operation_id):
        settings=options(settings);need(execution_kind in ('local_asr','authored_control'),'invalid_execution_kind')
        def mutate(con,owner,policy,state):
            self._task(con,task_id,owner);location,selector,_=self._asr_source(con,bundle_id,view_id,state);rid=uid('asr')
            record={'run_id':rid,'owner_id':owner,'task_id':task_id,'bundle_id':bundle_id,'view_id':view_id,'source_location':location,
                'source_selector':selector,'settings':settings,'execution_kind':execution_kind,'model':LOCK['model'],'commit':LOCK['commit'],'state':'started','created_at_ns':time.time_ns()}
            self._put(con,'asr_run',rid,record);return {'run_id':rid,'state':'started'},task_id,None
        return self._run('start_asr',operation_id,{'task_id':task_id,'bundle_id':bundle_id,'view_id':view_id,'settings':settings,'execution_kind':execution_kind},mutate)

    def finish_asr(self,run_id,raw,artifacts,report,operation_id):
        sid(run_id);need(type(raw) is bytes and len(raw)<=1048576,'asr_response_too_large')
        need(type(artifacts) is dict and set(artifacts)<={'asr-inputs.npz'} and all(type(v) is bytes and len(v)<=20*1024*1024 for v in artifacts.values()),'invalid_asr_artifacts')
        need(type(report) is dict and len(canonical(report))<=1048576,'invalid_asr_report')
        def mutate(con,owner,policy,state):
            run=self._get(con,'asr_run',run_id);need(run['owner_id']==owner,'asr_scope');self._task(con,run['task_id'],owner)
            need(self._get(con,'asr_result',run_id,False) is None,'asr_result_exists')
            need(report.get('execution_kind')==run['execution_kind'],'asr_origin_binding')
            need(report.get('outcome') in ('returned','error','abandoned'),'invalid_asr_outcome')
            result={'run_id':run_id,'owner_id':owner,'raw_sha256':self._add_blob(con,raw),'raw_bytes':len(raw),
                'artifacts':{k:self._add_blob(con,v) for k,v in artifacts.items()},'report':copy.deepcopy(report),'state':'failed','created_at_ns':time.time_ns()}
            if report['outcome']=='returned':
                try:
                    value=strict_json(raw,1048576);need(type(value) is dict and {'text','language','segments'}<=set(value),'invalid_asr_result')
                    need(value['language']==run['settings']['language'],'asr_language_binding')
                    need(type(value['text']) is str and type(value['segments']) is list,'invalid_asr_result')
                    for segment in value['segments']:
                        need(type(segment) is dict and {'text','tokens','start','end'}<=set(segment),'invalid_asr_segment')
                        need(type(segment['text']) is str and type(segment['tokens']) is list and all(type(t) is int and t>=0 for t in segment['tokens']),'invalid_asr_segment')
                        need(type(segment['start']) in (int,float) and type(segment['end']) in (int,float),'invalid_asr_segment')
                    result['segment_timing_status']='predictions_retained_not_used_as_character_alignment'
                    location,_,_=self._asr_source(con,run['bundle_id'],run['view_id'],state)
                    need(location==run['source_location'],'asr_source_binding')
                    if not value['text'].strip():result['state']='empty_transcript'
                    else:
                        text_size(value['text'],4096,'asr_text_too_large');did='D'+sha(run_id.encode())[:30]
                        derivation={'derivation_id':did,'view_id':run['view_id'],'source_selector':run['source_selector'],'text':value['text'],
                            'origin':'asr_model' if run['execution_kind']=='local_asr' else 'asr_control','asr_run_id':run_id,
                            'asr_response_sha256':result['raw_sha256'],'timing_basis':'entire_input_view; predicted segments are not character alignment'}
                        self._put(con,'asr_derivation',did,derivation);result.update(state='transcript_ready',derivation_id=did)
                except EvidenceError as exc:result.update(state='unusable_transcript',error=exc.code)
            self._put(con,'asr_result',run_id,result)
            return {'run_id':run_id,'state':result['state'],'derivation_id':result.get('derivation_id')},run['task_id'],None
        return self._run('finish_asr',operation_id,{'run_id':run_id,'raw_sha256':sha(raw),'artifacts':{k:sha(v) for k,v in artifacts.items()},'report_sha256':sha(canonical(report))},mutate)

    def _verify_asr_derivation(self,con,record,bundle_id):
        owner,_,state=self._context(con);rid=record.get('asr_run_id');sid(rid)
        run=self._get(con,'asr_run',rid);need(run['owner_id']==owner,'asr_scope');self._task(con,run['task_id'],owner)
        need(run['bundle_id']==bundle_id,'asr_bundle_binding');result=self._get(con,'asr_result',rid)
        need(result['state']=='transcript_ready' and result['derivation_id']==record['derivation_id'],'asr_derivation_unavailable')
        saved=self._get(con,'asr_derivation',record['derivation_id']);need(canonical(saved)==canonical(record),'asr_derivation_changed')
        original=strict_json(self._blob(con,result['raw_sha256']),1048576)
        need(original['text']==record['text'] and result['raw_sha256']==record['asr_response_sha256'],'asr_text_binding')
        location,selector,_=self._asr_source(con,bundle_id,run['view_id'],state)
        need(location==run['source_location'] and selector==record['source_selector'],'asr_source_binding')

    def read_asr(self,run_id,artifact=None):
        sid(run_id)
        with self.store.snapshot() as con:
            owner,_,state=self._context(con);run=self._get(con,'asr_run',run_id);need(run['owner_id']==owner,'asr_scope');self._task(con,run['task_id'],owner)
            visibility=self._asr_visibility(run,state)
            if visibility=='redacted':return {'run_id':run_id,'visibility':'redacted'}
            result=self._get(con,'asr_result',run_id,False)
            response={'run':run,'result':result,'state':result['state'] if result else 'started_result_missing','visibility':visibility}
            if result and result.get('derivation_id'):response['derivation']=self._get(con,'asr_derivation',result['derivation_id'])
            if artifact is not None:
                need(type(artifact) is str and result is not None,'asr_artifact_unavailable')
                digest=result['raw_sha256'] if artifact=='response.raw' else result['artifacts'].get(artifact)
                need(digest is not None,'asr_artifact_unavailable');response['body_base64']=base64.b64encode(self._blob(con,digest)).decode('ascii')
            return response
