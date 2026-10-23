from acquire import *
verl='220e9039902c6db56860e2afd659803dc34ec005';vllm='1a1540480dd202a14067cac3eb5c2449f6fd38ef';hy='b20268970234437e73665fdce202e574eda598f5'
targets=[('verl/tree.json',f'https://api.github.com/repos/verl-project/verl/git/trees/{verl}?recursive=1')]
for f in ['LICENSE','examples/grpo_trainer/run_hy_v3_megatron.sh','verl/trainer/ppo/core_algos.py','verl/trainer/ppo/ray_trainer.py','verl/workers/actor/megatron_actor.py']:
 targets.append(('verl/'+f,f'https://raw.githubusercontent.com/verl-project/verl/{verl}/{f}'))
available={x['path'] for x in json.loads((R/'.references/hunyuan-hy3-code-v1/vllm/tree.json').read_bytes())['tree']}
for f in ['vllm/renderers/chat_utils.py','vllm/entrypoints/chat_utils.py','vllm/v1/sample/rejection_sampler.py','vllm/v1/worker/gpu/sample/rejection_sampler.py','vllm/entrypoints/openai/chat_completion/serving.py']:
 if f in available:targets.append(('vllm/'+f,f'https://raw.githubusercontent.com/vllm-project/vllm/{vllm}/{f}'))
 else:print('NOT IN PINNED TREE',f)
for f in ['finetune/llama_factory_support/train_hy_v3.py','finetune/tools/convert_ckpt_to_outer.py','finetune/tools/check_converted.py']:
 targets.append(('Hy3/'+f,f'https://raw.githubusercontent.com/Tencent-Hunyuan/Hy3/{hy}/{f}'))
put('acquisition-v1.json',{'identities':{'verl':verl,'vllm':vllm,'Hy3':hy},'sources':batch(targets)})
tree=json.loads((C/'verl/tree.json').read_bytes());assert not tree.get('truncated')
print('SELECTED VERL PATHS',[x['path'] for x in tree['tree'] if any(k in x['path'] for k in ['megatron_actor','megatron_workers','actor.yaml','actor.py','policy_loss','grpo']) and x['type']=='blob'])
