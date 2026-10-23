import argparse,math
from pathlib import Path
from common import require,new_dir,read_json,write_json
from reference import topk,resources
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();root=Path(__file__).parent;counts={'moe':732544,'dense-compute':288128,'dense-parameter':730496};models=[]
 for name,expected in counts.items():
  value=resources(read_json(root/'configs'/(name+'.json')));require(value['parameters']==expected,'Parameter formula');models.append({'name':name,**value})
 require(models[0]['FP32_training_parameter_bytes']==11720704 and models[0]['KV_FP32_bytes']==262144,'Default resource formula');routes=0
 for n in range(2,9):
  for k in range(1,n+1):
   for values in [[0.]*n,list(range(n)),list(reversed(range(n))),[(-1)**i*(i+1) for i in range(n)]]:
    ids,weights=topk(values,k);require(len(set(ids))==k and abs(sum(weights)-1)<1e-12 and all(w>0 for w in weights),'Normalized selection');require(all(values[i]>=values[j] for i in ids for j in range(n) if j not in ids),'TopK order');routes+=1
 contracts=read_json(root/'source-contracts.json');require(len(contracts['snapshots'])==14,'Fixed source identities');mapping=[]
 for row in contracts['snapshots']:
  value=2*262144*row['layers']*row['kv_heads']*row['head_dim']*2;require(value==row['KV_BF16_256K_bytes'] and row['q_heads']*row['head_dim']==row['Q_projection_width'],'Source shape arithmetic');mapping.append({'snapshot':row['id'],'KV_bytes':value,'projection_width':row['Q_projection_width']})
 out=new_dir(a.out);r={'passed':True,'routing_cases':routes,'source_identity_cases':14,'resources':models,'source_geometry':mapping,'source_scope':'Regression metadata from the book primary-source audit, not rerunning pretrained models','model_calls':0};write_json(out/'results.json',r);print({'passed':True,'routing_cases':routes,'source_identity_cases':14})
if __name__=='__main__':main()
