from acquire import R,D,C,batch,save
import json
models=[f'Hunyuan-{size}-{kind}' for size in ['0.5B','1.8B','4B','7B'] for kind in ['Pretrain','Instruct']]+['Hunyuan-A13B-Pretrain'];models=[m for m in models if not (C/f'hf/{m}/metadata.json').exists()]
rows=batch([(f'hf/{m}/metadata.json',f'https://huggingface.co/api/models/tencent/{m}') for m in models]);save('acquisition-extra-hf-meta.json',rows);targets=[];index=[]
for m,row in zip(models,rows):
 if row.get('status')!=200:continue
 meta=json.loads((C/f'hf/{m}/metadata.json').read_bytes());h=meta['sha'];names={x['rfilename'] for x in meta['siblings']};selected=[n for n in ['config.json','generation_config.json','tokenizer_config.json','README.md'] if n in names];index.append({'id':meta['id'],'revision':h,'files':selected,'other_sibling_names':sorted(names-set(selected))});targets.extend((f'hf/{m}/{n}',f'https://huggingface.co/{meta["id"]}/resolve/{h}/{n}') for n in selected)
save('extra-hf-model-index.json',index);save('acquisition-extra-hf-config.json',batch(targets))
save('acquisition-small-repo-check.json',batch([(f'public-repo-check/{name}.json',f'https://api.github.com/repos/Tencent-Hunyuan/{name}') for name in ['Hunyuan-0.5B','Hunyuan-1.8B','Hunyuan-4B']]))
