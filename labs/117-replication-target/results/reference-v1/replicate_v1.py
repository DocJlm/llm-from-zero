"""Execute only the pinned, reviewed upstream Linear on authored CPU fixtures."""
from pathlib import Path
import argparse,hashlib,inspect,itertools,json,platform,sys,time,traceback,types
from oracle_v1 import calculate,text_tree,compare_rows

SOURCE_SHA='ea9fa6bd0930dfbf5af08440f6c71aeab3408cf07d3cca7620c86c45ea730797'
HERE=Path(__file__).resolve().parent

def identity(path):
    raw=Path(path).read_bytes()
    return {'path':str(Path(path).resolve()),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def checked_source(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError('upstream_sha_mismatch_before_execution')
    return raw

def float_rows(rows):
    return [[float(x) for x in row] for row in rows]

def run_case(torch, Linear, fixture, protocol, dtype_name, fan, merge, zero_b):
    dtype=getattr(torch,dtype_name);tolerance=protocol['comparison'][dtype_name]
    exact=calculate(fixture,zero_b=zero_b)
    reference=torch.tensor(float_rows(exact['outputs']),dtype=dtype,device='cpu')
    original_w=torch.tensor(float_rows(fixture['W']),dtype=dtype,device='cpu')
    expected_merged=torch.tensor(float_rows(exact['merged']),dtype=dtype,device='cpu')
    x=torch.tensor(float_rows(fixture['X']),dtype=dtype,device='cpu')
    layer=Linear(3,2,r=2,lora_alpha=3,lora_dropout=0,fan_in_fan_out=fan,merge_weights=merge,bias=True,device='cpu',dtype=dtype)
    with torch.no_grad():
        layer.weight.copy_(original_w.T if fan else original_w)
        layer.bias.copy_(torch.tensor([float(v) for v in fixture['bias']],dtype=dtype,device='cpu'))
        layer.lora_A.copy_(torch.tensor(float_rows(fixture['A']),dtype=dtype,device='cpu'))
        layer.lora_B.copy_(torch.zeros_like(layer.lora_B) if zero_b else torch.tensor(float_rows(fixture['B']),dtype=dtype,device='cpu'))
    states=[]
    with torch.no_grad():
        for operation in protocol['operations']:
            returned='not_called'
            if operation.startswith('eval'):
                value=layer.eval()
                returned='None' if value is None else type(value).__name__
            elif operation.startswith('train'):
                value=layer.train()
                returned='None' if value is None else type(value).__name__
            is_eval=operation.startswith('eval')
            expected_flag=bool(merge and is_eval)
            output=layer(x)
            comparison=compare_rows(output.tolist(),reference.tolist(),**tolerance)
            try:
                torch.testing.assert_close(output,reference,**tolerance)
                torch_close=True;torch_error=None
            except AssertionError as error:
                torch_close=False;torch_error=str(error)
            expected_w=expected_merged if expected_flag else original_w
            logical_weight=layer.weight.T if fan else layer.weight
            weight_comparison=compare_rows(logical_weight.tolist(),expected_w.tolist(),**tolerance)
            flags_ok=layer.merged==expected_flag and layer.training==(not is_eval)
            states.append({'operation':operation,'mode_method_return':returned,'training':layer.training,'merged':layer.merged,
                           'stored_weight_shape':list(layer.weight.shape),'logical_weight':logical_weight.tolist(),
                           'output':output.tolist(),'rounded_reference':reference.tolist(),
                           'output_comparison':comparison,'weight_comparison':weight_comparison,
                           'torch_assert_close_passed':torch_close,'torch_assert_close_error':torch_error,
                           'flags_passed':flags_ok,'passed':comparison['passed'] and weight_comparison['passed'] and torch_close and flags_ok})
    controls=[]
    for variant in ['missing','double']:
        wrong=calculate(fixture,zero_b=zero_b,scale_mode=variant)
        wrong_tensor=torch.tensor(float_rows(wrong['outputs']),dtype=dtype,device='cpu')
        result=compare_rows(states[0]['output'],wrong_tensor.tolist(),**tolerance)
        controls.append({'reference_variant':variant,'origin':'deliberately_wrong_author_reference_not_modified_upstream',
                         'rounded_wrong_reference':wrong_tensor.tolist(),'comparison':result,
                         'sensitive_for_this_fixture':not result['passed']})
    return {'dtype':dtype_name,'fan_in_fan_out':fan,'merge_weights':merge,'zero_b_control':zero_b,
            'exact_reference':text_tree(exact),'requires_grad':{name:param.requires_grad for name,param in layer.named_parameters()},
            'states':states,'sensitivity_controls':controls,'passed':all(state['passed'] for state in states)}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--layers',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--fixture',type=Path,default=HERE/'fixture-v1.json')
    parser.add_argument('--allow-runtime-difference',action='store_true')
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError('output_directory_already_exists')
    source=checked_source(args.layers)
    fixture=json.loads(args.fixture.read_text(encoding='utf-8'))
    protocol=json.loads((HERE/'protocol-v1.json').read_text(encoding='utf-8'))
    calculate(fixture)
    args.output.mkdir(parents=True,exist_ok=False)
    for path in [args.fixture,HERE/'protocol-v1.json',HERE/'oracle_v1.py',Path(__file__)]:
        (args.output/path.name).write_bytes(path.read_bytes())
    start=time.perf_counter()
    try:
        import torch
        same_version=torch.__version__==protocol['runtime']['torch']
        if not same_version and not args.allow_runtime_difference:
            raise RuntimeError('runtime_version_differs; record a deliberate variation with --allow-runtime-difference')
        torch.set_num_threads(1);torch.manual_seed(protocol['runtime']['seed']);torch.use_deterministic_algorithms(True)
        upstream=types.ModuleType('lab117_pinned_loralib_layers');upstream.__file__=str(args.layers.resolve())
        exec(compile(source,str(args.layers.resolve()),'exec'),upstream.__dict__)
        cases=[run_case(torch,upstream.Linear,fixture,protocol,dtype,fan,merge,False)
               for dtype,fan,merge in itertools.product(['float64','float32'],[False,True],[False,True])]
        cases.append(run_case(torch,upstream.Linear,fixture,protocol,'float64',False,True,True))
        sensitivity_ok=all(all(control['sensitive_for_this_fixture']==(not case['zero_b_control']) for control in case['sensitivity_controls']) for case in cases)
        passed=all(case['passed'] for case in cases) and sensitivity_ok
        report={'schema':'lab117.report.v1','execution_status':'completed','passed':passed,
                'scope':protocol['target'],'paper_training_reproduced':False,'benchmark_results':None,
                'runtime':{'python':sys.version,'platform':platform.platform(),'torch':torch.__version__,
                           'cuda_build':torch.version.cuda,'device':'cpu','threads':torch.get_num_threads(),
                           'deterministic_algorithms':torch.are_deterministic_algorithms_enabled(),
                           'matches_declared_torch_version':same_version,'explicit_runtime_variation':args.allow_runtime_difference},
                'sources':{'upstream':identity(args.layers),'fixture':identity(args.fixture),
                           'protocol':identity(HERE/'protocol-v1.json'),'harness':identity(Path(__file__)),'oracle':identity(HERE/'oracle_v1.py'),
                           'installed_module':identity(inspect.getsourcefile(torch.nn.Module)),'installed_comparison':identity(inspect.getsourcefile(torch.testing.assert_close))},
                'cases':cases,'sensitivity_control_contract_passed':sensitivity_ok,'not_claimed':protocol['not_claimed'],
                'process_seconds_not_a_model_benchmark':time.perf_counter()-start}
        (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'passed':passed,'cases':len(cases),'states':sum(len(c['states']) for c in cases),'upstream_linear_executed':True,'paper_training_reproduced':False}))
        return 0 if passed else 2
    except Exception:
        (args.output/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise

if __name__=='__main__':raise SystemExit(main())
