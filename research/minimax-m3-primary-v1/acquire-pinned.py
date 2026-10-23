from acquire import batch,C,D
import json
targets=[];pins=[]
for folder,repo in [('m3','MiniMax-M3'),('m3-mxfp8','MiniMax-M3-MXFP8')]:
 meta=json.loads((C/folder/'hf-meta.json').read_bytes());sha=meta['sha'];files={x['rfilename'] for x in meta['siblings']};pins.append({'kind':'HF','folder':folder,'repo':'MiniMaxAI/'+repo,'sha':sha,'lastModified':meta.get('lastModified')})
 selected=['README.md','LICENSE','config.json','generation_config.json','chat_template.jinja','configuration_minimax_m3_vl.py','preprocessor_config.json','processing_minimax.py','image_processor.py','video_processor.py','tokenizer_config.json','special_tokens_map.json','model.safetensors.index.json','.eval_results/lhtb.yaml','.eval_results/minimax-m3.yaml']
 for rel in selected:
  if rel in files:targets.append((folder+'/hf/'+rel,'https://huggingface.co/MiniMaxAI/'+repo+'/resolve/'+sha+'/'+rel))
for folder,repo in [('m3','MiniMax-M3'),('msa','MSA')]:
 meta=json.loads((C/folder/'github-head.json').read_bytes());sha=meta['sha'];pins.append({'kind':'GitHub','folder':folder,'repo':'MiniMax-AI/'+repo,'sha':sha,'date':meta['commit']['committer']['date']})
 targets.extend([(folder+'/github-tree.json','https://api.github.com/repos/MiniMax-AI/'+repo+'/git/trees/'+sha+'?recursive=1'),(folder+'/github/README.md','https://raw.githubusercontent.com/MiniMax-AI/'+repo+'/'+sha+'/README.md')])
targets.append(('m31/hf-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-M3.1-Flash'))
(D/'pins.json').write_text(json.dumps(pins,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
batch(targets,'pinned-acquisition')
