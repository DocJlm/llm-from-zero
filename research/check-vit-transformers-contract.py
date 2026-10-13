"""Small CPU contract checks of pinned ViT code, with random untrained weights.

No checkpoint loading, processor execution, downloading, training or benchmarks.
"""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/vit-transformers-contract-v1'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    OUT.mkdir(exist_ok=False)
    report = dict(started_utc=datetime.now(timezone.utc).isoformat(), status='started',
                  scope='tiny untrained CPU model contracts only', seed=1602, checks=[],
                  pretrained_weights_loaded=False, processor_executed=False, gpu_used=False,
                  python=platform.python_version(), executable=sys.executable,
                  script=identity(Path(__file__)))
    try:
        import torch
        from transformers import ViTConfig, ViTForImageClassification
        torch.set_num_threads(1)
        torch.manual_seed(1602)
        report['versions'] = {name: importlib.metadata.version(name) for name in ['torch', 'transformers', 'numpy']}
        assert report['versions']['transformers'] == '4.57.3'
        manifest = json.loads((ROOT / 'research/manifests/multimodal-vit-transformers-4.57.3-v1.json').read_text(encoding='utf-8'))
        report['adopted_upstream_commit'] = manifest['commit']
        source_path = ROOT / '.venv-dense/Lib/site-packages/transformers/models/vit/modeling_vit.py'
        current = identity(source_path)
        expected = next(r for r in manifest['files'] if r['relative_path'] == 'models/vit/modeling_vit.py')['installed']
        assert current['sha256'] == expected['sha256']
        report['model_source'] = current
        config = ViTConfig(image_size=8, patch_size=2, hidden_size=8, intermediate_size=16,
                           num_hidden_layers=2, num_attention_heads=2, num_labels=3,
                           hidden_dropout_prob=0.0, attention_probs_dropout_prob=0.0,
                           layer_norm_eps=1e-12, qkv_bias=True)
        config._attn_implementation = 'eager'
        model = ViTForImageClassification(config).eval()
        report['config'] = config.to_dict()
        captures = {}
        handles = []
        def capture(name, tuple_index=None):
            def hook(module, inputs, output):
                value = output if tuple_index is None else output[tuple_index]
                captures[name] = value.detach().clone()
            return hook
        handles.append(model.vit.embeddings.register_forward_hook(capture('embeddings')))
        handles.append(model.vit.layernorm.register_forward_hook(capture('final_layernorm')))
        for i, layer in enumerate(model.vit.encoder.layer):
            handles.append(layer.register_forward_hook(capture(f'layer{i}')))
            handles.append(layer.attention.attention.register_forward_hook(capture(f'attention{i}', 1)))
        def check(name, passed, **evidence):
            report['checks'].append(dict(name=name, passed=bool(passed), **evidence))
            if not passed:
                raise AssertionError(name)
        x = torch.arange(3 * 8 * 8, dtype=torch.float32).reshape(1, 3, 8, 8) / 191
        with torch.inference_mode():
            out = model(pixel_values=x)
            parameter_count = sum(p.numel() for p in model.parameters())
            check('parameter_formula', parameter_count == 1491, actual=parameter_count, expected=1491)
            check('shapes', list(captures['embeddings'].shape) == [1, 17, 8]
                  and list(captures['attention0'].shape) == [1, 2, 17, 17]
                  and list(out.logits.shape) == [1, 3],
                  actual={k: list(v.shape) for k, v in captures.items()})
            check('classifier_uses_final_ln_cls', torch.equal(out.logits, model.classifier(captures['final_layernorm'][:, 0])),
                  max_abs_error=(out.logits-model.classifier(captures['final_layernorm'][:, 0])).abs().max().item())
            normalized_difference = (captures['final_layernorm']-captures['layer1']).abs().max().item()
            check('final_ln_is_not_last_block_output', normalized_difference > 1e-4, max_abs_difference=normalized_difference)
            row_error = max((captures[f'attention{i}'].sum(-1)-1).abs().max().item() for i in range(2))
            check('noncausal_attention', bool((captures['attention0'][0, :, 0, 1:] > 0).all()) and row_error < 1e-6,
                  max_row_sum_error=row_error)
            report['base_logits'] = out.logits.tolist()
            report['base_input'] = x.tolist()
            rect = torch.arange(3*8*12, dtype=torch.float32).reshape(1,3,8,12) / 287
            rect_logits = model(pixel_values=rect, interpolate_pos_encoding=True).logits
            check('rectangular_interpolation_shape', list(captures['embeddings'].shape) == [1,25,8],
                  actual=list(captures['embeddings'].shape))
            position = model.vit.embeddings.interpolate_pos_encoding(captures['embeddings'],8,12)
            check('cls_position_retained', torch.equal(position[:,:1],model.vit.embeddings.position_embeddings[:,:1]))
            padded = torch.full((1,3,9,13), 999., dtype=torch.float32)
            padded[:,:,:8,:12] = rect
            odd_logits = model(pixel_values=padded, interpolate_pos_encoding=True).logits
            check('nondivisible_border_discarded', torch.equal(rect_logits, odd_logits),
                  max_abs_error=(rect_logits-odd_logits).abs().max().item(), discarded='last row and last column')
            try:
                model(pixel_values=rect, interpolate_pos_encoding=False)
            except ValueError as exc:
                check('different_size_requires_interpolation', "doesn't match model" in str(exc), message=str(exc))
            else:
                check('different_size_requires_interpolation', False)
        for handle in handles:
            handle.remove()
        report['status'] = 'passed'
    except Exception as exc:
        report['status'] = 'error'
        report['error'] = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    with (OUT / 'report.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(dict(status=report['status'], checks=len(report['checks']),
                         error=report.get('error')), ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
