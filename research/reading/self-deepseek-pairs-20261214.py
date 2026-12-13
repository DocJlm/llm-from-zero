"""Verify source anchors and recompute statistics from saved tables without running notebooks."""
import ast
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, read, rows

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl']
HERE = ROOT/'.references/r1-template-check-20261214'
MODEL = ROOT/'.references/r1-distill-geometry/Qwen-7B'
HF = '916b56a44061fd5cd7d6a8fb632557ed4f724f60'
MS = '5b24680990be454d51e057f1b0019ae86352d15f'


def src(cell):
    return ''.join(cell['source'])


def table(cell):
    html, = [h for o in cell['outputs'] if '<td>' in (h := ''.join(o.get('data', {}).get('text/html', [])))]
    names = re.findall('<th>(.*?)</th>', html)
    assert len(names) == len(set(names))
    return [dict(zip(names, map(float, re.findall('<td>(.*?)</td>', tr)), strict=True))
            for tr in re.findall('<tr>(.*?)</tr>', html, re.S)]


def coder(texts, cells):
    server = texts['01'].split('@app.post', 1)[1].split('return answer', 1)[0]
    output = re.search(r'answer = (\{[^}]+\})', server)[1]
    keys = [k.value for k in ast.parse(output, mode='eval').body.keys]
    assert keys == ['response', 'status', 'time'] and 'history' not in server
    assert 'get(\'prompt\')' in server and '"history": [' in texts['01']
    assert 'Index-1.9B-chat LLM' in texts['03'] and 'st.title("💬 DeepSeek-Coder-V2-Lite-Instruct")' in texts['03']
    assert len(cells) == 26 and 'logging_steps=10' in src(cells[21])
    stats = table(cells[23])
    assert stats == [{'Step': 10, 'Training Loss': 9.1272}, {'Step': 20, 'Training Loss': 8.5629}]
    assert '24/932' in str(cells[23]['outputs'])
    return dict(keys=keys, history_in_screenshot=True, progress_shown=[24, 932], training_table=stats,
                row222_displayed_mib=[17428, 19984], row222_total_mib=17428+19984)


def grpo(md, cells):
    assert len(cells) == 59 and 'DeepSeek-R1-0528-Qwen3-8B' in src(cells[2])
    assert 'max_steps = 100' in md and '400个step' in md and 'max_steps = 100' in src(cells[38])
    assert 'max_seq_length = 1024' in src(cells[2]) and '0.9' in src(cells[36])
    assert 'Max Length =  180' in str(cells[36]['outputs'])
    assert 'max_prompt_length = maximum_length + 1' in src(cells[38])
    assert 'max_completion_length = max_seq_length - max_prompt_length' in src(cells[38])
    assert 'match_numbers.search(r)' in src(cells[34]) and '3.5 if guess == true_answer else -1.5' in src(cells[34])
    pattern = r'.*?[\s]{0,}([-]?[\d\.\,]{1,})'
    assert pattern in src(cells[28])
    # Only test our own strings with the pinned pattern. No upstream Python is executed.
    control = []
    for sample in ['开头 12，最终 5', '开头 5，最终 12']:
        first = int(re.search(pattern, sample, re.MULTILINE | re.DOTALL)[1])
        control.append(dict(first=first, expected=12, numeric_component=3.5 if first == 12 else -1.5))
    assert [x['numeric_component'] for x in control] == [3.5, -1.5]
    data = table(cells[40])
    assert [r['Step'] for r in data] == list(range(1, 101)) and len(data[0]) == 22
    key = lambda name: 'rewards / '+name+' / mean'
    components = [key(k) for k in ['match_format_exactly', 'match_format_approximately', 'check_answer',
                                    'check_numbers', 'format_and_language_reward_func']]
    length = 1024-(180+1)
    constants = {'Training Loss': 0, 'completions / clipped_ratio': 1,
                 components[0]: 0, components[1]: -0.5, components[2]: -2}
    for name in ['mean', 'min', 'max']:
        constants[f'completions / {name}_length'] = length
        constants[f'completions / {name}_terminated_length'] = 0
    for r in data:
        assert all(r[k] == v for k, v in constants.items())
        assert sum(r[k] for k in components) == r['reward']
    positive = sum(r['reward'] > 0 for r in data)
    flat = sum(r['reward_std'] == 0 for r in data)
    assert (positive, flat) == (39, 38)
    best, = [r for r in data if r['reward'] == max(v['reward'] for v in data)]
    numeric, = [r for r in data if r[components[3]] == max(v[components[3]] for v in data)]
    assert best['Step'] == 81 and best['reward'] == 4.25 and numeric['Step'] == 58
    summary = ''.join(cells[40]['outputs'][-1]['data']['text/plain'])
    loss = float(re.search(r"'train_loss': ([\de.+-]+)", summary)[1])
    assert 'global_step=100' in summary and loss == 7.181387914911853e-07
    return dict(rows=len(data), columns=len(data[0]), fixed_values=constants, overall_loss=loss,
                positive_reward_rows=positive, zero_reward_std_rows=flat, table_mean=sum(
                    r['reward'] for r in data)/len(data), components=components, best_reward=best,
                best_numeric=numeric, first_match_control=control)


