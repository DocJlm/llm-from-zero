"""Authored finite inputs for unchanged TimeSformer core AST definitions.

No expected-results input, file access, model weights, downloads or video decoding.
Upstream definitions are provided by the separate evidence runner.
"""
from types import SimpleNamespace
import io
import pickle


def run_case(case, runtime):
    t, nn = runtime['torch'], runtime['torch'].nn
    op = case['op']

    def zero_linears(module):
        with t.no_grad():
            for layer in module.modules():
                if isinstance(layer, nn.Linear):
                    layer.weight.zero_()
                    if layer.bias is not None:
                        layer.bias.zero_()

    def core(dim=4, depth=2, frames=2):
        return runtime['VisionTransformer'](
            img_size=4, patch_size=2, in_chans=1, num_classes=0,
            embed_dim=dim, depth=depth, num_heads=2 if dim == 4 else 1,
            num_frames=frames, norm_layer=nn.Identity,
            drop_rate=0., attn_drop_rate=0., drop_path_rate=0.
        ).double().eval()

    def encoded_pixels(B, T, H, W):
        b = t.arange(B, dtype=t.float64)[:, None, None, None, None]
        ti = t.arange(T, dtype=t.float64)[None, None, :, None, None]
        y = t.arange(H, dtype=t.float64)[None, None, None, :, None]
        x = t.arange(W, dtype=t.float64)[None, None, None, None, :]
        return 1000*b + 100*ti + 10*y + x

    def capture_first(module, values, name):
        def hook(_module, args):
            values[name] = args[0].detach().clone()
        return module.register_forward_pre_hook(hook)

    if op == 'patch':
        model = runtime['PatchEmbed'](img_size=4, patch_size=2, in_chans=1, embed_dim=1).double()
        with t.no_grad():
            model.proj.weight.fill_(1.)
            model.proj.bias.zero_()
            x, T, W = model(encoded_pixels(*(case[k] for k in ('B','T','H','W'))))
        return dict(tokens=x.tolist(), T=T, W=W, shape=list(x.shape))

    if op == 'core':
        model = core()
        zero_linears(model)
        with t.no_grad():
            for d in range(4):
                model.patch_embed.proj.weight[d].fill_(d+1)
            model.patch_embed.proj.bias.zero_()
            model.cls_token.copy_(t.tensor([100.,101.,102.,103.]))
            model.pos_embed.copy_(t.tensor([7.,0.,10.,20.,30.])[None,:,None].expand(1,5,4))
            model.time_embed.copy_(t.tensor([0.,1000.])[None,:,None].expand(1,2,4))
        seen = {}
        capture_first(model.blocks[0], seen, 'preblock')
        if case['tag_cls']:
            def tag(_module, _args, output):
                result = output.clone()
                tags = t.tensor([100*b+ti for b in range(case['B']) for ti in range(case['T'])], dtype=result.dtype)
                result[:,0,:] += tags[:,None]
                return result
            model.pos_drop.register_forward_hook(tag)
        with t.no_grad():
            output = model(encoded_pixels(*(case[k] for k in ('B','T','H','W'))))
        return dict(preblock=seen['preblock'].tolist(), output=output.tolist(), shape=list(seen['preblock'].shape))

    if op == 'initialization':
        model = core(depth=case['depth'])
        return {
            'matched_types': [type(m).__name__ for m in model.blocks.modules() if 'Block' in str(m)],
            'temporal_weight_nonzero': [int(t.count_nonzero(m.temporal_fc.weight)) for m in model.blocks],
            'temporal_bias_nonzero': [int(t.count_nonzero(m.temporal_fc.bias)) for m in model.blocks],
            'spatial_weights_nonzero': [bool(t.count_nonzero(m.attn.qkv.weight)) for m in model.blocks],
        }

    if op == 'block':
        model = runtime['Block'](dim=2, num_heads=1, mlp_ratio=1., norm_layer=nn.Identity,
                                 drop=0., attn_drop=0., drop_path=0., attention_type=case['kind']).double().eval()
        zero_linears(model)
        with t.no_grad():
            attentions = [model.attn]
            if hasattr(model, 'temporal_attn'):
                attentions.append(model.temporal_attn)
                model.temporal_fc.weight.copy_(t.eye(2))
            for attention in attentions:
                attention.qkv.weight[4:6].copy_(t.eye(2))
                attention.proj.weight.copy_(t.eye(2))
        seen = {}
        capture_first(model.attn, seen, 'spatial')
        if hasattr(model, 'temporal_attn'):
            capture_first(model.temporal_attn, seen, 'temporal')
        x = t.tensor([[[v,2*v] for v in [10,1,2,3,4,5,6]],
                      [[v,2*v] for v in [100,101,102,103,104,105,106]]], dtype=t.float64)
        with t.no_grad():
            output = model(x, 2, 3, 2)
        result = dict(output=output.tolist(), spatial_input_shape=list(seen['spatial'].shape))
        if 'temporal' in seen:
            result['temporal_input_shape'] = list(seen['temporal'].shape)
        return result

    if op == 'positions':
        model = core(dim=2, depth=1, frames=1)
        zero_linears(model)
        with t.no_grad():
            model.patch_embed.proj.weight.zero_()
            model.patch_embed.proj.bias.zero_()
            model.cls_token.zero_()
            model.pos_embed.copy_(t.tensor([99.,0.,1.,2.,3.])[None,:,None].expand(1,5,2))
            model.time_embed.zero_()
        seen = {}
        capture_first(model.blocks[0], seen, 'preblock')
        with t.no_grad():
            model(t.zeros(1,1,1,6,4,dtype=t.float64))
        env = dict(torch=t, F=t.nn.functional, num_patches=6, num_frames=3,
                   state_dict={'pos_embed':model.pos_embed.detach().clone(),
                               'time_embed':t.tensor([[[10.,10.],[20.,20.]]],dtype=t.float64)})
        exec(runtime['resize_statements'], env)
        return dict(forward_position=seen['preblock'][0,:,0].tolist(),
                    loader_position=env['state_dict']['pos_embed'][0,:,0].tolist(),
                    loader_time=env['state_dict']['time_embed'][0,:,0].tolist())

    if op == 'sampling':
        sample, view = runtime['temporal_sampling'], runtime['get_start_end_idx']
        return dict(views=[list(view(1000,256,i,n)) for i,n in [(0,1),(1,3),(2,3)]],
                    grid=sample(t.arange(256).reshape(-1,1,1,1),0,255,8).flatten().tolist(),
                    clamped=sample(t.arange(8).reshape(-1,1,1,1),-3,10,5).flatten().tolist())

    if op == 'meter':
        logits = t.tensor(case['logits'],dtype=t.float64)
        meter = SimpleNamespace(video_preds=t.zeros(1,2,dtype=t.float64), video_labels=t.zeros(1,dtype=t.long),
                                clip_count=t.zeros(1,dtype=t.long),num_clips=3,ensemble_method='sum')
        runtime['update_stats'](meter,logits,t.ones(3,dtype=t.long),t.arange(3))
        probs = logits.softmax(-1).mean(0)
        return dict(sums=meter.video_preds.tolist(),labels=meter.video_labels.tolist(),clip_count=meter.clip_count.tolist(),
                    sum_winner=int(meter.video_preds.argmax(-1).item()),mean_probability_A=float(probs[0]),
                    probability_winner=int(probs.argmax().item()))

    if op == 'accumulate':
        model = nn.Module()
        model.register_parameter('weight',nn.Parameter(t.tensor(0.,dtype=t.float64)))
        if case['unused']:
            model.register_parameter('unused',nn.Parameter(t.tensor(0.,dtype=t.float64)))
        optimizer = t.optim.SGD(model.parameters(),lr=case['lr'])
        updates, losses = [], []
        current = 0
        optimizer.register_step_post_hook(lambda *_args: updates.append(current+1))
        cfg = SimpleNamespace(GLOBAL_BATCH_SIZE=case['accumulate'])
        for current in range(case['steps']):
            loss = (model.weight-1).square()/2
            losses.append(float(loss.detach()))
            try:
                runtime['training_update'](1,cfg,current,case['accumulate'],model,loss,optimizer)
            except TypeError as error:
                if not case['unused'] or 'NoneType' not in str(error):
                    raise
                return dict(exception=type(error).__name__,message_contains='NoneType',updates_at=updates,
                            exception_message=str(error))
        if case['unused']:
            raise RuntimeError('Expected unused-gradient limitation did not occur')
        return dict(updates_at=updates,weight=float(model.weight.detach()),remaining_grad=float(model.weight.grad),losses=losses)

    if op == 'sample_count':
        x = t.zeros(2,3,4,2,2)
        env = dict(inputs=x,cfg=SimpleNamespace(NUM_GPUS=0))
        tensor_count = eval(runtime['sample_count_expression'],env)
        env['inputs'] = [x]
        return dict(tensor_count=tensor_count,list_count=eval(runtime['sample_count_expression'],env),actual_batch=x.shape[0])

    if op == 'saved_results':
        predictions = t.tensor([[2.,0.]])
        labels = t.tensor([1])
        stream = io.BytesIO()
        exec(runtime['save_statement'],dict(pickle=pickle,all_labels=labels,all_preds=predictions,f=stream))
        stream.seek(0)
        saved = pickle.load(stream)  # Only bytes just authored above, never an external pickle.
        return dict(saved_shapes=[list(x.shape) for x in saved],saved_values=[x.tolist() for x in saved],
                    predictions_shape=list(predictions.shape))
    raise ValueError('Unknown case operation: '+str(op))
