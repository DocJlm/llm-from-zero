from acquire import R,D,C,batch,save
import json
names=['Hunyuan-7B-Instruct-0124','Hunyuan-7B-Pretrain-0124'];targets=[];selection=[]
for name in names:
 rows=json.loads((C/f'hf/{name}/history.json').read_bytes());jan=[r for r in rows if r['date'].startswith('2025-01-24')];assert jan;chosen=max(jan,key=lambda x:x['date']);selection.append({'id':'tencent/'+name,'revision':chosen['id'],'date':chosen['date'],'selection':'Latest listed commit on official release date2025-01-24','history_entries':len(rows)})
 for file in ['config.json','generation_config.json','tokenizer_config.json','configuration_hunyuan.py','modeling_hunyuan.py','tokenization_hy.py']:
  targets.append((f'hf-historical/{name}/{file}',f'https://huggingface.co/tencent/{name}/resolve/{chosen["id"]}/{file}'))
 for label,rev in [('release',chosen['id']),('current',rows[0]['id'])]:targets.append((f'hf-historical/{name}/{label}-tree.json',f'https://huggingface.co/api/models/tencent/{name}/tree/{rev}?recursive=true&expand=true'))
save('historical-selection.json',selection);save('acquisition-historical.json',batch(targets))
