"""Verify bytes and replay with trusted local modules, never report-directory imports."""
if not __debug__:
    raise RuntimeError('Lab64 verification requires checks enabled; do not use python -O/-OO')

from pathlib import Path
import argparse, json, platform, traceback
import mechanisms as m
import checks
import storage as s

def verify(directory,source_dir=None,counter=None):
    counter={} if counter is None else counter
    saved=s.read_json(directory/'identity.json');trusted=s.identity()
    if saved!=trusted:raise ValueError('run identity does not match trusted current implementation')
    if s.source_manifest(directory/'sources')!=saved['sources']:raise ValueError('saved source snapshot changed')
    if source_dir is not None and s.source_manifest(source_dir)!=saved['sources']:raise ValueError('source-dir bytes mismatch')
    b=(directory/'fixture.json').read_bytes()
    if {'bytes':len(b),'sha256':s.digest(b)}!=saved['fixture']:raise ValueError('saved fixture changed')
    if (directory/'failure.json').exists() or not (directory/'report.json').exists():raise ValueError('incomplete or failed run')
    context=s.read_json(directory/'execution.json')
    if context.get('status')!='complete' or context.get('report_builds_started')!=1 or context.get('check_suites_started')!=1:
        raise ValueError('execution completion/counts mismatch')
    f=json.loads(b); events=[];counter['report_replays_started']=1
    report=m.build_report(f,events.append)
    if m.encode(report)!=s.read_json(directory/'report.json'):raise ValueError('saved report differs from trusted replay')
    if m.encode(report)!=s.read_json(directory/'pending-report.json'):raise ValueError('saved pending payload differs')
    actual_events=[json.loads(line) for line in (directory/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    if m.encode(events)!=actual_events:raise ValueError('saved event replay differs')
    counter['check_suites_started']=1
    cc=[];counter['completed_mechanism_checks']=cc
    for item in checks.run_checks(f,report):cc.append(item)
    if cc!=s.read_json(directory/'checks.json'):raise ValueError('saved check records differ')
    progress=s.read_json(directory/'progress.json')
    if progress['stage']!='complete' or progress['completed_events']!=len(events) or progress['completed_checks']!=cc:
        raise ValueError('progress completion mismatch')
    return {'status':'pass','mechanism_groups':len(cc),'comparisons':sum(c['comparisons'] for c in cc),
            'events':len(events),'model_runs':0,'random_samples':0,**counter}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run-dir',type=Path,required=True)
    ap.add_argument('--source-dir',type=Path);ap.add_argument('--record',type=Path,required=True)
    args=ap.parse_args()
    if args.record.exists():raise FileExistsError(args.record)
    counter={'report_replays_started':0,'check_suites_started':0}
    metadata={'verifier_sha256':s.digest(Path(__file__).read_bytes()),'python':platform.python_version(),
              'run_dir':str(args.run_dir.resolve()),'source_dir_mode':'trusted-current-local-modules',
              'additional_source_bytes':str(args.source_dir.resolve()) if args.source_dir else None}
    try:
        result={**metadata,**verify(args.run_dir.resolve(),args.source_dir,counter)}
        s.dump_new(args.record,result);print(json.dumps(result))
    except BaseException as error:
        result={**metadata,'status':'reject','type':type(error).__name__,'message':str(error),**counter,
                'traceback':traceback.format_exc()}
        s.dump_new(args.record,result);print(json.dumps(result));raise

if __name__=='__main__':main()
