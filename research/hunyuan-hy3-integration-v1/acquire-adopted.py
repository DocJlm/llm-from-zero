from acquire import *
v='1a1540480dd202a14067cac3eb5c2449f6fd38ef';r='220e9039902c6db56860e2afd659803dc34ec005';targets=[]
for f in ['vllm/renderers/chat_utils/tool_call.py','vllm/renderers/chat_utils/chat_message.py','vllm/renderers/chat_utils/__init__.py','tests/renderers/chat_utils/test_tool_call.py','vllm/v1/worker/gpu/spec_decode/rejection_sampler_utils.py']:
 targets.append(('vllm/'+f,f'https://raw.githubusercontent.com/vllm-project/vllm/{v}/{f}'))
for f in ['verl/workers/config/actor.py','verl/workers/engine_workers.py','verl/workers/engine/megatron/transformer_impl.py','verl/trainer/config/actor/actor.yaml','verl/trainer/config/actor/megatron_actor.yaml','verl/utils/torch_functional.py','verl/trainer/ppo/rollout_corr_helper.py','docs/algo/grpo.md']:
 targets.append(('verl/'+f,f'https://raw.githubusercontent.com/verl-project/verl/{r}/{f}'))
put('acquisition-v2.json',batch(targets))
