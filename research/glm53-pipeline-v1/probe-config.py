from runtime import R,C
from pathlib import Path
import hashlib,json,traceback
import transformers,torch
from transformers import AutoConfig
from transformers.models.glm5_next.configuration_glm5_next import Glm5NextConfig,Glm5NextTextConfig
D=Path(__file__).resolve().parent;records=[]
for name in ['GLM-5.3-Flash','GLM-5.3-Flash-BF16']:
 path=R/'.references/glm53-primary-v1/hf'/name;raw=json.loads((path/'config.json').read_bytes())
 for mode in ['AutoConfig','explicit_config']:
  try:
   cfg=AutoConfig.from_pretrained(path,local_files_only=True) if mode=='AutoConfig' else Glm5NextConfig.from_dict(raw)
   tc=cfg.get_text_config()
   records.append({'name':name,'mode':mode,'passed':True,'class':type(cfg).__name__,
      'text_class':type(tc).__name__,'layer_types':tc.layer_types,'hidden_size':tc.hidden_size,
      'head_dim':tc.head_dim,'qk_nope_head_dim':tc.qk_nope_head_dim,'index_kpool':tc.index_kpool,
      'vision_out_hidden_size':getattr(getattr(cfg,'vision_config',None),'out_hidden_size',None)})
  except Exception as e:
   records.append({'name':name,'mode':mode,'passed':False,'exception':type(e).__name__,'message':str(e)})
   (D/f'{name}-{mode}-traceback.txt').write_text(traceback.format_exc(),encoding='utf-8')
report={'transformers_code_version':transformers.__version__,'module_path':transformers.__file__,
 'torch':torch.__version__,'source_sha':hashlib.sha256((C/'source/src/transformers/models/glm5_next/modeling_glm5_next.py').read_bytes()).hexdigest(),
 'results':records,'model_instantiations':0,'weights_loaded':False}
out=D/'config-load.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
