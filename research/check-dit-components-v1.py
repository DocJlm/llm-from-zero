"""Finite CPU component/gradient probes; not training or evaluating an image generator."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import importlib.util
import importlib.metadata
import json
import math
import platform
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/dit-components-check-v1.json'
assert not OUT.exists(), 'Preserve original evidence'
report={'started_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
        'scope':'finite fixed tensors; one random tiny DiT and three illustrative SGD updates; no image task training',
        'sources':[],'checks':[],'failures':[],'gpu_used':False,'weights_downloaded':False,
        'full_training_runs':0,'image_quality_metrics':None,'tiny_dit_instances':0,'illustrative_updates':0}
def ident(p):
    b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def record(name,result):
    report['checks'].append({'name':name,'passed':True,'result':result})

try:
    manifest=json.loads((ROOT/'research/manifests/multimodal-dit-timm-v1.json').read_text(encoding='utf-8'))
    assert manifest['complete'] and manifest['installed_version']=='1.0.22'
    assert importlib.metadata.version('timm')=='1.0.22'
    for f in manifest['files']:
        if 'installed' not in f:continue
        assert f['installed_equal_official']
        live=ident(Path(f['live_path']))
        assert live['sha256']==f['installed']['sha256']==f['source']['sha256']
        report['sources'].append(f['source'])
    pinned=ROOT/'.references/multimodal-dit/primary-v1/repo/models.py'
    assert ident(pinned)['sha256']=='1b8031a1340a3d1045c0bdb382334068f5f20e32edf67b3e6aba961ba91846ca'
    report['sources'].append(ident(pinned))
    import numpy as np
    import torch
    from timm.layers import PatchEmbed, Attention, Mlp
    torch.set_num_threads(1)
    torch.manual_seed(314159)
    report.update(torch=torch.__version__,numpy=np.__version__,timm=importlib.metadata.version('timm'))
    spec=importlib.util.spec_from_file_location('dit_pinned_components',pinned)
    dit=importlib.util.module_from_spec(spec);spec.loader.exec_module(dit)

    # Independent channel/row/column loops versus actual Conv2d patch projection.
    x=torch.tensor([[[[c*100+r*4+s for s in range(4)] for r in range(4)] for c in range(2)]],dtype=torch.float64)
    patch=PatchEmbed(img_size=4,patch_size=2,in_chans=2,embed_dim=4,bias=True).double()
    w=torch.tensor([[.25,.25,.25,.25,0,0,0,0],[0,0,0,0,.25,.25,.25,.25],
                    [-.5,-.5,.5,.5,0,0,0,0],[-.25,-.25,-.25,-.25,.25,.25,.25,.25]],dtype=torch.float64)
    with torch.no_grad():patch.proj.weight.copy_(w.reshape(4,2,2,2));patch.proj.bias.zero_()
    actual=patch(x)
    expected=torch.tensor([[[2.5,102.5,4,100],[4.5,104.5,4,100],
                            [10.5,110.5,4,100],[12.5,112.5,4,100]]],dtype=torch.float64)
    assert torch.equal(actual,expected)
    record('conv_patch_equals_declared_hand_projection',{'shape':list(actual.shape),'output':actual.tolist()})

    rejected=False
    try:patch(torch.zeros(1,2,5,5,dtype=torch.float64))
    except AssertionError:rejected=True
    assert rejected
    floor_patch=PatchEmbed(img_size=5,patch_size=2,in_chans=2,embed_dim=4).double()
    a=torch.ones(1,2,5,5,dtype=torch.float64);b=a.clone();b[:,:,-1,:]=999;b[:,:,:,-1]=999
    assert torch.equal(floor_patch(a),floor_patch(b)) and list(floor_patch(a).shape)==[1,4,4]
    record('configured_size_check_does_not_prove_divisibility',
           {'mismatched_input_rejected':True,'configured_5_patch2_tokens':4,'last_row_column_ignored':True,
            'recommendation':'validate positive dimensions and exact divisibility before constructing the original model'})

    positions=dit.get_2d_sincos_pos_embed(4,2)
    expected_pos=np.array([[math.sin(col),math.cos(col),math.sin(row),math.cos(row)] for row in range(2) for col in range(2)])
    assert np.max(np.abs(positions-expected_pos))<1e-14
    record('fixed_2d_positions_width_before_height',{'d4_grid2':positions.tolist(),'max_error':float(np.max(np.abs(positions-expected_pos)))})

    attention=Attention(dim=4,num_heads=2,qkv_bias=True).double().eval()
    default_fused=attention.fused_attn
    attention.fused_attn=False
    with torch.no_grad():
        attention.qkv.weight.copy_(torch.cat([torch.eye(4,dtype=torch.float64)*(math.sqrt(2)*math.log(3)),
                                              torch.eye(4,dtype=torch.float64),torch.eye(4,dtype=torch.float64)]))
        attention.qkv.bias.zero_();attention.proj.weight.copy_(torch.eye(4,dtype=torch.float64));attention.proj.bias.zero_()
    tokens=torch.tensor([[[1.,0.,2.,0.],[0.,1.,0.,2.]]],dtype=torch.float64)
    att=attention(tokens)
    expected_att=torch.tensor([[[.75,.25,162/82,2/82],[.25,.75,2/82,162/82]]],dtype=torch.float64)
    assert torch.allclose(att,expected_att,rtol=0,atol=1e-14)
    attention.fused_attn=True
    fused=attention(tokens)
    diff=float((att-fused).abs().max().detach())
    assert diff<1e-12
    record('two_heads_and_cpu_sdpa_match_hand_weights',
           {'head0_weights':[[.75,.25],[.25,.75]],'head1_self_weight':81/82,
            'actual':att.detach().tolist(),'fused_default_observed':default_fused,'cpu_sdpa_max_error':diff,
            'scope':'no mask/dropout; not a GPU kernel benchmark'})

    mlp=Mlp(in_features=2,hidden_features=3,out_features=2,act_layer=lambda:torch.nn.GELU(approximate='tanh'),drop=0).double().eval()
    w1=torch.tensor([[1.,0.],[0.,1.],[1.,-1.]],dtype=torch.float64)
    w2=torch.tensor([[1.,0.,1.],[0.,1.,-1.]],dtype=torch.float64)
    with torch.no_grad():
        mlp.fc1.weight.copy_(w1);mlp.fc1.bias.zero_();mlp.fc2.weight.copy_(w2);mlp.fc2.bias.zero_()
    inputs=torch.tensor([[[1.,-1.],[2.,.5]]],dtype=torch.float64)
    def gelu(v):return .5*v*(1+math.tanh(math.sqrt(2/math.pi)*(v+.044715*v**3)))
    hand=torch.tensor([[[gelu(u)+gelu(u-v),gelu(v)-gelu(u-v)] for u,v in inputs[0].tolist()]],dtype=torch.float64)
    assert torch.allclose(mlp(inputs),hand,rtol=0,atol=1e-14)
    assert torch.equal(mlp(inputs.flip(1)),mlp(inputs).flip(1))
    record('pointwise_mlp_tanh_gelu_and_token_permutation',{'output':hand.tolist(),'token_permutation_equivariant':True})

    u=torch.tensor([[[1.,3.,5.,7.],[2.,4.,6.,8.]]],dtype=torch.float64)
    norm=torch.nn.LayerNorm(4,elementwise_affine=False,eps=1e-6).double()
    handnorm=torch.tensor([[[-3.,-1.,1.,3.],[-3.,-1.,1.,3.]]],dtype=torch.float64)/math.sqrt(5+1e-6)
    assert torch.allclose(norm(u),handnorm,rtol=0,atol=1e-14)
    shift=torch.tensor([[1.,0.,-1.,2.]],dtype=torch.float64)
    scale=torch.tensor([[.5,0.,-.5,-1.]],dtype=torch.float64)
    modulated=dit.modulate(norm(u),shift,scale)
    assert torch.allclose(modulated,handnorm*(1+scale[:,None,:])+shift[:,None,:],rtol=0,atol=1e-14)
    assert torch.equal(modulated[:,:,3],torch.full((1,2),2.,dtype=torch.float64))
    record('layernorm_population_variance_and_broadcast_modulation',
           {'means':[4,5],'population_variance':5,'normalized':norm(u).tolist(),'modulated':modulated.tolist(),
            'scale_minus_one_collapses_feature_to_shift':True})

    time=dit.TimestepEmbedder.timestep_embedding(torch.tensor([0.,1.]),4)
    handtime=torch.tensor([[1.,1.,0.,0.],[math.cos(1),math.cos(.01),math.sin(1),math.sin(.01)]])
    assert torch.allclose(time,handtime,rtol=0,atol=1e-7)
    record('timestep_frequency_embedding',{'output':time.tolist(),'frequencies':[1,.01]})

    model=dit.DiT(input_size=4,patch_size=2,in_channels=2,hidden_size=16,depth=2,
                  num_heads=4,num_classes=3,class_dropout_prob=.1,learn_sigma=True).double().eval()
    report['tiny_dit_instances']=1
    for block in model.blocks:block.attn.fused_attn=False
    trainable=sum(p.numel() for p in model.parameters() if p.requires_grad)
    frozen=sum(p.numel() for p in model.parameters() if not p.requires_grad)
    assert trainable==15104 and frozen==64
    record('tiny_parameter_count_includes_modulation_excludes_fixed_positions',
           {'trainable':trainable,'frozen_positions':frozen,'all_parameters':trainable+frozen,
            'parts':{'patch':144,'time_mlp':4384,'class_table':64,'two_blocks':9696,'final_modulation':544,'final_linear':272}})

    packed=torch.arange(64,dtype=torch.float64).reshape(1,4,16)
    spatial=model.unpatchify(packed)
    handspatial=torch.empty(1,4,4,4,dtype=torch.float64)
    for h in range(2):
        for col in range(2):
            for row_in in range(2):
                for col_in in range(2):
                    for c in range(4):
                        handspatial[0,c,2*h+row_in,2*col+col_in]=packed[0,2*h+col,(2*row_in+col_in)*4+c]
    assert torch.equal(spatial,handspatial)
    record('actual_unpatchify_matches_named_axes',{'shape':list(spatial.shape),'first_channel':spatial[0,0].tolist()})

    labels=torch.tensor([0,1,2])
    forced=model.y_embedder.token_drop(labels,torch.tensor([0,1,0]))
    assert forced.tolist()==[0,3,2]
    embedded=model.y_embedder(labels,train=False,force_drop_ids=torch.tensor([0,1,0]))
    assert torch.equal(embedded[1],model.y_embedder.embedding_table.weight[3])
    before=torch.get_rng_state().clone();model.y_embedder(labels,train=False);after=torch.get_rng_state().clone()
    assert torch.equal(before,after)
    record('null_label_is_extra_embedding_and_eval_disables_random_drop',
           {'forced_labels':forced.tolist(),'table_rows':4,'null_embedding_nonzero':bool(torch.count_nonzero(embedded[1])),
            'eval_rng_unchanged':True})

    inp=torch.linspace(-1,1,64,dtype=torch.float64).reshape(2,2,4,4)
    times=torch.tensor([0,7]);classes=torch.tensor([0,1])
    identities=[]
    def check_identity(module,args,output):identities.append(torch.equal(args[0],output))
    hooks=[b.register_forward_hook(check_identity) for b in model.blocks]
    output=model(inp,times,classes)
    for h in hooks:h.remove()
    assert identities==[True,True] and torch.count_nonzero(output)==0 and list(output.shape)==[2,4,4,4]
    target=torch.linspace(-.9,.7,128,dtype=torch.float64).reshape_as(output)
    trace=[]
    for step in range(3):
        model.zero_grad(set_to_none=True)
        loss=(model(inp,times,classes)-target).square().mean()
        loss.backward()
        def normgrad(p):return 0. if p.grad is None else float(p.grad.norm())
        row={'step':step,'loss':float(loss.detach()),'head':normgrad(model.final_layer.linear.weight),
             'gate_weight':normgrad(model.blocks[0].adaLN_modulation[-1].weight),
             'attention_qkv':normgrad(model.blocks[0].attn.qkv.weight),
             'mlp_first':normgrad(model.blocks[0].mlp.fc1.weight)}
        if step==0:assert row['head']>0 and row['gate_weight']==row['attention_qkv']==row['mlp_first']==0
        if step==1:assert row['gate_weight']>0 and row['attention_qkv']==row['mlp_first']==0
        if step==2:assert row['attention_qkv']>0 and row['mlp_first']>0
        trace.append(row)
        with torch.no_grad():
            for p in model.parameters():
                if p.grad is not None:p.add_(p.grad,alpha=-.01)
        report['illustrative_updates']+=1
    record('identity_blocks_zero_head_and_staged_gradient',
           {'initial_block_identity':identities,'initial_output_all_zero':True,'trace':trace,
            'scope':'three deterministic tiny-array SGD updates; not image learning, optimizer benchmark, or FID evidence'})

    captured={}
    cond=torch.tensor([1,2,3,4,.1,.2,.3,.4],dtype=torch.float64)
    null=torch.tensor([.5,1,1.5,2,-.1,-.2,-.3,-.4],dtype=torch.float64)
    def controlled_forward(x,t,y):
        captured['duplicated_first_half']=torch.equal(x[:2],x[2:])
        return torch.stack([cond,cond,null,null]).reshape(4,8,1,1)
    fake=SimpleNamespace(forward=controlled_forward,in_channels=4)
    cfg=dit.DiT.forward_with_cfg(fake,torch.arange(16,dtype=torch.float64).reshape(4,4,1,1),
                               torch.zeros(4,dtype=torch.long),torch.tensor([0,1,1000,1000]),3)
    assert captured['duplicated_first_half'] and torch.equal(cfg[0,:,0,0],torch.tensor([2,4,6,4,.1,.2,.3,.4],dtype=torch.float64))
    assert torch.equal(cfg[2,3:,0,0],null[3:])
    record('actual_cfg_wrapper_guides_first_three_only',
           {'conditional_output':cfg[0,:,0,0].tolist(),'unconditional_rest':cfg[2,3:,0,0].tolist(),
            'duplicated_first_half':True,'scope':'controlled callback; assumes C4 original convention, no model sampling'})
    report['passed']=True
except Exception as exc:
    report['passed']=False
    report['failures'].append({'error':repr(exc),'checks_completed':len(report['checks'])})
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),
                  'tiny_dit_instances':report['tiny_dit_instances'],'illustrative_updates':report['illustrative_updates'],
                  'report':OUT.relative_to(ROOT).as_posix()},ensure_ascii=False))
if not report['passed']:raise SystemExit(1)
