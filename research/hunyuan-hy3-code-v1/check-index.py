from acquire import *
import collections,re
rows=[]
for n in ['Hy3-preview','Hy3-preview-Base','Hy3','Hy3-FP8']:
 p=C/'hf'/n/'model.safetensors.index.json';obj=json.loads(p.read_bytes());weights=obj['weight_map'];layers=collections.Counter();suffixes=collections.Counter();mtp=[]
 for key in weights:
  m=re.match(r'model\.layers\.(\d+)\.(.*)',key)
  if m:
   i,s=m.groups();layers[int(i)]+=1;suffixes[re.sub(r'experts\.\d+','experts.N',s)]+=1
   if int(i)>=80:mtp.append(key)
 assert set(layers)==set(range(81)),(n,layers)
 row={'variant':n,'metadata':obj.get('metadata'),'key_count':len(weights),'shard_count':len(set(weights.values())),'layers':dict(sorted(layers.items())),'mtp_keys':len(mtp),'mtp_non_expert_keys':[k for k in mtp if '.experts.' not in k],'normalized_suffix_counts':dict(suffixes),'shapes_and_dtypes_present':False,'weights_loaded':False}
 rows.append(row)
put('checkpoint-index-v1.json',{'passed':True,'scope':'JSON name-to-shard metadata only; no tensor shapes, dtype values or contents read','variants':rows})
print([{k:r[k] for k in ['variant','key_count','shard_count','mtp_keys','metadata']} for r in rows])
