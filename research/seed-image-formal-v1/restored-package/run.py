"""Run fixed, original arithmetic cases into a new output directory."""
import argparse,datetime,os,platform,subprocess,sys
from pathlib import Path
from common import ROOT,SOURCE_FILES,OUTPUT_FILES,identity,load,write_new
def main():
    if not __debug__:raise RuntimeError('Run without -O; arithmetic assertions must remain enabled.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,help='A new output directory; existing paths are refused.')
    args=parser.parse_args();out=Path(args.out).resolve()
    sources={name:identity(ROOT/name) for name in SOURCE_FILES}
    out.mkdir(parents=True,exist_ok=False)
    for label in ['primary','support']:
        completed=subprocess.run([sys.executable,'-B','-X','utf8',str(ROOT/f'checks_{label}.py'),str(out/f'{label}.json')],
                                 cwd=out,capture_output=True,env={**os.environ,'PYTHONOPTIMIZE':'0'})
        with (out/f'{label}.log').open('xb') as f:f.write(completed.stdout+completed.stderr)
        if completed.returncode:raise RuntimeError(f'{label} checks failed: see {out / (label+".log")}')
    first=load(out/'primary.json');second=load(out/'support.json')
    summary={'schema':'seed-image-run-v1','groups':first['groups']+second['groups'],
             'published_numeric_cells':first['published_numeric_cells_checked']+second['published_numeric_cells_checked'],
             'original_examples_not_quality_measurements':True,'model_calls':0,'training_runs':0,'GPU_runs':0}
    write_new(out/'summary.json',summary)
    assert sources=={name:identity(ROOT/name) for name in SOURCE_FILES},'source changed during execution'
    write_new(out/'manifest.json',{'schema':'seed-image-manifest-v1','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'python':platform.python_version(),'sources':sources,'outputs':{name:identity(out/name) for name in OUTPUT_FILES},
              'scope':'original fixed arithmetic and historical published values; no model execution'})
    print('Saved 20 finite groups. Verify with: python -B verify_saved.py "'+str(out)+'"')
if __name__=='__main__':main()
