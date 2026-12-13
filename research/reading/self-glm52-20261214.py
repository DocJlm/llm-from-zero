"""Verify GLM-5.2 review sources and reconstruct rounded statistics without a GPU."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl']
LOCAL = ROOT/'.references/self-glm52-20261214'
OFFICIAL = ROOT/'.references/glm-next-primary-v1'
VLLM = '702f4814fe54fabff350d43cb753ae3e47c0c276'
PARTS = {
    'vllm/benchmarks/serve.py': '76993a7d6b7fb590f698e599b6f5ffac13397593',
    'vllm/benchmarks/lib/endpoint_request_func.py': '59cbc0e2e6c43211517ada2b171687405065b11b',
    'vllm/v1/spec_decode/metrics.py': 'a3ccfb29e737da369f2d2e14131c3ab8183e9241',
}


def primary():
    inputs = {}
    for path, sha in PARTS.items():
        b = (LOCAL/VLLM/path).read_bytes()
        assert blob(b) == sha
        inputs[path] = dict(git=sha, sha256=digest(b))
    sources = [(OFFICIAL/'hf/GLM-5.2', 'metadata.json', 'cf457fa734ab149ffef225f80893eb38c6ff5cdc',
                '185f93ee6d12548e16a847e279dc0c3c90b1524c970b0866b42fb545747d859a'),
               (LOCAL/'nv', 'model.json', '53e0691e21895a3863a606dfd12910c69eba94ab',
                'd3783a603e5aa9cb58eff7a5d8ac9c42d83156b229efe185c72e9e2dc8444923')]
    full = [0, 1]+list(range(2, 78, 4))
    for path, meta, ref, expected in sources:
        r = read(path/meta)
        assert r['sha'] == ref and digest((path/'config.json').read_bytes()) == expected
        cfg = read(path/'config.json')
        assert cfg['max_position_embeddings'] == 1048576 and cfg['num_hidden_layers'] == 78
        assert cfg['num_nextn_predict_layers'] == 1
        assert Counter(cfg['indexer_types']) == {'full': 21, 'shared': 57}
        assert [i for i, name in enumerate(cfg['indexer_types']) if name == 'full'] == full
        inputs[r['id']] = dict(revision=ref, config_sha256=expected)
    assert read(LOCAL/'nv/config.json')['quantization_config']['quant_algo'] == 'NVFP4'
    blog = OFFICIAL/'blogs'
    rendered = (blog/'glm-5.2.rendered.txt').read_bytes()
    assert b'MTP steps is set to 7' in rendered
    points = ['4.56', '5.10', '5.29', '5.47']
    assert all(('\t'+value).encode() in rendered for value in points)
    return dict(vllm=VLLM, hashes=inputs, full_positions=full, official_render=digest(rendered),
                visual_comparisons={str(i): digest((blog/f'glm-5.2-image-{i-311:02d}.png').read_bytes())
                                    for i in range(317, 323)}, ablation=points, joint_gain=5.47/4.56-1,
                last_gain=5.47/5.29-1, at_200k=4.69/2.77)


def histogram(count, percentages):
    # Find integer possibilities before interpreting percentages as counts.
    position = []
    for printed in percentages:
        x, = [j for j in range(count+1) if f'{100*j/count:.2f}' == printed]
        position.append(x)
    assert position == [2652, 1675, 1026, 596, 370]
    edges = [count, *position, 0]
    bins = [a-b for a, b in zip(edges, edges[1:])]
    assert sum(bins) == count and min(bins) >= 0
    assert sum(i*n for i, n in enumerate(bins)) == sum(position)
    return position, bins


def reported(table):
    assert 'git checkout v0.25.0' in table and '--max-concurrency 1' in table
    assert '"num_speculative_tokens":5' in table and '--ignore-eos' in table
    runs = re.findall(r'Serving Benchmark Result =+\s*\n(.*?)\n={8,}', table, re.S)
    assert len(runs) == 2
    rows = []
    for text in runs:
        cols = dict(re.findall(r'(?m)^ *([^:\n]+):\s*([\d.]+)\s*$', text))
        n = int(cols['Successful requests'])
        duration = Decimal(cols['Benchmark duration (s)'])
        inp, out = int(cols['Total input tokens']), int(cols['Total generated tokens'])
        assert n == 20 and (inp, out) == (20720, 10240) and int(cols['Failed requests']) == 0
        for k, total in [('Request throughput (req/s)', n), ('Output token throughput (tok/s)', out),
                         ('Total token throughput (tok/s)', inp+out)]:
            assert f'{total/duration:.2f}' == cols[k]
        assert cols['Maximum request concurrency'] == '1' and cols['Peak concurrent requests'] == '2.00'
        rows.append(cols)
    old, new = rows
    drafts, proposed, took = (int(new[k]) for k in ['Drafts', 'Draft tokens', 'Accepted tokens'])
    assert (drafts, proposed, took) == (3932, 19660, 6319)
    assert proposed == drafts*5 and f'{100*took/proposed:.2f}' == new['Acceptance rate (%)']
    assert f'{1+took/drafts:.2f}' == new['Acceptance length']
    counts, bins = histogram(drafts, [new[f'Position {j}'] for j in range(5)])
    assert sum(counts) == took and took+drafts-out == 11
    metrics = ['Output token throughput (tok/s)', 'Mean TTFT (ms)', 'Mean TPOT (ms)', 'Mean ITL (ms)']
    delta = {k: float(Decimal(new[k])/Decimal(old[k])-1) for k in metrics}
    return dict(rows=rows, relative_changes=delta, accepted_per_position=counts, rounds_by_accepted=bins,
                drafts_plus_accepted_minus_generated=took+drafts-out, mean_prompt=inp/n, mean_generated=out/n)


def illustration():
    # Authored times in milliseconds. Independent of any measured request.
    intervals = [(0, 650), (750, 1500)]
    events = [[(100, 2), (300, 3), (600, 2)], [(900, 3), (1200, 3), (1450, 2)]]
    events_per_second, requests_per_second = Counter(), Counter()
    total = 0
    for (start, end), part in zip(intervals, events, strict=True):
        assert all(start <= t <= end for t, _ in part)
        requests_per_second.update(range(start//1000, end//1000+1))
        events_per_second.update(t//1000 for t, _ in part)
        total += sum(count for _, count in part)
    assert intervals[0][1] < intervals[1][0] and list(requests_per_second.values()) == [2, 1]
    assert total == 15 and list(events_per_second.values()) == [4, 2]
    return dict(synthetic=True, intervals_ms=intervals, events_ms_and_tokens=events,
                touched_by_second=[2, 1], instantaneous_peak=1, events_by_second=[4, 2],
                tokens_per_second=total*1000/intervals[-1][1])


def main():
    c = Corpus()
    docs = sorted(p for repo, p in c.documents if repo == SELF and p.startswith('models/GLM-5.2/') and p.endswith('.md'))
    _, vl, sg = (c.document(SELF, p).decode('utf-8-sig') for p in docs)
    assert '--max-model-len 32768' in vl and '--context-length 32768' in sg
    assert '--tensor-parallel-size 8' in vl and '--tp-size 8' in sg
    assert all('"temperature": 18' in doc for doc in [vl, sg])
    r = c.review(STEM+'.jsonl', PREVIOUS)
    assert [t['representative'] for t in r['images']] == list(range(317, 332))
    assert len(r['sources']) == 3 and sum(len(t['locations'][0]['refs']) for t in r['images']) == 15
    assert r['progress']['paths'] == 424 and r['progress']['outside'] == 1682
    r.update(script=digest(Path(__file__).read_bytes()), primary=primary(), benchmark=reported(vl),
             illustration=illustration(), executed_upstream=False, sent_requests=False, loaded_weights=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(r, ensure_ascii=False, indent=2)+'\n').encode())
    print(r['benchmark']['rounds_by_accepted'], r['progress']['outside'], r['progress']['by_repository'])


if __name__ == '__main__':
    main()
