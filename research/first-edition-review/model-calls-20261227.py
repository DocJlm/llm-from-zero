"""Compare only text from fixed commits. Source trees are parsed, never imported or executed."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib import import_module
from math import prod
from pathlib import Path
import ast
import json
import sys
from part17_reader_zip import HERE,digest,read

SELF=Path(__file__).resolve()
previous=import_module('remaining-model-files-20261227')
source=previous.SELF.with_suffix('.json')


def fetch(key):
    group,row,entry=key
    path=entry['path']
    parts=[]
    for rev in ('old','later'):
        raw=previous.blob(row['repo'],entry[rev])
        assert sha256(raw).hexdigest()==row[rev]
        parts.append(raw.decode())
    return (group,Path(path).name),parts


def inputs():
    m=read(source)
    assert m['input']==digest(previous.LIST) and m['driver']==digest(previous.SELF)
    groups=read(previous.LIST)['items']
    jobs=[]
    for r in m['records']:
        g=r['group']
        if g not in (18,22,23) or r['path']=='README.md':continue
        group=groups[g-13]
        assert group['repo']==r['repo']
        item,=[e for e in group['entries'] if e['path']==r['path']]
        jobs.append((g,r,item))
    assert Counter(g for g,_,_ in jobs)=={18:6,22:5,23:5}
    with ThreadPoolExecutor(max_workers=3) as pool:
        pairs=dict(pool.map(fetch,jobs))
    assert len(pairs)==16
    return pairs


def functional(text):
    tree=ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and node.body:
            first=node.body[0]
            if isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant) and isinstance(first.value.value,str):
                del node.body[0]
        if isinstance(node,ast.arg):node.annotation=None
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):node.returns=None
    return sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest()


def method(text,name,parent=None):
    tree=ast.parse(text)
    scope=tree if parent is None else next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==parent)
    f,=[n for n in scope.body if isinstance(n,ast.FunctionDef) and n.name==name]
    return f


def named(node,fn):
    return [n.lineno for n in ast.walk(node) if isinstance(n,ast.Call) and ast.unparse(n.func)==fn]


def render(pairs,side):
    def get(p):return pairs[18,p][side]
    sources=get('mesh_utils.py')
    top=[n.lineno for n in ast.parse(sources).body if isinstance(n,ast.Import)
         and any(a.name=='bpy' for a in n.names)]
    main=get('textureGenPipeline.py')
    run=method(main,'__call__','Hunyuan3DPaintPipeline')
    save,=named(run,'self.render.save_mesh')
    convert,=named(run,'convert_obj_to_glb')
    assert save<convert and ast.unparse(run.body[-1])=='return output_mesh_path'
    assert isinstance(run.body[-2],ast.If) and ast.unparse(run.body[-2].test)=='save_glb'
    assert isinstance(run.body[-2].body[0],ast.Expr) and run.body[-2].body[0].lineno==convert
    assert not named(run,'create_glb_with_pbr_materials')
    conversion=method(sources,'convert_obj_to_glb')
    block,=[s for s in conversion.body if isinstance(s,ast.Try)]
    assert ast.unparse(block.handlers[0].body[-1])=='return False'
    assert ast.unparse(block.body[-1])=='return True'
    load=named(run,'require_bpy')
    before=named(conversion,'require_bpy')
    bake=method(get('pipeline_utils.py'),'bake_from_multiview','ViewProcessor')
    merge=named(bake,'self.render.fast_bake_texture')
    inner=method(get('MeshRender.py'),'get_texture_mr','MeshRender')
    assert 'mr[:, :, 0:1]' in ast.unparse(inner) and 'mr[:, :, 1:2]' in ast.unparse(inner)
    req=get('requirements.txt')
    if side==0:
        assert top==[17] and not load and not before and 'bpy==4.0' in req.splitlines()
        loop,=[s for s in ast.walk(bake) if isinstance(s,ast.For)]
        assert named(loop,'self.render.fast_bake_texture')==merge and len(merge)==1
        merger=method(get('MeshRender.py'),'fast_bake_texture','MeshRender')
        helper=method(get('convert_utils.py'),'combine_metallic_roughness')
        assert 'combined_array[:, :, 1] = roughness_array' in ast.unparse(helper)
        assert 'combined_array[:, :, 2] = metallic_array' in ast.unparse(helper)
    else:
        assert not top and len(load)==len(before)==1 and load[0]<save and before[0]<block.lineno
        assert ast.unparse(run.body[1].test)=='save_glb'
        assert 'import bpy' in ast.unparse(method(sources,'require_bpy'))
        assert not any(s.startswith('bpy') for s in req.splitlines())
        init=method(main,'__init__','Hunyuan3DPaintPipeline')
        assert named(init,'require_mesh_inpaint')[0]<named(init,'self.load_models')[0]
        assert 'from custom_rasterizer import rasterize, interpolate' in ast.unparse(init)
        assert not merge and len(named(bake,'self.render.bake_texture'))==1
        bake2=method(get('MeshRender.py'),'bake_texture','MeshRender')
        assert named(bake2,'self._merge_texture_views') and any(isinstance(n,ast.Yield) for n in ast.walk(bake2))
        merger=method(get('MeshRender.py'),'_merge_texture_views','MeshRender')
        assert 'if view_sum == 0:' in ast.unparse(merger)
        assert 'if valid_mask is None or not valid_mask.any():' in ast.unparse(merger)
        helper=method(get('convert_utils.py'),'_metallic_roughness_image')
        assert 'roughness, metallic)' in ast.unparse(helper)
    assert 'painted_sum / view_sum > 0.99' in ast.unparse(merger)
    return dict(importBpy=top,onRequest=load,beforeConversion=before,save=save,conversion=convert,
                returned=run.body[-1].lineno,conversionFailure=block.handlers[0].body[-1].lineno,
                mergeInOuterLoop=merge,thresholdIn=[merger.lineno,merger.end_lineno],splitChannels=inner.lineno,
                separateHelper=helper.lineno)


def h3(pairs,side):
    a=method(pairs[22,'encoders.py'][side],'get_qwen3vl_prompt_embeds')
    encoder='text_encoder' if side else 'text_encoder.model'
    line,=named(a,encoder)
    assert ('logits_to_keep=1' in ast.unparse(a))==bool(side)
    assert ('hook.pre_forward(text_encoder)' in ast.unparse(a))==bool(not side)
    assert 'outputs.hidden_states[text_encoder_layer]' in ast.unparse(a.body[-1])
    assert 'text_encoder_layer: int=50' in ast.unparse(a).replace(' = ', '=')
    d=pairs[22,'denoise.py'][side]
    f=method(d,'__call__','MiniMaxH3LoopDenoiser')
    forward,=named(f,'transformer')
    context=named(f,'transformer.cache_context')
    assert len(context)==side
    if side:
        wrapper,=[n for n in f.body if isinstance(n,ast.With)]
        assert named(wrapper,'transformer')==[forward] and "cache_context('inference', timestep=t)" in ast.unparse(wrapper)
    joint,=[n for n in ast.walk(f) if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call)
            and ast.unparse(n.value.func)=='transformer']
    target,=joint.targets
    assert isinstance(target,ast.Tuple)
    assert [ast.unparse(t) for t in target.elts]==['block_state.noise_pred','block_state.audio_noise_pred']
    step=method(d,'__call__','MiniMaxH3LoopSchedulerStep')
    video,=named(step,'components.scheduler.step')
    audio,=named(step,'components.audio_scheduler.step')
    assert 'latents[num_condition_video_rows:]' in ast.unparse(step)
    assert 'audio_latents[num_condition_audio_rows:]' in ast.unparse(step)
    return dict(encoder=encoder,at=line,returnLine=a.body[-1].lineno,context=context,
                forward=forward,videoUpdate=video,audioUpdate=audio)


def arithmetic():
    def overlap(n):
        a=max(0,n-344)
        b=max(a,n-172)
        return [a,b,b-a]
    def windows(frames):
        starts=[0] if frames<=200 else list(range(0,frames-100,100))
        return [len(starts),frames-starts[-1],len(starts)*30*2]
    assert windows(7500)==[74,200,4440] and windows(301)==[3,101,180]
    assert overlap(300)==[0,128,128] and overlap(689)==[345,517,172]
    assert all(overlap(n)[2]==min(172,max(0,n-172)) for n in range(4097))
    assert all(windows(k)[0]==max(1,(k+99)//100-1) for k in range(1,7501))
    views=[]
    for size in [100,101]:
        visible=set(range(size))
        prior=set(range(size-1))
        covered=len(visible & prior)
        views.append([size,covered,len(visible-prior),covered/size>0.99])
    assert views==[[100,99,1,False],[101,100,1,True]]
    return dict(overlap={str(i):overlap(i) for i in (0,171,172,173,300,343,344,689)},overlapInputs=4097,
                windows={str(i):windows(i) for i in (199,200,201,300,301,7500)},windowInputs=7500,views=views)


def run(pairs):
    equality={str(g)+'/'+p:dict(match=a==b,before=a,after=b)
              for (g,p),v in pairs.items() if p.endswith('.py')
              for a,b in [[functional(t) for t in v]]}
    different=[k for k,row in equality.items() if not row['match']]
    print('remaining differences',sorted(different),flush=True)
    assert all(r['match'] for k,r in equality.items() if k.startswith('23/'))
    for d in pairs[23,'denoise.py']:
        assert 'for guider_state_batch in guider_state:' in d and d.count('components.transformer(')==1
        assert 'overlap_start = max(0, latents.shape[-1] - 2 * _OVERLAP_LATENT_LENGTH)' in d
        assert 'overlap_end = max(overlap_start, latents.shape[-1] - _OVERLAP_LATENT_LENGTH)' in d
        assert '_OVERLAP_LATENT_LENGTH = 172' in d
    for s in pairs[23,'decoders.py']:
        assert '_CROP_LEFT_LATENT = 86' in s and '_CROP_RIGHT_LATENT = 344 - 86' in s
    for s in pairs[23,'before_denoise.py']:
        assert '_CHUNK_FRAMES = 200' in s and '_CHUNK_HOP = 100' in s
    paint=[render(pairs,k) for k in (0,1)]
    loops=[h3(pairs,k) for k in (0,1)]
    print(paint,loops,flush=True)
    return dict(driver=digest(SELF),previous=digest(source),pairs=len(pairs),withoutFunctionHints=equality,
                texture=paint,h3=loops,probes=arithmetic(),upstreamExecuted=False,modelRuns=0)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    result=run(inputs())
    with SELF.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
