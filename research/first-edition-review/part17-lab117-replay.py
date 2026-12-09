"""Re-run the Lab117 ZIP and the independent row challenge. Keep upstream code outside the repository history."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from part17_reader_zip import ROOT,HERE,read,write,digest,unpack,refuse_overwrite

LAB=ROOT/'labs/117-replication-target'
WORK=ROOT/'.references/part17-question'
EVIDENCE=HERE/'part17-lab117'
sys.path.insert(0,str(LAB))
from inspect_rows import inspect


def main():
    WORK.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix='linear-',dir=WORK))
    lab,package=unpack(LAB.name,folder,'test_contract_v1.py')
    protocol=read(lab/'protocol-v1.json')
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONUTF8='1')
    for key in ['PYTHONPATH','PYTHONHOME']:
        env.pop(key,None)
    py=[sys.executable,'-B','-X','utf8']
    src=folder/'upstream'
    downloaded=subprocess.run(py+[lab/'fetch_source_v1.py','--output-dir',src],cwd=folder,env=env,
                              capture_output=True,timeout=110)
    (folder/'fetch.log').write_bytes(downloaded.stdout+downloaded.stderr)
    fetched=downloaded.returncode==0
    cached=ROOT/'.references/adaptation-primary/microsoft/LoRA'
    layer=src/'layers.py' if fetched else cached/'loralib/layers.py'
    license_file=src/'LICENSE.md' if fetched else cached/'LICENSE.md'
    assert digest(layer)==digest(cached/'loralib/layers.py')==protocol['source']['sha256']
    assert digest(license_file)=='c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383'
    evidence=dict(download=package,fetched_with_reader=fetched,source_sha256=digest(layer),
                  license_sha256=digest(license_file),fetch_exit=downloaded.returncode,
                  sha256=digest(Path(__file__)),plan=digest(HERE/'part17-lab117-plan.md'),
                  independent_check=digest(LAB/'inspect_rows.py'),runs={})
    if not fetched:
        evidence['fetch_error_sha256']=digest(folder/'fetch.log')
    EVIDENCE.mkdir(exist_ok=True)
    for name,fixture in [('original',lab/'fixture-v1.json'),('challenge',LAB/'probe-null-direction.json')]:
        out=folder/name
        cmd=py+[lab/'replicate_v1.py','--layers',layer,'--output',out]
        if name=='challenge':
            cmd+=['--fixture',fixture]
        run=subprocess.run(cmd,capture_output=True,env=env,cwd=folder,timeout=120)
        (folder/(name+'.log')).write_bytes(run.stdout+run.stderr)
        assert run.returncode==0, (name,run.stdout[-400:],run.stderr[-500:])
        report=read(out/'report.json')
        assert report['passed'] and not report['paper_training_reproduced'] and report['benchmark_results'] is None
        assert digest(out/fixture.name)==digest(fixture)
        assert report['runtime']['matches_declared_torch_version'] and report['runtime']['threads']==1
        assert report['runtime']['deterministic_algorithms'] and not report['runtime']['explicit_runtime_variation']
        # Strip local file paths in the shareable projection. All numeric arrays and identities remain intact.
        for item in report['sources'].values():
            item.pop('path')
        write(EVIDENCE/(name+'.json'),report)
        independent=inspect(report,fixture)
        write(EVIDENCE/(name+'-rows.json'),independent)
        row=dict(local_raw_report_sha256=digest(out/'report.json'),projection_sha256=digest(EVIDENCE/(name+'.json')),
                 rows_sha256=digest(EVIDENCE/(name+'-rows.json')),duplicate_rejected=refuse_overwrite(cmd,folder,out))
        if name=='original':
            previous=read(lab/'results/reference-v1/execution/report.json')
            row['cases_match_previous']=previous['cases']==report['cases']
        else:
            assert {k:v for k,v in read(fixture).items() if k not in ['origin','X']}=={
                k:v for k,v in read(lab/'fixture-v1.json').items() if k not in ['origin','X']}
            for case in independent['cases']:
                for state in case['states']:
                    for ref in ('missing','double'):
                        assert state['flags'][ref]==[False,False,not case['zero_B']], (case,state)
            row['nonzero_B_checked_per_row']=8*5*2
            row['zero_B_checked_per_row']=5*2
        evidence['runs'][name]=row
        print(name,row,flush=True)
    write(EVIDENCE/'audit.json',evidence)
    print('fresh download',fetched)


if __name__=='__main__':
    main()
