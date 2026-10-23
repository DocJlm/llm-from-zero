from acquire import R,D,C,batch,save
from pathlib import Path
import json,re,urllib.parse
primary=json.loads((D/'acquisition-primary.json').read_bytes());revisions=primary['repositories'];inventory=json.loads((D/'repository-inventory.json').read_bytes())
selection={
'Tencent-Hunyuan-7B-0124':['LICENSE.txt','Notice.txt','inference/openapi.sh','inference/run_serve.sh','train/train.py','train/train.sh','train/requirements.txt','train/ds_zero2_no_offload.json','train/ds_zero3_no_offload.json','train/ds_zero3_offload.json','train/ds_zero3_offload_no_auto.json'],
'Hunyuan-7B':['LICENSE.txt','Notice.txt','requirements.txt','finetune/README_CN.md','finetune/finetune.py','finetune/finetune.sh','train/README_CN.md','train/llama_factory_support/example_configs/hunyuan_full.yaml','inference/run_server.sh'],
'Hunyuan-A13B':['LICENSE','Notice.txt','requirements.txt','models/config.json','models/generation_config.json','models/configuration_hunyuan.py','models/modeling_hunyuan.py','models/tokenization_hy.py','models/tokenizer_config.json','train/README_CN.md','train/train.py','train/train.sh','train/llama_factory_support/hunyuan_a13b_full_sft.yaml','agent/hunyuan_tool_parser.py','agent/README.md','inference/run_server.sh']}
targets=[]
for repo,names in selection.items():
 known={r['path'] for r in inventory[repo] if r['type']=='blob'};assert set(names)<=known
 targets.extend((f'{repo}/{name}',f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{revisions[repo]}/{urllib.parse.quote(name,safe="/")}') for name in names)
rows=batch(targets);save('acquisition-detail.json',rows)
models=sorted(set(m for p in C.glob('*/README*.md') for m in re.findall(r'tencent/(Hunyuan-[A-Za-z0-9._-]+)',p.read_text(encoding='utf8')) if not any(x in m for x in ['FP8','GPTQ','INT','Int','GGUF'])))
save('model-ids-from-readmes.json',models);rows=batch([(f'hf/{m}/metadata.json','https://huggingface.co/api/models/tencent/'+m) for m in models]);save('acquisition-hf-meta.json',rows)
targets=[];model_index=[]
for m,row in zip(models,rows):
 if row.get('status')!=200:continue
 meta=json.loads((C/f'hf/{m}/metadata.json').read_bytes());h=meta['sha'];names={r['rfilename'] for r in meta['siblings']};selected=[n for n in ['config.json','generation_config.json','tokenizer_config.json','README.md'] if n in names];model_index.append({'id':meta['id'],'revision':h,'files':selected,'other_sibling_names':sorted(names-set(selected))})
 targets.extend((f'hf/{m}/{name}',f'https://huggingface.co/{meta["id"]}/resolve/{h}/{name}') for name in selected)
save('hf-model-index.json',model_index);rows=batch(targets);save('acquisition-hf-config.json',rows);print({'models':models,'config_files':len(rows),'weights_downloaded':False})
