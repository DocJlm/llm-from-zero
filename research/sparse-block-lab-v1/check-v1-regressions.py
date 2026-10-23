from pathlib import Path
import copy,importlib.util,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks';sys.path.insert(0,str(L))
def mod(label,path):
    spec=importlib.util.spec_from_file_location(label,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
oldr=mod('reference_v1',D/'source-v1/reference.py');newr=mod('reference_v2',L/'reference.py')
oldw=mod('worlds_v1',D/'source-v1/worlds.py');neww=mod('worlds_v2',L/'worlds.py')
e=json.loads((L/'reference-v2/csr-example.json').read_bytes())['state'];e['row_keys'][0][0]=False
r=json.loads((L/'data-v1/train-requests.jsonl').read_text(encoding='utf8').splitlines()[0]);r['world_sha256']='not-a-sha'
rows=[]
for name,old,new,x in [('bool_CSR_row',oldr.from_csr,newr.from_csr,e),('malformed_world_digest',oldw.validate_request,neww.validate_request,r)]:
    old(copy.deepcopy(x))
    try:new(copy.deepcopy(x))
    except ValueError:rows.append({'case':name,'v1_accepted':True,'v2_rejected':True})
    else:raise AssertionError(name)
(D/'v1-regression-check.json').write_text(json.dumps({'passed':True,'cases':rows,'valid_data_math_unchanged':'External final-version rerun compares all shipped results bytewise'},indent=2)+'\n',encoding='utf8');print(rows)
