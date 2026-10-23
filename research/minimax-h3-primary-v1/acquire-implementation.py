from acquire import batch,C,D
import json
pins=json.loads((D/'pins-with-code.json').read_bytes());sha=pins['diffusers_v040']['sha'];hsha=pins['h3']['sha'];gsha=pins['h3_github']['sha']
names=['LICENSE','docs/source/en/api/pipelines/minimax_h3.md','src/diffusers/models/transformers/transformer_minimax_h3.py','src/diffusers/modular_pipelines/minimax_h3/before_denoise.py','src/diffusers/modular_pipelines/minimax_h3/before_encoder.py','src/diffusers/modular_pipelines/minimax_h3/encoders.py','src/diffusers/modular_pipelines/minimax_h3/decoders.py','src/diffusers/modular_pipelines/minimax_h3/denoise.py','src/diffusers/schedulers/scheduling_minimax_h3.py']
targets=[('diffusers/'+n,f'https://raw.githubusercontent.com/huggingface/diffusers/{sha}/{n}') for n in names]
targets+=[('h3/hf/'+n,f'https://huggingface.co/MiniMaxAI/MiniMax-H3/resolve/{hsha}/{n}') for n in ['assets/overview.png','assets/full-arch.png']]
targets+=[('h3/github/README.md',f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-H3/{gsha}/README.md')]
batch(targets,'implementation-acquisition')
