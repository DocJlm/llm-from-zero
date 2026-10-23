from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=R/'labs/144-proof-population/neural';sys.path.insert(0,str(N))
from runtime import read,write,new_output
from public_data import load_public
from online_roles import NeuralRoles
from online_engine import run,validate_checkpoint
from online_common import save_checkpoint
problems,metadata,identity=load_public(N.parent/'data-v2');config=read(N/'configs/online-small.json')
provider=NeuralRoles({'G':R/'tmp/proof144-neural-v2/g3/checkpoint.pt','V':R/'tmp/proof144-neural-v2/v3/checkpoint.pt','F':R/'tmp/proof144-neural-v2/f3/checkpoint.pt','PATCH':R/'tmp/proof144-online-v2/patch3/checkpoint.pt','RANK':R/'tmp/proof144-online-v2/rank3/checkpoint.pt'},identity);records=[]
for split in ['test','unseen']:
 chosen=[];families=[]
 for p,m in zip(problems,metadata):
  if m['split']==split and m['family'] not in families:families.append(m['family']);chosen.append(p)
 cp=run(chosen,identity,config,provider);validate_checkpoint(cp,chosen,identity,config,provider.metadata);out=new_output(N/('online-family-'+split+'-v2'));save_checkpoint(out/'checkpoint.json',cp['payload']);s=cp['payload'];record={'split':split,'families':families,'problem_ids':[p['id'] for p in chosen],'candidates':sum(len(t['archive']) for t in s['tasks']),'requests':len(s['requests']),'spent_tokens':s['spent_tokens'],'scope':'One representative per family,16-token diagnostic; not a complete test-set or quality evaluation'};write(out/'results.json',record);records.append(record)
write(D/'family-cases.json',{'passed':True,'records':records});print(records)
