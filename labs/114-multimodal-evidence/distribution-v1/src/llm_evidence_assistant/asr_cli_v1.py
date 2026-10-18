"""Explicit native ASR preflight/run/status/abandon; no automatic model download."""
from pathlib import Path
import argparse,json,time
from .evidence_v1 import need,canonical,EvidenceError,exact_keys
from .legacy_bridge_v1 import AppError
from .packet_v4 import strict_json
from .workspace_asr_v1 import ASRWorkspace
from .whisper_adapter_v1 import WhisperAdapter

def execute(workspace,request,source_dir,weight_path):
    with ASRWorkspace(workspace,writable=True) as app:
        previous=app.operation(request['operation_id']);start=app.start_asr(execution_kind='local_asr',**request)
        if previous['outcome']!='not_found':return {'action':'existing_operation_no_execution','receipt':start}
        rid=start['result']['run_id'];data=app.asr_input(request['bundle_id'],request['view_id'])
    raw=b'';artifacts={};report={'execution_kind':'local_asr','outcome':'error'};adapter=None;stage='source_load';started=time.perf_counter()
    try:
        adapter=WhisperAdapter(source_dir,request['settings']);stage='frontend'
        audio,artifacts,preflight=adapter.preprocess(data['raw']);report['preflight']=preflight;stage='model_load_and_transcribe'
        raw,result=adapter.transcribe(audio,weight_path);report.update(result)
    except (Exception,KeyboardInterrupt) as exc:
        if adapter is not None:report.update(adapter.progress)
        report.update(outcome='error',error={'stage':stage,'code':getattr(exc,'code',type(exc).__name__),'detail':str(exc)[:1024]})
    report['execution_wall_seconds']=time.perf_counter()-started
    with ASRWorkspace(workspace,writable=True) as app:
        receipt=app.finish_asr(rid,raw,artifacts,report,request['operation_id']+'-finish')
    return {'action':'executed_once','receipt':receipt}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['preflight','run','status','abandon'])
    parser.add_argument('--workspace',required=True);parser.add_argument('--request',required=True)
    parser.add_argument('--source-dir');parser.add_argument('--weights');parser.add_argument('--output');args=parser.parse_args()
    try:
        request=strict_json(Path(args.request).read_bytes())
        if args.action=='status':
            exact_keys(request,{'run_id'})
            with ASRWorkspace(args.workspace) as app:result=app.read_asr(**request)
        elif args.action=='abandon':
            exact_keys(request,{'run_id','operation_id'})
            with ASRWorkspace(args.workspace,writable=True) as app:
                current=app.read_asr(request['run_id']);need(current['visibility']!='redacted','source_forbidden')
                result=app.finish_asr(raw=b'',artifacts={},report={'execution_kind':current['run']['execution_kind'],'outcome':'abandoned'},**request)
        else:
            fields={'bundle_id','view_id','settings'}|({'task_id','operation_id'} if args.action=='run' else set())
            exact_keys(request,fields);need(args.source_dir is not None,'source_directory_required')
            if args.action=='run':
                need(args.weights is not None and args.output is None,'weights_required_without_output')
                need(type(request['operation_id']) is str and len(request['operation_id'])<=88,'invalid_id')
                result=execute(args.workspace,request,args.source_dir,args.weights)
            else:
                need(args.output is not None and args.weights is None,'output_required_without_weights')
                out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
                with ASRWorkspace(args.workspace) as app:data=app.asr_input(request['bundle_id'],request['view_id'])
                adapter=WhisperAdapter(args.source_dir,request['settings']);_,artifacts,report=adapter.preprocess(data['raw'])
                for name,body in artifacts.items():(out/name).write_bytes(body)
                (out/'report.json').write_bytes(canonical(report)+b'\n')
                result={'output':str(out),'samples':report['samples'],'log_mel_shape':report['log_mel_shape'],'asr_execution':'not_started'}
        print(json.dumps({'status':'ok','result':result},ensure_ascii=False))
        if args.action=='run' and result.get('action')=='executed_once':
            return 0 if result['receipt'].get('result',{}).get('state') in ('transcript_ready','empty_transcript') else 3
        return 0
    except (AppError,EvidenceError,OSError,ValueError,ImportError) as exc:
        print(json.dumps({'status':'error','code':getattr(exc,'code',type(exc).__name__),'outcome':getattr(exc,'outcome',None)},ensure_ascii=False));return 2

if __name__=='__main__':raise SystemExit(main())
