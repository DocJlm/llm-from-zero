"""Recompute the Flash example from indices and manually read counters. No model imports."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import json
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, read, verified

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
V4 = 'models/DeepSeek-V4-Flash/'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl']
LOCAL = ROOT/'.references/self-llm-v4-20261214'
VREV = 'f63bfd3d7b425b10e0b5e0e2c130fe113a85d009'
SOURCES = {
    'hf/modeling_deepseek_v4.py': 'b0fc580df7776eaed3d99322dc6808849f3aab06',
    'hf/tuners_utils.py': '8e424ba02cd5c65fd2cd40ac2b1a98e640624394',
    'hf/conversion_mapping.py': 'a0cff222273af31e82d85b44248a9b15d798bf00',
    'hf/configuration_deepseek_v4.py': '78e7f11291b11e00de5ad3796f8cacaca444a8db',
    'hf/lora-layer.py': 'eba67e76eb8a9769a75e6dca6e498bef5aa8c32e',
    VREV+'/vllm/v1/metrics/loggers.py': '692106cf396707d0880ce0f65bf43549d4651f63',
    VREV+'/vllm/v1/spec_decode/metrics.py': 'a3ccfb29e737da369f2d2e14131c3ab8183e9241',
    VREV+'/vllm/v1/metrics/stats.py': '20bb3e1caa649e38598699ac84b459833490def2',
}
MODELS = [
    (LOCAL/'bf16', 'model.json', 'RedHatAI/DeepSeek-V4-Flash-BF16', '832511399e798aa5b01f07f5002a1dd43447ea67',
     'be79711614b8513173ec30465f5e8eb4a5bde2907cdc40c39b8f71662ebd4526',
     'ec4855bddb5f7d2377ba27086ed6196f12f6fbb6e7ecdd410afb3ca6712449ef'),
    (ROOT/'.references/deepseek-cache-20261211/DeepSeek-V4-Flash', 'api.json', 'deepseek-ai/DeepSeek-V4-Flash',
     '60d8d70770c6776ff598c94bb586a859a38244f1',
     'b628e63398a645abc711d92207f8737dd8140f7a4ef1e0a5b3616019e0ddd818',
     '7e975ba3bef8947a94e7da0abd60888375b232b4dfad883d59653e65c6ba522a')
]


def source_ids():
    out = {}
    for name, oid in SOURCES.items():
        raw = (LOCAL/name).read_bytes()
        assert blob(raw) == oid, name
        out[name] = dict(git=oid, sha256=digest(raw))
    return out


def index(spec):
    folder, meta, repo, rev, conf, idx = spec
    info = read(folder/meta)
    assert info['id'] == repo and info['sha'] == rev
    c, i = folder/'config.json', folder/'model.safetensors.index.json'
    assert digest(c.read_bytes()) == conf and digest(i.read_bytes()) == idx
    inventory = read(i)
    weights = inventory['weight_map']
    files = set(weights.values())
    assert files <= {r['rfilename'] for r in info['siblings']}
    facts = dict(id=repo, revision=rev, config_sha256=conf, index_sha256=idx, files=len(files),
                 entries=len(weights), indexed_bytes=inventory['metadata']['total_size'])
    return read(c), set(weights), facts


def lora(train, lesson):
    cfg, a, ar = index(MODELS[0])
    alt, b, br = index(MODELS[1])
    assert a <= b and (ar['files'], br['files']) == (14, 46)
    rank = int(re.search(r'"--lora-r", type=int, default=(\d+)', train)[1])
    target = re.search(r'DEFAULT_LORA_TARGETS = "([a-z_,]+)"', train)[1].split(',')
    assert target == ['q_a_proj', 'q_b_proj', 'kv_proj', 'o_b_proj'] and rank == 16
    assert 'bias="none"' in train and 'target_modules=parse_targets(args.lora_targets)' in train
    assert 'transformers==5.12.1' in lesson and 'peft==0.19.1' in lesson
    layers = cfg['num_hidden_layers']
    rates = cfg['compress_ratios'][:layers]
    assert layers == 43 and rates == alt['compress_ratios'][:layers]
    assert Counter(rates) == {0: 2, 4: 21, 128: 20}
    h, q, d = cfg['hidden_size'], cfg['q_lora_rank'], cfg['head_dim']
    j = cfg['index_head_dim']
    # The counted paths are raw checkpoint names. The class and name-conversion
    # code at the pinned blobs determines which of them match the PEFT suffixes.
    main = {'wq_a': (h, q), 'wq_b': (q, cfg['num_attention_heads']*d), 'wkv': (h, d),
            'wo_b': (cfg['o_groups']*cfg['o_lora_rank'], h)}
    expected, families = set(), Counter()
    for k, rate in enumerate(rates):
        entries = dict(main)
        if rate:
            entries['compressor.wkv'] = (h, d*2 if rate == 4 else d)
        if rate == 4:
            entries['indexer.compressor.wkv'] = (h, j*2)
            entries['indexer.wq_b'] = (q, j*cfg['index_n_heads'])
        for tail, (din, dout) in entries.items():
            expected.add(f'layers.{k}.attn.{tail}.weight')
            families[tail, din, dout] += 1
    for names in (a, b):
        matched = {name for name in names if name.startswith('layers.') and
                   name.endswith(tuple('.'+s+'.weight' for s in main))}
        assert matched == expected
    table = [dict(tail=name, input=x, output=y, count=n, parameters=rank*n*(x+y))
             for (name, x, y), n in sorted(families.items())]
    base = sum(r['parameters'] for r in table if r['tail'] in main)
    total = sum(r['parameters'] for r in table)
    assert len(expected) == 255 and base == 38395904
    assert total == 46149632 and f'{total:,}' in lesson
    return dict(indices=[ar, br], rank=rank, targets=target, raw_paths=len(expected), groups=table,
                main=base, nested=total-base, all_targets=total,
                expected_keys_sha256=digest('\n'.join(sorted(expected)).encode()))


def observations(c, train, sg, vl):
    # Transcriptions, not locally generated logs or synthetic benchmarks.
    data = c.documents[SELF, 'dataset/huanhuan.jsonl']
    raw = verified(data)
    n = len(raw.splitlines())
    assert n == 3729 and all(set(json.loads(x)) == {'instruction', 'input', 'output'} for x in raw.splitlines())
    assert 'huanhuan.jsonl' in train
    options = {key: int(re.search(r'"--'+key+r'", type=int, default=(\d+)', train)[1]) for key in
               ['max-steps', 'per-device-train-batch-size', 'gradient-accumulation-steps', 'expected-gpus']}
    examples = options['max-steps'] * options['per-device-train-batch-size'] * options['gradient-accumulation-steps']
    assert examples == 3200 and options['expected-gpus'] == 8
    for fn in ['02-01.png', '02-09.png']:
        assert 'images/'+fn in sg and (SELF, V4+'images/'+fn) not in c.documents
    assert VREV in vl and 'jasl/vllm.git' in vl and 'num_speculative_tokens":2' in vl
    assert 'first_token_time = time.perf_counter()' in vl and 'if content:' in vl
    assert '--block-size 256' in vl and 'range(1, 3)' in vl and ') * 800' in vl
    # With a maximum draft of two tokens, position 1 implies position 0.
    drafts, proposed, accepted, left, right = 222, 444, 264, 172, 92
    assert proposed == 2*drafts and accepted == left+right
    histogram = [drafts-left, left-right, right]
    assert histogram == [50, 80, 92] and sum(histogram) == drafts
    assert sum(i*k for i, k in enumerate(histogram)) == accepted
    assert all(x in vl for x in [str(proposed), str(accepted), f'{accepted/proposed:.1%}'])
    queries, hits = 52843, 26112
    t1, t2 = Decimal('18.686'), Decimal('0.470')
    assert all(str(t) in vl for t in (t1, t2)) and hits == 102*256
    assert Decimal('9.90') > Decimal('9.11') and 10+202 == 212
    return dict(row244=dict(dataset_sha256=digest(raw), records=n, options=options,
                            one_replica_full_batches=examples, nominal_fraction=examples/n),
                missing_images=['02-01.png', '02-09.png'], row248=dict(prompt=10, completion=202, total=212),
                row258=dict(device_mib=[84101]*4, process_mib=[84092]*4),
                row260=dict(device_mib=[84105, 84101, 84105, 84103], utilization=[100, 100, 100, 10]),
                row267=dict(drafts=drafts, proposed=proposed, accepted=accepted, accepted_per_position=[left, right],
                            histogram_0_1_2=histogram, token_fraction=accepted/proposed,
                            second_given_first=right/left, both_per_round=right/drafts),
                row268=dict(query_tokens=queries, hit_tokens=hits, aggregate_hit_fraction=hits/queries,
                            first_nonempty_content_seconds=[str(t1), str(t2)],
                            difference_seconds=str(t1-t2), time_ratio=str(round(t1/t2, 4))))


def main():
    c = Corpus()
    paths = sorted(p for repo, p in c.documents if repo == SELF and p.startswith(V4)
                   and p.endswith(('.md', '.py')))
    inference, train, lesson, sg, vl = [c.document(SELF, p).decode('utf-8-sig') for p in paths]
    assert 'deepseek-ai/DeepSeek-V4-Flash' in inference and 'RedHatAI/DeepSeek-V4-Flash-BF16' in train
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['images']) == 25 and len(report['sources']) == 5
    assert [im['representative'] for im in report['images']] == list(range(244, 269))
    refs = [a for im in report['images'] for loc in im['locations'] for a in loc['refs']]
    assert [r['line'] for r in refs] == [382, 73, 173, 211, 239, 275, 320, 358, 114, 229, 348, 390, 432,
                                         482, 486, 514, 694, 554, 587, 636, 685, 728, 738, 749, 813]
    assert report['progress']['paths'] == 346 and report['progress']['outside'] == 1760
    report.update(external_sources=source_ids(), counts=lora(train, lesson), readings=observations(c, train, sg, vl),
                  script=digest(Path(__file__).read_bytes()), loaded_weights=False, executed_upstream=False,
                  ran_service=False, ran_training=False, measured_speed=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['counts']['all_targets'], report['readings']['row267'], report['progress']['outside'])


if __name__ == '__main__':
    main()
