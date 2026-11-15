"""Run frozen C3 cases once and preserve per-case evidence, including failures.

Loads selected unchanged AST bodies from the ignored, SHA-pinned upstream cache.
Does not vendor upstream source into this repository or import its entrypoints.
"""
from pathlib import Path
from datetime import datetime, timezone
from types import SimpleNamespace
import argparse
import ast
import collections.abc
import hashlib
import io
import itertools
import json
import math
import os
import platform
import random
import sys
import traceback
import warnings

ROOT = Path(__file__).resolve().parents[2]
LAB = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
FROZEN = {
    'C3_TIMESFORMER_SPEC_V1.md': '6fcf11943acfd99c5cae5f131c3bc945eb9f6d9f649277b3518a8b6c84484756',
    'author_timesformer_c3_materials_v1.py': '52102176f9c5661d12008f23611da0681e0dabae2678c1479b6ee5effcfef58f',
    'timesformer-c3-inputs-v1.json': 'a8e057ea4382cc59d004a86c85394830ad65aceafef4e33ad6f704381716f0f6',
    'timesformer-c3-expected-v1.json': '1bc1e7d020b7eefc0f433ed1c207f2a4d0cadf13a0eda93c20d9f0ecc5ee4069',
}
MANIFESTS = {
    'research/manifests/multimodal-video-timesformer-code-v1.json': 'b6c06962753aa3a666f46ae4647bfff086b5d6190040dd6dae9b356fc8671363',
    'research/manifests/multimodal-video-timesformer-runtime-v1.json': '37239ba2e093c1b1bae680854bc86e0a6e45c2bfca9d98e7a7d1c60dbd465ddc',
}


