"""Outside-repository, five-process save/reopen control using two frozen inputs; no model."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from common_v1 import LAB, ROOT, canonical, checked_imports, identity, new_output, read, require, verify_manifest, write


def check(output):
    output=new_output(output)
    checked_imports()
    prepared=LAB/'prepared-v2';retrieval=LAB/'results/retrieval-v1'
    manifest=verify_manifest(prepared);verify_manifest(retrieval)
    (output/'reader_check_v1.py').write_bytes(Path(__file__).read_bytes())
    commands=[]
    workspace=output/'workspace'
    def execute(name,request):
        request_path=output/(name+'-request.json');write(request_path,request)
        argv=[sys.executable,'-B','-X','utf8',str(LAB/'state_worker_v1.py'),'--request',str(request_path),'--output',str(output/name)]
        env=os.environ.copy();env.pop('PYTHONPATH',None)
        started=time.perf_counter()
        with (output/(name+'.stdout')).open('xb') as stdout,(output/(name+'.stderr')).open('xb') as stderr:
            result=subprocess.run(argv,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,timeout=60)
        commands.append(dict(name=name,argv=argv,cwd=str(ROOT),exit_code=result.returncode,elapsed_seconds=time.perf_counter()-started))
        require(result.returncode==0,'worker failed '+name)
        report=read(output/name/'report.json');require(report['passed'],'worker report '+name)
        return report
    try:
        execute('init',dict(action='init',workspace=str(workspace),bundle=str(prepared/'bundle-current'),catalog_sha256=manifest['bundles']['current']['catalog_sha256']))
        pairs=[]
        for policy in ('atomic','adjacent'):
            name=policy+'-control'
            control=execute(name,dict(action='control',workspace=str(workspace),packet_folder=str(retrieval/policy/'P01-comparison'),key=policy+'-reader'))
            observed=execute(policy+'-observe',dict(action='observe',workspace=str(workspace),control_report=str(output/name/'report.json')))
            require(control['pid']!=observed['pid'],'independent reopen process')
            pairs.append(dict(policy=policy,attempt_id=control['attempt_id'],original_packet_sha256=control['original_packet_sha256'],
                              model_input_sha256=control['model_input_sha256'],candidate_sha256=control['candidate_sha256'],
                              writer_pid=control['pid'],observer_pid=observed['pid'],saved_review_state='unreviewed'))
        from workspace_asr_v1 import ASRWorkspace
        with ASRWorkspace(workspace) as app:
            counts=dict(app.store.connection.execute('SELECT kind,COUNT(*) FROM mm_records GROUP BY kind').fetchall())
        require(counts.get('attempt')==counts.get('candidate')==counts.get('note')==2
                and counts.get('review',0)==counts.get('model_run',0)==0,'reader control counts')
        verify_manifest(prepared);verify_manifest(retrieval)
        result=dict(passed=True,commands=commands,pairs=pairs,counts=counts,actual_model_forward_calls=0,
                    tokenization_calls=0,ASR_calls=0,scope='two operator-supplied quote controls; not model answers or whole matrix rerun',
                    prepared_and_retrieval_unchanged=True)
    except Exception as exc:
        result=dict(passed=False,error=str(exc),traceback=traceback.format_exc(),commands=commands,actual_model_forward_calls=0)
    write(output/'report.json',result)
    write(output/'manifest.json',{'files':[identity(p,output) for p in sorted(output.rglob('*')) if p.is_file()]})
    print(canonical(dict(passed=result['passed'],worker_processes=len(commands),error=result.get('error'),model_forward_calls=0)).decode())
    return 0 if result['passed'] else 1


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True)
    raise SystemExit(check(p.parse_args().output))
