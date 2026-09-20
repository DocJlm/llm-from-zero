"""Verify saved numerical results with standard-library scalar arithmetic only."""
import argparse
import hashlib
import json
from pathlib import Path
from oracle import scalar_run, values_from_fixture, max_difference, scalar_objective, finite_differences

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    data = json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def verify(directory):
    f, r, c = (read(directory/name) for name in ('fixture.json','report.json','checkpoint.json'))
    artifact_hashes = read(directory/'sha256.json')
    if set(artifact_hashes) != {'fixture.json','report.json','checkpoint.json'}:
        raise ValueError('artifact inventory incomplete')
    for name, expected in artifact_hashes.items():
        if name not in {'fixture.json','report.json','checkpoint.json'} or sha(directory/name)!=expected:
            raise ValueError('artifact hash mismatch')
    if sha(directory/'fixture.json') != sha(HERE/'fixture.json') or sha(directory/'fixture.json') != r['fixture_file_sha256']:
        raise ValueError('fixture identity differs from fixed lab input')
    for name, expected in r['source_sha256'].items():
        if Path(name).name != name or sha(HERE/name) != expected:
            raise ValueError('source identity mismatch')
    if set(r['source_sha256']) != {p.name for p in HERE.glob('*.py')}:
        raise ValueError('source inventory incomplete')
    if set(c) != {'identity','metadata','state','autograd_graph_preserved','payload_sha256'}:
        raise ValueError('checkpoint fields mismatch')
    if c['payload_sha256'] != digest({k:v for k,v in c.items() if k!='payload_sha256'}):
        raise ValueError('checkpoint digest mismatch')
    inputs = {k:f[k] for k in ('X','a','B','C','doc','valid','initial_state','initial_doc')}
    expected_identity = {
        'schema':1, 'core_version':'lab51-ssd-direct-products-v1',
        'fixture_sha256':digest(f), 'input_sha256':digest(inputs),
        'parameter_sha256':digest(f['parameters']), 'dtype':'float64', 'shape':f['shape'],
        'source_sha256':{name:sha(HERE/name) for name in ('mechanisms.py','state_io.py')},
    }
    # Exact canonical comparison checks the complete field inventory and distinguishes
    # JSON true from 1. A checksum by itself says nothing about supported semantics.
    if digest(c['identity']) != digest(expected_identity) or c['autograd_graph_preserved'] is not False:
        raise ValueError('checkpoint context identity mismatch')
    raw = values_from_fixture(f)
    y, final = scalar_run(raw,f['doc'],f['valid'],f['initial_doc'])
    _, middle = scalar_run(raw,f['doc'],f['valid'],f['initial_doc'],end=f['checkpoint_cursor'])
    middle_meta = {k:middle[k] for k in ('current_doc','seen_docs','counts','cursor')}
    if digest(c['metadata']) != digest(middle_meta) or max_difference(c['state'],middle['state']) > 1e-12:
        raise ValueError('saved checkpoint is not the independently recomputed prefix state')
    max_error = 0.0
    if set(r['details']['runs']) != {'run_recurrent','run_dense','run_chunked'}:
        raise ValueError('three implementation results are required')
    for data in r['details']['runs'].values():
        errors = [max_difference(y,data['output']),max_difference(final['state'],data['final_state']),
                  abs(scalar_objective(y,f['valid'])-data['objective'])]
        max_error = max(max_error,*errors)
        if max(errors)>1e-10:
            raise ValueError('saved output/state/objective is wrong')
    fd = finite_differences(raw,f['doc'],f['valid'],f['initial_doc'],f['finite_difference_h'])
    grad_error = max(max_difference(fd[k],r['details']['gradients'][k]) for k in fd)
    if grad_error>2e-8:
        raise ValueError('saved gradients fail independent scalar differences')
    if not r['all_passed'] or r['check_count']!=len(r['checks']) or not all(z['passed'] for z in r['checks']):
        raise ValueError('saved check status inconsistent')
    return {'verified':True,'check_count':r['check_count'],'scalar_max_output_state_error':max_error,
            'scalar_max_gradient_error':grad_error,'torch_or_mechanisms_imported':False}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.directory.resolve()),ensure_ascii=False,indent=2))
