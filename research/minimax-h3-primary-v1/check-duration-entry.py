"""Execute only the reviewed layout entry with simple state plumbing, never a model."""
from pathlib import Path
import ast,copy,json,logging
from types import SimpleNamespace
import numpy as np
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-h3-primary-v1/diffusers/src/diffusers/modular_pipelines/minimax_h3'
assert not (D/'duration-entry-check.json').exists()
env={'np':np,'torch':torch,'logger':logging.getLogger('h3-layout-check')};nodes=[]
tree=ast.parse((C/'modular_pipeline.py').read_text(encoding='utf8'))
for x in tree.body:
    if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id.startswith('MINIMAX_H3_') for t in x.targets):nodes.append(x)
    if isinstance(x,ast.FunctionDef):nodes.append(x)
    if isinstance(x,ast.ClassDef) and x.name=='MiniMaxH3ModularPipeline':x.bases=[];nodes.append(x)
tree=ast.parse((C/'before_denoise.py').read_text(encoding='utf8'))
for x in tree.body:
    if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id.startswith('_ROPE_') for t in x.targets):nodes.append(x)
    if isinstance(x,ast.FunctionDef) and x.name in ['_spatial_position_grid','_temporal_position_grid','_frame_position_grid']:nodes.append(x)
    if isinstance(x,ast.ClassDef) and x.name=='MiniMaxH3PrepareLayoutStep':
        methods=[m for m in x.body if isinstance(m,ast.FunctionDef) and m.name in ['build_packed_sequence','__call__']]
        layout=ast.ClassDef(name='Layout',bases=[],keywords=[],body=methods,decorator_list=[]);nodes.append(layout)
mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
exec(compile(ast.fix_missing_locations(mod),'<reviewed-layout-entry>','exec'),env)
Components=env['MiniMaxH3ModularPipeline'];Layout=env['Layout'];Layout.get_block_state=lambda self,state:state;Layout.set_block_state=lambda self,state,block:None
c=Components();c._execution_device='cpu';c.config=SimpleNamespace(canvas_short_edge=768,canvas_max_pixels=768*1344);rows=[]
for frames in [96,107,108,119,120,124,240,345,346,360]:
    state=SimpleNamespace(height=64,width=64,num_frames=frames,text_token_tags=torch.ones(5,dtype=torch.long),keyframe_anchors=())
    accepted=120<=env['align_num_frames'](frames,17,5)<=360
    try:
        _,s=Layout()(c,state);assert accepted
        rows.append({'requested_frames':frames,'accepted':True,'aligned_frames':s.num_frames,'video_latents':s.num_latent_frames,'audio_latents_per_channel':s.num_audio_latents,'packed_rows':len(s.token_tags)})
    except ValueError as e:
        assert not accepted;rows.append({'requested_frames':frames,'accepted':False,'error':str(e)})
result={'passed':True,'cases':rows,'actual_source_min_duration':c.min_duration,'actual_source_max_duration':c.max_duration,'scope':'Reviewed __call__ plus actual component geometry properties executed; framework state getters/setters replaced by simple plumbing. No media, model, server, CUDA or model-generation invocation.'}
(D/'duration-entry-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False))
