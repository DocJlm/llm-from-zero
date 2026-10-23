from pathlib import Path
import importlib.util,types,sys,json,traceback,importlib.metadata as meta
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-intake-v1/large/repo/models'
pkg=types.ModuleType('hunyuan_pristine');pkg.__path__=[str(C)];sys.modules[pkg.__name__]=pkg
r={'environment':{'python':sys.version,**{n:meta.version(n) for n in ['torch','transformers','tiktoken']}},'phases':[],'weights_downloaded':False,'generation':False}
try:
 from hunyuan_pristine.configuration_hunyuan import HunYuanConfig
 from hunyuan_pristine.modeling_hunyuan import HunYuanForCausalLM
 r['phases'].append({'phase':'import','passed':True})
 import torch
 torch.set_num_threads(1);torch.manual_seed(145)
 c=HunYuanConfig(vocab_size=64,hidden_size=32,intermediate_size=64,num_hidden_layers=4,num_attention_heads=4,num_key_value_heads=2,max_position_embeddings=32,num_experts=4,moe_topk=1,use_mixed_mlp_moe=True,use_cla=True,cla_share_factor=2,use_qk_norm=True,attn_implementation='eager')
 m=HunYuanForCausalLM(c).eval();r['parameters']=sum(p.numel() for p in m.parameters());r['phases'].append({'phase':'construct','passed':True})
 with torch.no_grad():out=m(input_ids=torch.tensor([[3,4,5,6]]),use_cache=False)
 r['phases'].append({'phase':'forward_without_cache','passed':True,'shape':list(out.logits.shape)})
 with torch.no_grad():out=m(input_ids=torch.tensor([[3,4,5,6]]),use_cache=True)
 r['phases'].append({'phase':'forward_with_cache','passed':True})
except Exception as e:r['failure']={'class':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
(D/'pristine-result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(r,ensure_ascii=False,indent=2))
