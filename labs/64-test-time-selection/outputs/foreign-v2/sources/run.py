"""Generate one immutable finite-mechanism run; no model execution."""
if not __debug__:
    raise RuntimeError('Lab64 requires checks enabled; do not use python -O/-OO')

from pathlib import Path
import argparse, datetime, json, shutil, sys, traceback
import mechanisms as m
import checks
import storage as s

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--inject-failure-after-first-pool',action='store_true')
    args=ap.parse_args(); out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)  # Never overwrite an earlier run.
    execution={'cwd':str(Path.cwd()),'python_executable':sys.executable,
               'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'report_builds_started':0,'check_suites_started':0,'injected_failure':args.inject_failure_after_first_pool}
    completed_checks=[];event_count=0;stage='identity';last_event=None
    try:
        s.dump_new(out/'identity.json',s.identity())
        shutil.copyfile(s.HERE/'fixture.json',out/'fixture.json')
        (out/'sources').mkdir()
        for name in s.SOURCE_NAMES:shutil.copyfile(s.HERE/name,out/'sources'/name)
        s.dump_new(out/'checks.json',completed_checks)
        s.dump_progress(out/'execution.json',execution)
        f=s.read_json(out/'fixture.json')
        with (out/'events.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
            def emit(event):
                nonlocal event_count,last_event
                stream.write(json.dumps(m.encode(event),ensure_ascii=False,allow_nan=False)+'\n');stream.flush()
                event_count+=1;last_event={'kind':event['kind'],'pool':event.get('pool')}
                s.dump_progress(out/'progress.json',{'stage':stage,'completed_events':event_count,'last_event':last_event,
                                                    'completed_checks':completed_checks})
                if args.inject_failure_after_first_pool and event['kind']=='pool_complete' and event['pool']=='study-time':
                    raise RuntimeError('predeclared failure after saved study-time pool')
            stage='build_report';execution['report_builds_started']=1;s.dump_progress(out/'execution.json',execution)
            report=m.build_report(f,emit)
        s.dump_new(out/'pending-report.json',report)
        stage='mechanism_checks';execution['check_suites_started']=1;s.dump_progress(out/'execution.json',execution)
        for check in checks.run_checks(f,report):
            completed_checks.append(check);s.dump_progress(out/'checks.json',completed_checks)
            s.dump_progress(out/'progress.json',{'stage':stage,'completed_events':event_count,'last_event':last_event,
                                                'completed_checks':completed_checks})
        if len(completed_checks)!=23:raise RuntimeError('incomplete mechanism checks')
        s.dump_new(out/'report.json',report)
        execution['status']='complete';s.dump_progress(out/'execution.json',execution)
        s.dump_progress(out/'progress.json',{'stage':'complete','completed_events':event_count,'last_event':last_event,'completed_checks':completed_checks})
        print(json.dumps({'status':'complete','out':str(out),'mechanism_groups':len(completed_checks),
                          'comparisons':sum(c['comparisons'] for c in completed_checks),'events':event_count,
                          'report_builds_started':1,'check_suites_started':1,'model_runs':0,'random_samples':0}))
    except BaseException as error:
        execution['status']='failed';s.dump_progress(out/'execution.json',execution)
        s.dump_new(out/'failure.json',{'stage':stage,'type':type(error).__name__,'message':str(error),
                                      'traceback':traceback.format_exc(),'completed_events':event_count,
                                      'last_event':last_event,'completed_checks':completed_checks})
        raise

if __name__=='__main__':main()
