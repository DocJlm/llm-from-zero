"""Bind three GLM tutorial groups to the token budget, screenshot counts and saved tables."""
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
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl']
HERE = ROOT/'.references/self-glm-chat-20261214'


def evalscope(lesson):
    assert 'NUMBER=100' in lesson and 'PARALLEL=20' in lesson and '每个线程要发送' in lesson
    # Rows 297 and 298 are independent screenshots: quiz scores and perf.
    iq, eq = 40*Decimal('0.725'), 80*Decimal('0.825')
    assert (iq, eq) == (29, 66) and f'{(iq+eq)/120:.4f}' == '0.7917'
    requests, concurrent, seconds = 100, 5, Decimal('779.513')
    inp = Decimal('24.43')*requests
    out = Decimal('1738.19')*requests
    rates = [f'{requests/seconds:.4f}', f'{out/seconds:.3f}', f'{(inp+out)/seconds:.3f}']
    assert rates == ['0.1283', '222.984', '226.118']
    occupancy = requests*Decimal('38.2998')/seconds
    assert 4 < occupancy <= concurrent
    return dict(row297=dict(group_counts=[40, 80], implied_correct=[int(iq), int(eq)], weighted='0.7917'),
                row298=dict(success=requests, failed=0, parallel=concurrent, seconds=str(seconds),
                            implied_prompt=int(inp), implied_output=int(out), rates=rates,
                            mean_in_flight_if_same_window=f'{occupancy:.4f}'))


def tokenizer():
    report = read(HERE/'lengths.json')
    assert digest((D/(STEM+'-tokens.py')).read_bytes()) == report['script']
    tree = {x['path']: x for x in read(HERE/'tree.json')}
    ms = read(HERE/'ms.json')
    assert {item['path']: item['sha256'] for item in ms} == report['files']
    for name, expected in report['files'].items():
        raw = (HERE/name).read_bytes()
        e = tree[name]
        assert digest(raw) == expected and len(raw) == e['size']
        assert (digest(raw) == e['lfs']['oid'] if 'lfs' in e else blob(raw) == e['oid'])
    revision = 'bd8234fe5e0c09c48637a92abb0c797cb5fa0e73'
    base = ROOT/'.references/chatglm-primary-v1/hf/glm-4-9b-chat'
    assert read(base/'metadata.json')['sha'] == revision
    assert (base/'tokenization_chatglm.py').read_bytes() == (HERE/'tokenization_chatglm.py').read_bytes()
    assert report['lengths'][3] == dict(requested=64, raw=63, with_prefix=65)
    return dict(revision=revision, ms=ms, report=report, receipt=digest((HERE/'lengths.json').read_bytes()))


def throughput(code, lesson):
    for s in ['"hi" * (args.input_len - 1)', 'ignore_eos=True', 'max_new_tokens=max_output_len',
              'tokenizer.batch_decode(llm_outputs', 'total_num_tokens = sum(prompt_len + output_len',
              'requests = [(prompt, args.input_len, args.output_len)']:
        assert s in code
    for k, val in [('input-len', 64), ('output-len', 128), ('num-prompts', 25)]:
        assert lesson.count(f'--{k} {val}') == 2
    assert '--hf-max-batch-size 25' in lesson
    nominal = 64+128
    rates = [(Decimal(a), Decimal(b)) for a, b in re.findall(
        r'Throughput: ([\d.]+) requests/s, ([\d.]+) tokens/s', lesson)]
    assert rates == [(Decimal('7.41'), Decimal('1423.36')), (Decimal('3.40'), Decimal('652.15'))]
    for qps, tps in rates:
        assert f'{tps / nominal:.2f}' == str(qps)
    gain = [f'{(a/b-1)*100:.2f}%' for a, b in zip(*rates)]
    assert gain == ['117.94%', '118.26%'] and all(x in lesson for x in gain)
    # Synthetic counterexample for mixed output budgets in one HF batch.
    work = [(4, 8), (4, 12)]
    per_batch = max(o for _, o in work)
    nominal_pair = sum(i+o for i, o in work)
    budget_pair = sum(i+per_batch for i, _ in work)
    assert (nominal_pair, budget_pair) == (28, 32)
    return dict(requests=25, nominal_total=25*nominal, nominal_per_request=nominal,
                implied_seconds=[f'{25*nominal/b:.4f}' for _, b in rates], displayed_gain=gain,
                toy_nominal=nominal_pair, toy_if_full_batch_limit=budget_pair, actual_outputs_known=False)


def saved(book, j):
    cell = json.loads(book)['cells'][j]
    html, = [s for o in cell['outputs'] if '<td>' in (s := ''.join(o.get('data', {}).get('text/html', [])))]
    assert re.findall('<th>(.*?)</th>', html) == ['Step', 'Training Loss']
    return [[float(v) for v in re.findall('<td>(.*?)</td>', row)]
            for row in re.findall('<tr>(.*?)</tr>', html, re.S)]


def training(air, flash, chat):
    table = saved(air, 23)
    assert [x for x, _ in table] == list(range(2, 21, 2))
    assert [v for _, v in table] == [3.5372, 3.3838, 2.9459, 3.1131, 3.1668, 2.7497, 3.0005, 2.643, 2.9211, 3.1736]
    assert b'23/702' in air
    short = saved(flash, 9)
    assert short == [[10, 3.341679], [20, 3.111885], [30, 3.088572]]
    assert b'global_step=30' in flash
    assert chat[0] == chat[1] and b'global_step=932' in chat[0]
    old = saved(chat[0], 22)
    assert [step for step, _ in old] == list(range(50, 901, 50))
    return dict(air_matches_row300=table, flash=short, chat_table_rows=len(old),
                chat_identical_notebooks=digest(chat[0]), once_only=len(table)+len(short)+len(old))


def main():
    c = Corpus()
    docs = []
    for folder in ['GLM-4.5-Air', 'GLM-4.7-Flash', 'GLM-4']:
        names = sorted(p for repo, p in c.documents if repo == SELF and p.startswith('models/'+folder+'/')
                       and p.endswith(('.md', '.ipynb', '.py')))
        docs.append([c.document(SELF, p) for p in names])
    air, flash, chat = docs
    assert list(map(len, docs)) == [4, 4, 9]
    assert b'--ep-size 2' in flash[1] and b'--tp-size 8' in flash[1]
    samples = [(171, 249), (126, 349), (201, 532), (4, 10)]
    assert [f'{a/b:.1%}' for a, b in samples] == ['68.7%', '36.1%', '37.8%', '40.0%']
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert [item['representative'] for item in report['images']] == list(range(295, 317))
    loc = [p for item in report['images'] for p in item['locations']]
    assert len(loc) == 32 and sum(len(p['refs']) for p in loc) == 37
    assert len(report['sources']) == 31 and report['progress']['outside'] == 1697
    assert report['progress']['paths'] == 409
    report.update(script=digest(Path(__file__).read_bytes()), perf=evalscope(air[1].decode()),
                  row302=samples, tokenizer=tokenizer(), training=training(air[2], flash[2], [chat[4], chat[6]]),
                  offline=throughput(chat[8].decode(), chat[3].decode()), measured_speed=False,
                  loaded_weights=False, ran_training=False, sent_requests=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(len(loc), report['training']['once_only'], report['offline'], report['progress']['outside'])


if __name__ == '__main__':
    main()
