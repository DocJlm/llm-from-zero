"""Generate transparent CPU mechanism results. Default: stdout; optional new directory."""
import argparse
import dataclasses
import hashlib
import json
import math
from pathlib import Path
import platform

import torch

from common import leaf_weights, maximum_error
import hybrid
import latent

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gradients(x, weights, dimensions, mode, chunks):
    z = x.detach().clone().requires_grad_(True)
    parameters = leaf_weights(weights)
    out, _ = latent.cached(z, parameters, dimensions, chunks, mode)
    objective = out.square().sum()
    objective.backward()
    return dict(objective=objective.item(), input=z.grad.tolist(),
                parameters={k: v.grad.tolist() for k, v in parameters.items()})


def produce(config):
    torch.set_num_threads(1)
    x, weights, dimensions = latent.make_inputs(config['mla'], config['seed'])
    length = x.shape[1]
    full, cache, probabilities = latent.forward(x, weights, dimensions, 'expanded')
    computations = {}
    for mode in ('expanded', 'absorbed', 'output_absorbed'):
        out, _, p = latent.forward(x, weights, dimensions, mode)
        chunked, _ = latent.cached(x, weights, dimensions, config['chunks'], mode)
        tokens, _ = latent.cached(x, weights, dimensions, [1] * length, mode)
        computations[mode] = dict(output=out.tolist(), probabilities=p.tolist(),
                                  output_error=maximum_error(full, out),
                                  probability_error=maximum_error(probabilities, p),
                                  chunks_output=chunked.tolist(), chunks_error=maximum_error(full, chunked),
                                  token_output=tokens.tolist(), token_error=maximum_error(full, tokens),
                                  gradients_full=gradients(x, weights, dimensions, mode, [length]),
                                  gradients_chunks=gradients(x, weights, dimensions, mode, config['chunks']))
    mla_report = dict(inputs=x.tolist(), weights={k: v.tolist() for k, v in weights.items()},
                      dimensions=dataclasses.asdict(dimensions),
                      parameter_count=sum(v.numel() for v in weights.values()),
                      gradient_objective='sum of squares of all B*T*width outputs, with no reduction mean',
                      computations=computations,
                      norm_counterexample=latent.norm_counterexample(),
                      budget=latent.cache_budget(dimensions, x.shape[0], length),
                      actual_shared_cache=dict(positions=list(cache.positions), latent_shape=list(cache.latent.shape),
                                               rotary_shape=list(cache.rotary.shape),
                                               storage_bytes=cache.latent.untyped_storage().nbytes()+cache.rotary.untyped_storage().nbytes()))
    hybrid_report = {}
    for name, documents, leak in [('single', [0] * length, False),
                                   ('isolated', config['hybrid']['split_documents'], False),
                                   ('leaking_global', config['hybrid']['split_documents'], True)]:
        patterns = config['hybrid']['patterns'] if name == 'single' else ['GL']
        rows = {}
        for pattern in patterns:
            z, w = hybrid.make_inputs(config['hybrid'], len(pattern))
            window = config['hybrid']['window']
            outputs = {}
            with torch.no_grad():
                for policy in ('full', 'compact'):
                    for scheme, chunks in [('full', [length]), ('chunks', config['chunks']), ('token', [1] * length)]:
                        out, caches = hybrid.run(z, w, pattern, window, documents, chunks, policy, leak)
                        outputs[policy + '_' + scheme] = dict(output=out.tolist(), cache=hybrid.footprint(caches))
            jacobian = hybrid.input_jacobian(z, w, pattern, window, documents, leak)
            rows[pattern] = dict(inputs=z.tolist(), weights=[{k: v.tolist() for k, v in item.items()} for item in w],
                                 outputs=outputs,
                                 reachability=hybrid.reachable(pattern, length, window, documents, leak),
                                 input_gradient=jacobian.tolist(), gradient_l1=jacobian.abs().sum(-1).tolist(),
                                 gradient_scope='d(sum of output channels at position t)/d(input[j,channel]), batch 0')
        hybrid_report[name] = dict(documents=documents, phase_positions=hybrid.document_positions(documents),
                                    leak_global=leak, patterns=rows)
    logits = torch.tensor([0., math.log(2.)], dtype=torch.float64)
    values = torch.tensor([[2.], [4.]], dtype=torch.float64)
    sink = torch.tensor(math.log(3.), dtype=torch.float64, requires_grad=True)
    out, p = hybrid.sink_attention(logits, values, sink)
    out.sum().backward()
    sink_report = dict(logits=logits.tolist(), values=values.tolist(), sink=sink.item(),
                       output=out.tolist(), probabilities=p.tolist(), sink_gradient=sink.grad.item(),
                       no_sink_output=(logits.softmax(0) @ values).tolist())
    return dict(schema=1, scope=config['scope'], config=config,
                environment=dict(python=platform.python_version(), torch=torch.__version__, device='cpu', dtype='float64', threads=1),
                sources={p.name: sha(p) for p in sorted(HERE.glob('*.py'))},
                config_sha256=sha(HERE / 'config.json'),
                mla=mla_report, hybrid=hybrid_report, sink=sink_report,
                early_eviction=hybrid.early_eviction_probe(config['hybrid']),
                depth_sharing=hybrid.shared_sources())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='new output directory, relative to current working directory')
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error('output directory already exists; choose a new path')
    config = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
    report = produce(config)
    content = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.output is None:
        print(content, end='')
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        with (args.output / 'report.json').open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(content)
        print(json.dumps(dict(saved=str(args.output.resolve() / 'report.json'),
                              sha256=sha(args.output / 'report.json')), ensure_ascii=False))


if __name__ == '__main__':
    main()