def identity(path):
    b = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def save(path, value):
    with path.open('xb') as stream:
        stream.write((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
        stream.flush()
        os.fsync(stream.fileno())


def verify(path, sha, size=None):
    actual = identity(path)
    if actual['sha256'] != sha or (size is not None and actual['bytes'] != size):
        raise ValueError('Identity mismatch: '+actual['path'])
    return actual


def load_runtime(report, runtime_only=False):
    for name, sha in FROZEN.items():
        report['frozen_files'].append(verify(LAB/name,sha))
    manifests = []
    for name,sha in MANIFESTS.items():
        report['manifests'].append(verify(ROOT/name,sha))
        manifests.append(json.loads((ROOT/name).read_text(encoding='utf-8')))
    source, dependency = manifests
    provenance = source['metadata'] + [dependency['metadata']]
    report['acquisition_metadata_not_checked'] = [item['path'] for item in provenance] if runtime_only else []
    for item in source['files'] + dependency['files'] + [dependency['wheel']] + ([] if runtime_only else provenance):
        report['verified_cached_files'].append(verify(ROOT/item['path'],item['sha256'],item['bytes']))
    package_root = (ROOT/dependency['isolated_package_root']).resolve()
    sys.path.insert(0,str(package_root))
    import torch
    import einops
    if not Path(einops.__file__).resolve().is_relative_to(package_root):
        raise RuntimeError('einops did not load from the verified isolated package')
    if einops.__version__ != '0.8.1':
        raise RuntimeError('Unexpected einops version')
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(1703)
    report['environment'] = dict(python=platform.python_version(),platform=platform.platform(),torch=torch.__version__,
                                 einops=einops.__version__,einops_file=Path(einops.__file__).relative_to(ROOT).as_posix(),
                                 device='cpu',arithmetic_dtype='float64',threads=torch.get_num_threads(),seed=1703)
    by_name = {f['upstream_path']:f for f in source['files']}
    def tree(name):
        item = by_name[name]
        path = ROOT/item['path']
        return ast.parse(path.read_text(encoding='utf-8'),filename=str(path)),str(path)
    def compile_nodes(nodes, filename, label, mode='exec'):
        report['extracted_nodes'].append(dict(label=label,source=Path(filename).relative_to(ROOT).as_posix(),
            ranges=[[n.lineno,n.end_lineno] for n in nodes],
            ast_sha256=hashlib.sha256('\n'.join(ast.dump(n,include_attributes=False) for n in nodes).encode()).hexdigest()))
        wrapper = ast.Module(body=nodes,type_ignores=[]) if mode=='exec' else ast.Expression(body=nodes[0])
        return compile(ast.fix_missing_locations(wrapper),filename,mode)
    def definitions(name, names, env):
        parsed, filename = tree(name)
        nodes = [n for n in parsed.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
        if {n.name for n in nodes} != set(names):
            raise ValueError('Missing upstream definitions')
        exec(compile_nodes(nodes,filename,','.join(names)),env)
    util = dict(torch=torch,math=math,warnings=warnings,container_abcs=collections.abc,repeat=itertools.repeat)
    definitions('timesformer/models/vit_utils.py',['_no_grad_trunc_normal_','trunc_normal_','_ntuple'],util)
    vit = dict(torch=torch,nn=torch.nn,F=torch.nn.functional,math=math,warnings=warnings,
               rearrange=einops.rearrange,reduce=einops.reduce,repeat=einops.repeat,
               to_2tuple=util['_ntuple'](2),trunc_normal_=util['trunc_normal_'])
    definitions('timesformer/models/vit.py',['Mlp','Attention','Block','PatchEmbed','VisionTransformer'],vit)
    definitions('timesformer/datasets/decoder.py',['temporal_sampling','get_start_end_idx'],vit)
    vit['random'] = random
    parsed, filename = tree('timesformer/utils/meters.py')
    meter = next(n for n in parsed.body if isinstance(n,ast.ClassDef) and n.name=='TestMeter')
    update = next(n for n in meter.body if isinstance(n,ast.FunctionDef) and n.name=='update_stats')
    exec(compile_nodes([update],filename,'TestMeter.update_stats'),vit)
    parsed, filename = tree('timesformer/models/helpers.py')
    nodes = sorted([n for n in ast.walk(parsed) if isinstance(n,ast.If) and n.lineno in (170,180)],key=lambda n:n.lineno)
    if len(nodes)!=2: raise ValueError('Resize source locations changed')
    vit['resize_statements'] = compile_nodes(nodes,filename,'load_pretrained.resize_only')
    parsed, filename = tree('tools/train_net.py')
    branch = next(n for n in ast.walk(parsed) if isinstance(n,ast.If) and n.lineno==102)
    compile_nodes([branch],filename,'train_epoch.update_branch')
    function = ast.parse('def training_update(cur_global_batch_size,cfg,cur_iter,num_iters,model,loss,optimizer):\n    pass').body[0]
    function.body = [branch]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),filename,'exec'),vit)
    call = next(n for n in ast.walk(parsed) if isinstance(n,ast.Call) and n.lineno==159)
    vit['sample_count_expression'] = compile_nodes([call.args[-1]],filename,'train_meter.sample_count_only',mode='eval')
    parsed, filename = tree('tools/test_net.py')
    dump = next(n for n in ast.walk(parsed) if isinstance(n,ast.Expr) and n.lineno==131)
    vit['save_statement'] = compile_nodes([dump],filename,'perform_test.pickle_dump_only')
    return vit


