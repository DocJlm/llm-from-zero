"""Independent semantic reconstruction plus frozen artifact/source identity."""
from pathlib import Path
import argparse,hashlib,json
import oracle

ROOT=Path(__file__).resolve().parent
NAMES=['worlds.jsonl','prompts.jsonl','candidates.jsonl','groups.jsonl','metrics.json','mechanisms.json','split-manifest.json']
SOURCES=['README.md','DESIGN.md','SOURCES.md','LICENSE.md','config.json','common.py','corpus.py','candidates.py',
         'metrics.py','mechanisms.py','oracle.py','verify_saved.py','run.py','test_contracts.py']
def record(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def pairs(items):
    obj={}
    for k,v in items:
        if k in obj:raise ValueError('duplicate_json_key')
        obj[k]=v
    return obj
def load_bytes(b):
    obj=json.loads(b,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError('nonfinite_json')))
    if oracle.canonical(obj)!=b:raise ValueError('noncanonical_json')
    return obj
def load(p):return load_bytes(p.read_bytes())
def rows(p):return [load_bytes(line+b'\n') for line in p.read_bytes().splitlines()]

def verify(output,allow_unsealed=False):
    if not __debug__:raise SystemExit('optimized_python_not_supported')
    output=Path(output).resolve();manifest=load(output/'file-manifest.json')
    oracle.same(sorted(manifest),sorted(['version','files','sources','identity_anchor','execution','scope']))
    oracle.same(manifest['version'],'operation-order-v1')
    oracle.same(sorted(p.name for p in output.iterdir()),sorted(NAMES+['file-manifest.json']))
    oracle.same(manifest['files'],{n:record(output/n) for n in NAMES})
    oracle.same(manifest['sources'],{n:record(ROOT/n) for n in SOURCES})
    expected=ROOT/'expected.json'
    identity=False
    if not allow_unsealed:
        if not expected.exists():raise ValueError('missing_identity_anchor')
        anchor=load(expected);oracle.same(anchor['version'],'operation-order-v1')
        oracle.same(sorted(anchor),['files','sources','version'])
        oracle.same(anchor['files'],manifest['files']);oracle.same(anchor['sources'],manifest['sources'])
        oracle.same(manifest['identity_anchor'],record(expected));identity=True
    oracle.same(manifest['execution'],dict(engine='Python standard library',policy_samples=0,constructed_candidates=24576,
        full_models=0,training_steps=0,GPU_calls=0,network_requests=0))
    oracle.same(manifest['scope'],'CPU task/verifier and scalar mechanism evidence only; B/C/D are designs.')
    actual_worlds=rows(output/'worlds.jsonl');worlds,universe=oracle.expected_worlds();oracle.same(actual_worlds,worlds)
    prompts,candidates,groups=oracle.expected_records(worlds)
    for name,expected_rows in [('prompts',prompts),('candidates',candidates),('groups',groups)]:oracle.same(rows(output/(name+'.jsonl')),expected_rows)
    oracle.same(load(output/'metrics.json'),oracle.expected_metrics(worlds,candidates,groups))
    details=oracle.verify_mechanisms(load(output/'mechanisms.json'),candidates,groups)
    oracle.same(load(output/'split-manifest.json'),dict(universe_worlds=universe,eligible_configurations=866,selected_configurations=256,targets_per_configuration=4,
        configuration_split_counts={'train':192,'dev':32,'test':32},selected_worlds=1024,selection_salt='lab163-v1|271828|',
        selection='Sort configurations with at least four reachable targets by salted base SHA256; take 256, then four targets by salted world SHA256.',
        world_split_counts={'train':768,'dev':128,'test':128},prompt_split_counts={'train':1536,'dev':256,'test':256},
        held_together='All selected targets, locales, candidates and groups of one start/add/subtract configuration.',random_sampling=False,
        training_eligible_prompts=1536,training_implemented=False))
    return dict(semantic_passed=True,identity_verified=identity,worlds=1024,prompts=2048,candidates=24576,groups=8192,
        candidate_metric_rows=48,group_metric_rows=16,**details)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('output');parser.add_argument('--allow-unsealed',action='store_true',help='Development only: skip frozen identity, still reconstruct all semantics.')
    args=parser.parse_args();print(json.dumps(verify(args.output,args.allow_unsealed),ensure_ascii=False))
