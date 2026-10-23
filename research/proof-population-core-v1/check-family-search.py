from pathlib import Path
import sys,json,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population';sys.path.insert(0,str(L))
from common import new_output,write
from public_data import load_public
from search_engine import DEFAULT,run,validate_checkpoint
p,m,identity=load_public(L/'data-v2');records=[]
for split in ['test','unseen']:
 chosen=[];families=[]
 for task,meta in zip(p,m):
  if meta['split']==split and meta['family'] not in families:chosen.append(task);families.append(meta['family'])
 config=copy.deepcopy(DEFAULT);config['token_budget']=5000000
 state=run(chosen,identity,config);validate_checkpoint(state,chosen,identity,config);out=new_output(L/('search-family-'+split+'-v1'));write(out/'checkpoint.json',state)
 records.append({'split':split,'families':families,'problem_ids':[x['id'] for x in chosen],'calls':len(state['payload']['requests']),'candidates':sum(len(t['archive']) for t in state['payload']['problems']),'finished':state['payload']['phase']=='finished'})
assert records[0]['families']==list(range(8)) and records[1]['families']==[8,9]
write(D/'family-search.json',{'passed':True,'records':records,'scope':'One representative per family; test andunseen separate; not entiretest evaluation'});print(json.dumps(records))