def compare(actual, expected, atol, rtol):
    failures, leaves, max_abs = [], 0, 0.
    def visit(a,e,path):
        nonlocal leaves,max_abs
        if isinstance(e,dict):
            if not isinstance(a,dict) or not set(e)<=set(a):
                failures.append(dict(path=path,reason='missing expected fields')); return
            for key in e: visit(a[key],e[key],path+'.'+key)
        elif isinstance(e,list):
            if not isinstance(a,list) or len(a)!=len(e):
                failures.append(dict(path=path,reason='list shape differs')); return
            for i,(x,y) in enumerate(zip(a,e)): visit(x,y,path+'['+str(i)+']')
        elif isinstance(e,(int,float)) and not isinstance(e,bool):
            leaves+=1
            if not isinstance(a,(int,float)) or isinstance(a,bool) or not math.isfinite(a):
                failures.append(dict(path=path,reason='not finite numeric')); return
            delta=abs(a-e); max_abs=max(max_abs,delta)
            # Integer reference leaves must be numerically exact, including tensor float values.
            if (isinstance(e,int) and a!=e) or (isinstance(e,float) and delta>atol+rtol*abs(e)):
                failures.append(dict(path=path,actual=a,expected=e))
        else:
            leaves+=1
            if type(a) is not type(e) or a!=e: failures.append(dict(path=path,actual=a,expected=e))
    visit(actual,expected,'$')
    return dict(passed=not failures,leaves_compared=leaves,max_absolute_error=max_abs,failures=failures)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    parser.add_argument('--runtime-only', action='store_true',
                        help='Verify every frozen source, wheel and extracted file. Omit historical acquisition API responses.')
    args=parser.parse_args()
    if not __debug__: parser.error('Do not execute with Python optimization')
    out=Path(args.out).resolve()
    if not out.is_relative_to((LAB/'results').resolve()): parser.error('Output must be inside this lab results directory')
    if out.exists(): parser.error('Preserve existing output; choose a new evidence directory')
    out.mkdir(parents=True)
    report=dict(scope='C3 finite original-core CPU contracts, not full training/weights/semantic evaluation',
                started_at=datetime.now(timezone.utc).isoformat(),frozen_files=[],manifests=[],verified_cached_files=[],
                extracted_nodes=[],authored_code=[identity(Path(__file__)),identity(LAB/'timesformer_c3.py')],cases=[],passed=False)
    status=1
    try:
        runtime=load_runtime(report, args.runtime_only)
        from timesformer_c3 import run_case
        inputs=json.loads((LAB/'timesformer-c3-inputs-v1.json').read_text(encoding='utf-8'))
        expected=json.loads((LAB/'timesformer-c3-expected-v1.json').read_text(encoding='utf-8'))
        if inputs['actual_results'] is not None or expected['actual_results'] is not None:
            raise ValueError('Frozen materials must not contain actual outputs')
        results=[]
        for case in inputs['cases']:
            result=dict(id=case['id'],input=case)
            try:
                actual=run_case(case,runtime)
                result.update(actual=actual,comparison=compare(actual,expected['cases'][case['id']],expected['atol'],expected['rtol']))
                result['passed']=result['comparison']['passed']
            except Exception as error:
                result.update(passed=False,exception=type(error).__name__,message=str(error),traceback=traceback.format_exc())
            path=out/(case['id']+'.json')
            save(path,result)
            results.append(result)
            report['cases'].append(dict(id=case['id'],passed=result['passed'],file=identity(path)))
            print(json.dumps(dict(id=case['id'],passed=result['passed']),ensure_ascii=False),flush=True)
        save(out/'results.json',results)
        report['results']=identity(out/'results.json')
        report['passed']=all(r['passed'] for r in results) and len(results)==13
        report['leaves_compared']=sum(r.get('comparison',{}).get('leaves_compared',0) for r in results)
        report['unexpected_failures']=[r['id'] for r in results if not r['passed']]
        for name,sha in FROZEN.items(): verify(LAB/name,sha)
        report['frozen_unchanged_after_run']=True
        status=0 if report['passed'] else 1
    except Exception as error:
        report.update(fatal_exception=type(error).__name__,fatal_message=str(error),traceback=traceback.format_exc())
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        report['exit_code']=status
        save(out/'report.json',report)
        print(json.dumps(dict(passed=report['passed'],exit_code=status,report=identity(out/'report.json')),ensure_ascii=False),flush=True)
    return status


if __name__=='__main__': raise SystemExit(main())
