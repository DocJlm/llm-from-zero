"""Trusted identity and serialization helpers; never import saved source snapshots."""
from pathlib import Path
import hashlib, json, platform, sys
from mechanisms import encode

HERE=Path(__file__).resolve().parent
SOURCE_NAMES=('mechanisms.py','oracle.py','checks.py','storage.py','run.py')
APPROVED_FIXTURE_SHA256='96484b2122d0b8d430dacc84f98dbc7943cc3bd2e92fb086a965ac6e863be4d6'
ROLES={'input_kind':'hand_authored','execution_mode':'exact_standard_library',
       'outcome_semantics':'finite_fixture_selection_not_model_accuracy','model_runs':0,'random_samples':0}

def digest(b): return hashlib.sha256(b).hexdigest()
def source_manifest(directory):
    return {name:{'sha256':digest((directory/name).read_bytes()),'bytes':(directory/name).stat().st_size} for name in SOURCE_NAMES}
def identity():
    fixture=(HERE/'fixture.json').read_bytes()
    if digest(fixture)!=APPROVED_FIXTURE_SHA256:raise ValueError('current fixture differs from approved design')
    return {'schema':'lab64-run-v1','mechanism_version':'finite-selection-v1',**ROLES,
            'fixture':{'sha256':digest(fixture),'bytes':len(fixture)},'sources':source_manifest(HERE),
            'software':{'python':platform.python_version(),'implementation':platform.python_implementation()},
            'sampling_domain':'uniform index subsets without replacement; invalid slots retained',
            'k':[1,3,5,6],'methods':['plurality','max_outcome','weighted_outcome_sum','step_product']}
def dump_new(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as h:
        json.dump(encode(data),h,ensure_ascii=False,indent=2,allow_nan=False);h.write('\n')
def dump_progress(path,data):
    temp=path.with_name(path.name+'.tmp')
    with temp.open('w',encoding='utf-8',newline='\n') as h:
        json.dump(encode(data),h,ensure_ascii=False,indent=2,allow_nan=False);h.write('\n')
    temp.replace(path)
def read_json(path): return json.loads(path.read_text(encoding='utf-8'))
