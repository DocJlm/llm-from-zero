"""Validate saved records against fixed known answers without executing the check modules."""
from pathlib import Path
import argparse,math
from common import ROOT,SOURCE_FILES,OUTPUT_FILES,identity,load
def compare(actual,expected,path='$'):
    if type(expected) is float:
        if type(actual) not in (int,float) or not math.isfinite(actual) or not math.isclose(actual,expected,rel_tol=1e-9,abs_tol=1e-8):
            raise ValueError('numeric mismatch at '+path)
    elif type(actual) is not type(expected):raise ValueError('type mismatch at '+path)
    elif isinstance(expected,dict):
        if actual.keys()!=expected.keys():raise ValueError('field mismatch at '+path)
        for key,value in expected.items():compare(actual[key],value,path+'.'+key)
    elif isinstance(expected,list):
        if len(actual)!=len(expected):raise ValueError('length mismatch at '+path)
        for i,(a,e) in enumerate(zip(actual,expected)):compare(a,e,f'{path}[{i}]')
    elif actual!=expected:raise ValueError('value mismatch at '+path)
def verify(out):
    expected_names=set(OUTPUT_FILES+['manifest.json'])
    if {p.name for p in out.iterdir()}!=expected_names or any(p.is_symlink() or not p.is_file() for p in out.iterdir()):
        raise ValueError('output file set mismatch')
    manifest=load(out/'manifest.json')
    if set(manifest)!=set(['schema','created_at','python','sources','outputs','scope']) or manifest['schema']!='seed-video-manifest-v1':
        raise ValueError('manifest schema')
    if set(manifest['sources'])!=set(SOURCE_FILES) or set(manifest['outputs'])!=set(OUTPUT_FILES):raise ValueError('identity set')
    for name in SOURCE_FILES:
        if identity(ROOT/name)!=manifest['sources'][name]:raise ValueError('source identity mismatch: '+name)
    for name in OUTPUT_FILES:
        if identity(out/name)!=manifest['outputs'][name]:raise ValueError('output identity mismatch: '+name)
    for label in ['mechanisms','disclosures']:
        compare(load(out/f'{label}.json'),load(ROOT/f'expected-{label}.json'),'$.'+label)
    compare(load(out/'summary.json'),{'schema':'seed-video-run-v1','groups':11,'published_numeric_cells':2008,
        'original_examples_not_quality_measurements':True,'model_calls':0,'training_runs':0,'GPU_runs':0},'$.summary')
    return {'passed':True,'groups':11,'published_numeric_cells':2008,'known_answer_comparison':'all fields; floats abs 1e-8 / rel 1e-9',
            'check_modules_executed_by_verifier':False,'output_files':6}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output');args=parser.parse_args()
    import json
    print(json.dumps(verify(Path(args.output).resolve()),ensure_ascii=False))
if __name__=='__main__':main()