def inputs(texts):
    for name in ['01', '02', '03']:
        code = texts[name]
        for marker in ('transformers==4.48.2', 'apply_chat_template(', 'tokenize=False', 'add_generation_prompt=True',
                       'tokenizer([input_ids]', 'output_ids[len(input_ids):]', 'skip_special_tokens=True',
                       "re.compile(r'<think>(.*?)</think>(.*)', re.DOTALL)", 'pattern.search(text)',
                       'answer_content = text.strip()', "revision='master'"):
            assert marker in code, (name, marker)
        assert ('use_fast=False' in code) == (name in ['01', '02'])
    offline = texts['04']
    for marker in ('vllm==0.7.1', 'stop_token_ids = [151329, 151336, 151338]',
                   'think_content, answer_content = generated_text.split(r"</think>")',
                   'max_tokens=8192', 'max_model_len=2048', 'autodl-temp/', 'autodl-tmp/'):
        assert marker in offline
    check = read(HERE/'checks.json')
    assert check['script'] == digest((D/(STEM+'-tokens.py')).read_bytes())
    assert read(MODEL/'model.json')['sha'] == HF
    assert digest((MODEL/'config.json').read_bytes()) == '8290d3c1e385e2616572eb6926f7e2745f901d1c13da95970326a8a73f6c379c'
    config = read(MODEL/'config.json')
    assert config['bos_token_id'] == config['eos_token_id'] == check['eos'] == 151643
    assert check['bos'] == 151646
    tree = {x['path']: x for x in read(HERE/'tree.json')}
    for name, expected in check['files'].items():
        raw = (HERE/name).read_bytes()
        assert digest(raw) == expected and blob(raw) == tree[name]['oid'] and len(raw) == tree[name]['size']
    assert [len(c['default_reencode']) for c in check['cases']] == [10, 10, 12]
    assert check['tests']['two_closes']['unpack_error'] and not check['tests']['close_only']['regex_hit']
    return dict(tokenizer=check, tokenizer_receipt=digest((HERE/'checks.json').read_bytes()),
                hf=HF, matching_modelscope_at_acquisition=MS, hf_tree_sha256=digest((HERE/'tree.json').read_bytes()),
                config_bos=config['bos_token_id'], config_eos=config['eos_token_id'])


def load(c, folder):
    prefix = 'models/'+folder+'/'
    docs = {p: c.document(repo, p) for repo, p in c.documents
            if repo == SELF and p.startswith(prefix) and p.endswith(('.md', '.ipynb'))}
    nb, = [json.loads(raw)['cells'] for p, raw in docs.items() if p.endswith('.ipynb')]
    return {Path(p).name[:2]: raw.decode('utf-8-sig') for p, raw in docs.items() if p.endswith('.md')}, nb


def main():
    c = Corpus()
    ct, cn = load(c, 'DeepSeek-Coder-V2')
    rt, rn = load(c, 'DeepSeek-R1-Distill-Qwen')
    assert len(ct) == 4 and len(rt) == 6
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['images']) == 30 and len(report['sources']) == 34
    assert [item['representative'] for item in report['images']] == list(range(214, 244))
    locations = [loc for item in report['images'] for loc in item['locations']]
    assert len(locations) == 57 and sum(len(loc['refs']) for loc in locations) == 55
    assert sum(not loc['refs'] for loc in locations) == 12
    assert report['progress']['paths'] == 321 and report['progress']['outside'] == 1785
    report.update(script=digest(Path(__file__).read_bytes()), coder=coder(ct, cn),
                  grpo=grpo(rt['05'], rn), **inputs(rt), ran_notebooks=False, ran_inference=False,
                  ran_vllm=False, ran_training=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(len(locations), len(report['sources']), report['progress']['outside'], report['grpo']['positive_reward_rows'])


if __name__ == '__main__':
    main()
