"""Recheck only C207 after an exception-type prediction error; preserve first evidence."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import ast
import hashlib
import json
import math
import sys
import traceback
import types
import torch

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent


def identity(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output.resolve()
    if out.exists(): parser.error('Refuse to overwrite evidence')
    out.mkdir(parents=True)
    result=dict(id='C207',kind='expected_boundary_exception',passed=False,model_feature_success=False,
                inputs=[identity(HERE/p) for p in ['C2_BOUNDARY_RECHECK_V1.md','c2_cog_boundary_recheck.py','results/c2-cog-first-v1/report.json']],
                started_at=datetime.now(timezone.utc).isoformat(),runtime=dict(python=sys.version,torch=torch.__version__),
                decoder_calls=0,failure=None)
    try:
        assert torch.__version__=='2.9.1+cpu'
        man=json.loads((ROOT/'research/manifests/multimodal-video-generation-cog-support-v1.json').read_bytes())
        row=next(r for r in man['files'] if r['source_path']=='sat/diffusion_video.py')
        path=ROOT/row['path']; assert all(identity(path)[k]==row[k] for k in ['path','bytes','sha256'])
        source=path.read_text(encoding='utf8'); tree=ast.parse(source)
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SATVideoDiffusionEngine')
        node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='decode_first_stage')
        env=dict(torch=torch,math=math,default=lambda v,d:d if v is None else v)
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
        result['source']=row; result['source_commit']=man['commit']
        result['node']=dict(start=node.lineno,end=node.end_lineno,sha256=hashlib.sha256(ast.get_source_segment(source,node).encode()).hexdigest())
        def reject_decode(*args,**kwargs):
            result['decoder_calls']+=1; raise AssertionError('Decoder must not be reached')
        engine=types.SimpleNamespace(scale_factor=.7,en_and_decode_n_samples_a_time=None,
                                     first_stage_model=types.SimpleNamespace(decode=reject_decode))
        try:env['decode_first_stage'](engine,torch.zeros(1,1,1,1,1,dtype=torch.float64))
        except ValueError as exc:
            assert 'non-empty' in str(exc) and result['decoder_calls']==0
            result.update(passed=True,exception=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        else:raise AssertionError('Expected ValueError')
    except Exception:result['failure']=traceback.format_exc()
    finally:
        result['completed_at']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    if not result['passed']:raise SystemExit(1)


if __name__=='__main__':main()
