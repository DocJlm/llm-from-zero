from pathlib import Path
import importlib.util,json,urllib.parse
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1'
spec=importlib.util.spec_from_file_location('intake',D/'acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
ids=json.loads((D/'acquisition-intake.json').read_bytes())['identities'];targets=[]
for key,files in {'vision':['assets/demo-multilingual.jpg','assets/demo-recognition.jpg','assets/demo-thinking-with-images.jpg','assets/hunyuan-vision-lmarena.jfif'],'ocr':['README_zh.md','HunyuanOCR_v1.0/README_v1.0.md','HunyuanOCR_v1.0/README_zh_v1.0.md','LICENSE','docs/data_format.md','docs/training.md','docs/inference/inference.md','docs/benchmark.md','docs/llama_cpp.md','train_verl/README_en.md','benchmarks/CHAOS-Bench/README.md','assets/HyOCR_1_5_teaser.png']}.items():
 for name in files:targets.append((key+'/'+name,'https://raw.githubusercontent.com/'+ids[key]['repo']+'/'+ids[key]['sha']+'/'+urllib.parse.quote(name)))
targets += [('papers/ocr10-abs-v2.html','https://arxiv.org/abs/2511.19575v2'),('papers/ocr10-v2.pdf','https://arxiv.org/pdf/2511.19575v2'),('papers/ocr15-abs-v3.html','https://arxiv.org/abs/2607.04884v3'),('papers/ocr15-v3.pdf','https://arxiv.org/pdf/2607.04884v3'),('hf/metadata.json','https://huggingface.co/api/models/tencent/HunyuanOCR'),('hf/tencent-vision-search.json','https://huggingface.co/api/models?author=tencent&search=vision&limit=100'),('ocr/v1-branch-head.json','https://api.github.com/repos/Tencent-Hunyuan/HunyuanOCR/commits/v1.0'),('vision/api-link.html','https://cloud.tencent.com/document/product/1729/104753')]
rows=m.batch(targets);m.save('acquisition-primary.json',{'identities':ids,'sources':rows,'weights_downloaded':False,'upstream_source_executed':False,'scope':'Reading snapshots only; all new downloads initially unread'})
obj=m.read(C/'hf/metadata.json');files={x['rfilename'] for x in obj['siblings']};targets=[]
for name in sorted(files):
 if name in ['README.md','config.json','generation_config.json','preprocessor_config.json','tokenizer_config.json','special_tokens_map.json','chat_template.jinja','LICENSE','v1.0/config.json','v1.0/generation_config.json','v1.0/preprocessor_config.json','v1.0/tokenizer_config.json','v1.0/README.md','dflash/config.json']:
  targets.append(('hf/'+name,'https://huggingface.co/tencent/HunyuanOCR/resolve/'+obj['sha']+'/'+urllib.parse.quote(name)))
rows2=m.batch(targets);m.save('acquisition-hf.json',{'repo':'tencent/HunyuanOCR','sha':obj['sha'],'sources':rows2,'weights_downloaded':False,'tokenizer_json_downloaded':False})
print({'hf_revision':obj['sha'],'primary_sources':len(rows),'hf_source_files':len(rows2)})
