from acquire import *
meta=json.loads((D/'acquisition-inventory.json').read_bytes());targets=[]
paths={'transformers':['LICENSE','src/transformers/models/hy_v3/__init__.py','src/transformers/models/hy_v3/configuration_hy_v3.py','src/transformers/models/hy_v3/modeling_hy_v3.py','src/transformers/models/hy_v3/modular_hy_v3.py','tests/models/hy_v3/test_modeling_hy_v3.py','docs/source/en/model_doc/hy_v3.md','src/transformers/cache_utils.py','src/transformers/masking_utils.py','src/transformers/tokenization_utils_base.py','src/transformers/utils/chat_template_utils.py'],
'vllm':['LICENSE','vllm/model_executor/models/hy_v3.py','vllm/model_executor/models/hy_v3_mtp.py','vllm/reasoning/hy_v3_reasoning_parser.py','vllm/tool_parsers/hy_v3_tool_parser.py','tests/reasoning/test_hy_v3_reasoning_parser.py','tests/tool_parsers/test_hy_v3_tool_parser.py','vllm/config/speculative.py','vllm/v1/spec_decode/eagle.py','vllm/v1/spec_decode/mtp.py']}
for n,files in paths.items():
 entry=meta['repositories'][n];available={x['path'] for x in json.loads((C/n/'tree.json').read_bytes())['tree']}
 for f in files:
  if f in available:targets.append((n+'/'+f,'https://raw.githubusercontent.com/'+entry['repo']+'/'+entry['revision']+'/'+f))
  else:print('NOT IN TREE',n,f)
 print('RELATED',n,[f for f in sorted(available) if n=='vllm' and ('spec_decode' in f and ('mtp' in f or 'eagle' in f) or 'hy_v3' in f)])
hy='b20268970234437e73665fdce202e574eda598f5'
for f in ['finetune/deepspeed_support/train.py','finetune/deepspeed_support/train.sh','finetune/llama_factory_support/hy_v3_patches.py','finetune/llama_factory_support/hy_v3_template.py','finetune/ms_swift_support/hy_v3_swift_patches.py']:
 targets.append(('Hy3/'+f,f'https://raw.githubusercontent.com/Tencent-Hunyuan/Hy3/{hy}/{f}'))
put('acquisition-code.json',batch(targets))
