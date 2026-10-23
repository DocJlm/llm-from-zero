"""Load frozen, reviewed source for bounded diagnostics; never mutate upstream files."""
from pathlib import Path
import ast,hashlib,sys,types
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
OLD=R/'.references/hunyuan-intake-v1/large/repo';NEW=R/'.references/hunyuan-code-v1'
def load_model():
 pkg=types.ModuleType('hunyuan_diagnostic');pkg.__path__=[str(OLD/'models')];sys.modules[pkg.__name__]=pkg
 from hunyuan_diagnostic.configuration_hunyuan import HunYuanConfig
 from hunyuan_diagnostic import modeling_hunyuan as module
 p=NEW/'transformers-v4.41.2/cache_utils.py';s=p.read_text(encoding='utf8');prefix=s[:s.index('class SinkCache(')]
 legacy=types.ModuleType('transformers.hunyuan145_legacy_cache');legacy.__package__='transformers';sys.modules[legacy.__name__]=legacy
 exec(compile(prefix,str(p)+'#Cache+DynamicCache', 'exec'),legacy.__dict__)
 module.Cache=legacy.Cache;module.DynamicCache=legacy.DynamicCache
 return HunYuanConfig,module,{'change':'Bind reviewed v4.41.2 Cache/DynamicCache classes intoHunyuan module globals; current4.57.3 base utilities remain','hunyuan_source_changed':False,'cache_source_path':p.relative_to(R).as_posix(),'cache_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'executed_cache_lines':[1,188],'pinned_full_environment_reproduced':False}
def config(cls,implementation='eager',**kwargs):
 options=dict(vocab_size=64,hidden_size=32,intermediate_size=64,num_hidden_layers=4,num_attention_heads=4,num_key_value_heads=2,max_position_embeddings=32,num_experts=4,moe_topk=1,use_mixed_mlp_moe=True,use_cla=True,cla_share_factor=2,use_qk_norm=True,attn_implementation=implementation,attention_dropout=0.)
 options.update(kwargs);return cls(**options)
def load_tokenizer(reorder=False):
 p=OLD/'models/tokenization_hy.py';s=p.read_text(encoding='utf8')
 if reorder:
  assert s.count('        super().__init__(**kwargs)')==1 and s.count('        self.tokenizer = enc')==2
  s=s.replace('        super().__init__(**kwargs)\n','',1).replace('        self.tokenizer = enc\n','        self.tokenizer = enc\n        super().__init__(**kwargs)\n',1)
 module=types.ModuleType('hunyuan145_tokenizer_reordered' if reorder else 'hunyuan145_tokenizer_original');sys.modules[module.__name__]=module;exec(compile(s,str(p)+('#init-order-compat' if reorder else ''),'exec'),module.__dict__);return module
def dataset_classes():
 p=OLD/'train/train.py';s=p.read_text(encoding='utf8');tree=ast.parse(s);wanted={'SFTDataset','DataCollatorForSupervisedDataset'}
 selected=ast.Module(body=[node for node in tree.body if isinstance(node,ast.ClassDef) and node.name in wanted],type_ignores=[]);assert len(selected.body)==2
 import torch,transformers,json,logging
 from dataclasses import dataclass
 ns=dict(torch=torch,transformers=transformers,json=json,logging=logging,Dataset=torch.utils.data.Dataset,dataclass=dataclass,IGNORE_INDEX=-100)
 exec(compile(selected,str(p)+'#selected-data-classes','exec'),ns)
 return ns
