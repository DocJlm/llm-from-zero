from acquire import batch,C,D
import json
targets=[];m=json.loads((C/'m31/hf-meta.json').read_bytes());sha=m['sha'];files={x['rfilename'] for x in m['siblings']}
for rel in ['README.md','LICENSE','config.json','generation_config.json','chat_template.jinja','configuration_minimax_m3_vl.py','preprocessor_config.json','processing_minimax.py','image_processor.py','video_processor.py','tokenizer_config.json','special_tokens_map.json','model.safetensors.index.json']:
 if rel in files:targets.append(('m31/hf/'+rel,'https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/resolve/'+sha+'/'+rel))
targets.append(('m31/hf-tree.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-M3.1-Flash/tree/'+sha+'?recursive=true&expand=false&limit=1000'))
pins=json.loads((D/'pins.json').read_bytes());pins.append({'kind':'HF','folder':'m31','repo':m['id'],'sha':sha,'lastModified':m.get('lastModified'),'observed_private':m.get('private'),'observed_gated':m.get('gated')})
msa=next(x for x in pins if x['folder']=='msa');tree=json.loads((C/'msa/github-tree.json').read_bytes());available={x['path'] for x in tree['tree']}
for rel in ['LICENSE','NOTICE','pyproject.toml','requirements.txt','python/fmha_sm100/cute/README.md','python/fmha_sm100/sparse_fmha_adapter.py']:
 if rel in available:targets.append(('msa/github/'+rel,'https://raw.githubusercontent.com/MiniMax-AI/MSA/'+msa['sha']+'/'+rel))
(D/'pins-with-m31.json').write_text(json.dumps(pins,ensure_ascii=False,indent=2)+'\n',encoding='utf8');batch(targets,'m31-and-msa-acquisition')
