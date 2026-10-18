"""Explicit offline processor preflight or one local model run for a prepared attempt."""
from pathlib import Path
import argparse,json,time
from .evidence_v1 import EvidenceError,need,canonical
from .legacy_bridge_v1 import AppError
from .packet_v4 import strict_json
from .workspace_asr_v1 import ASRWorkspace as ModelWorkspace
from .qwen_adapter_v2 import QwenAdapter,DEFAULTS,options

def inspect_run(workspace,run_id):
    with ModelWorkspace(workspace) as app:return app.read_model(run_id)

def execute(workspace,attempt_id,model_dir,settings,operation_id):
    # Check the receipt before starting any heavy work. A retry is an observation.
    with ModelWorkspace(workspace,writable=True) as app:
        previous=app.operation(operation_id)
        receipt=app.start_model(attempt_id,settings,'local_model',operation_id)
        if previous['outcome']!='not_found':
            return {'action':'existing_operation_no_execution','receipt':receipt}
        packet=app.model_input(attempt_id)
    # No Workspace or SQLite connection is kept open across preprocessing/generation.
    raw=b'';artifacts={};report={'execution_kind':'local_model','termination':'error'};stage='processor_load';adapter=None;started=time.perf_counter()
    try:
        adapter=QwenAdapter(model_dir,settings);stage='preprocess'
        inputs,artifacts,preflight=adapter.preprocess(packet);report['preflight']=preflight;stage='load_and_generate'
        raw,generated,result=adapter.generate(inputs);artifacts.update(generated);report.update(result)
    except (Exception,KeyboardInterrupt) as exc:
        if adapter is not None:report.update(adapter.progress_report)
        report.update(termination='error',error={'stage':stage,'code':getattr(exc,'code',type(exc).__name__),'detail':str(exc)[:1024]})
    report['execution_wall_seconds']=time.perf_counter()-started
    # An archive failure propagates; it must not be reported as a committed model result.
    with ModelWorkspace(workspace,writable=True) as app:
        result=app.finish_model(attempt_id,raw,artifacts,report,operation_id+'-finish')
    return {'action':'executed_once','receipt':result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['preflight','run','status','abandon'])
    parser.add_argument('--workspace',required=True);parser.add_argument('--attempt',required=True)
    parser.add_argument('--model-dir');parser.add_argument('--settings');parser.add_argument('--operation-id');parser.add_argument('--output')
    args=parser.parse_args()
    try:
        settings=dict(DEFAULTS) if args.settings is None else options(strict_json(Path(args.settings).read_bytes()))
        if args.action=='status':result=inspect_run(args.workspace,args.attempt)
        elif args.action=='abandon':
            need(args.operation_id is not None,'operation_required')
            with ModelWorkspace(args.workspace,writable=True) as app:
                current=app.read_model(args.attempt);need(current['visibility']!='redacted','source_forbidden')
                result=app.finish_model(args.attempt,b'',{}, {'execution_kind':current['run']['execution_kind'],'termination':'abandoned'},args.operation_id)
        else:
            need(args.model_dir is not None,'model_directory_required')
            if args.action=='run':
                need(args.operation_id is not None and len(args.operation_id)<=88,'operation_required')
                need(args.output is None,'unexpected_output')
                result=execute(args.workspace,args.attempt,args.model_dir,settings,args.operation_id)
            else:
                need(args.output is not None,'output_required');out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
                with ModelWorkspace(args.workspace) as app:packet=app.model_input(args.attempt)
                adapter=QwenAdapter(args.model_dir,settings);_,artifacts,report=adapter.preprocess(packet)
                for name,raw in artifacts.items():(out/name).write_bytes(raw)
                (out/'report.json').write_bytes(canonical(report)+b'\n')
                result={'output':str(out),'input_tokens':report['input_tokens'],'images':len(report['image_mapping']),'model_execution':'not_started'}
        print(json.dumps({'status':'ok','result':result},ensure_ascii=False))
        if args.action=='run' and result.get('action')=='executed_once':
            return 0 if result['receipt'].get('result',{}).get('state')=='candidate_passed' else 3
        return 0
    except (AppError,EvidenceError,OSError,ValueError,ImportError) as exc:
        print(json.dumps({'status':'error','code':getattr(exc,'code',type(exc).__name__),'outcome':getattr(exc,'outcome',None)},ensure_ascii=False));return 2

if __name__=='__main__':raise SystemExit(main())
