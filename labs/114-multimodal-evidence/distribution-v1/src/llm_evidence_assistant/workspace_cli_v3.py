"""Local SQLite extension commands. No model calls; no public server."""
from pathlib import Path
import argparse,base64,json
from .legacy_bridge_v1 import Runtime,AppError,obj
from .evidence_v1 import EvidenceError,exact_keys,need
from .packet_v4 import strict_json
from .workspace_asr_v1 import ASRWorkspace as Workspace

FIELDS={
 'task':{'task_id','title','operation_id'},
 'adopt':{'folder','catalog_sha256','expected_state_revision','operation_id'},
 'access':{'allowed_assets','expected_state_revision','operation_id'},
 'prepare':{'task_id','bundle_id','plan','derivations','operation_id'},
 'submit':{'attempt_id','candidate_path','operation_id'},
 'review':{'attempt_id','expected_candidate_sha256','expected_review_revision','claim_reviews','no_claims_reason','operation_id'},
 'save':{'attempt_id','note_id','expected_note_revision','title','annotation','operation_id'},
 'operation':{'operation_id'},'attempt':{'attempt_id'},'note':{'note_id','revision_id'},'media':{'bundle_id','view_id'}}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['init','enable','status',*FIELDS]);p.add_argument('--workspace',required=True);p.add_argument('--request')
    args=p.parse_args()
    try:
        request={}
        if args.action in FIELDS:
            need(args.request is not None,'request_required')
            with Path(args.request).open('rb') as f:request=strict_json(f.read(1048577),1048576)
            exact_keys(request,FIELDS[args.action])
        else:need(args.request is None,'unexpected_request')
        if args.action=='init':
            with Runtime(args.workspace,initialize=True) as old:result=old.status()
        elif args.action=='task':
            with Runtime(args.workspace,writable=True) as old:result=old.create_task(obj('task_create',**request))
        else:
            writable=args.action in ['adopt','access','prepare','submit','review','save']
            with Workspace(args.workspace,writable=writable,enable=args.action=='enable') as app:
                if args.action in ['status','enable']:result=app.status()
                elif args.action=='adopt':result=app.adopt_bundle(**request)
                elif args.action=='access':result=app.set_access(**request)
                elif args.action=='prepare':result=app.prepare(**request)
                elif args.action=='submit':
                    path=request.pop('candidate_path')
                    with Path(path).open('rb') as f:raw=f.read(32769)
                    result=app.submit_candidate(raw=raw,**request)
                elif args.action=='review':result=app.review(**request)
                elif args.action=='save':result=app.save_note(**request)
                elif args.action=='operation':result=app.operation(**request)
                elif args.action=='attempt':result=app.read_attempt(**request)
                elif args.action=='note':result=app.read_note(**request)
                else:
                    result=app.read_media(**request);result['body_base64']=base64.b64encode(result.pop('bytes')).decode('ascii')
        print(json.dumps({'status':'ok','result':result},ensure_ascii=False));return 0
    except (AppError,EvidenceError,OSError) as exc:
        print(json.dumps({'status':'error','code':getattr(exc,'code','file_io'),'outcome':getattr(exc,'outcome',None)},ensure_ascii=False));return 2
if __name__=='__main__':raise SystemExit(main())
