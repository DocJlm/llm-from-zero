"""Audit selected M2 tutorial evidence and recompute the six-subset score, without running packages."""
import json
from pathlib import Path
from decimal import Decimal
import ast
from fractions import Fraction
import zipfile
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read, verified, blob, anchors

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl', 'self-hunyuan3d-20261214-gif.jsonl',
                       'self-hunyuan3d-20261214.jsonl', 'self-internlm-20261214.jsonl',
                       'self-chat-history-20261214.jsonl', 'self-llama3-20261214.jsonl',
                       'self-minicpmo-20261214-video.jsonl', 'self-minicpmo-20261214.jsonl',
                       'self-minicpmo-lora-20261214.jsonl', 'self-minicpm-20261214.jsonl']



HERE = ROOT/'.references'/STEM
PINS = {
    'evalscope-1.1.1-py3-none-any.whl': 'f7794666b99c64d68c386f5c15c44a6d333890439738251ab5ed2c89ac527202',
    'bfcl_eval-2025.10.27.1-py3-none-any.whl': '520cdc0f517b7620737670c1af09fa5b0a040a4123fb133896b4256d86c1c213',
    'sglang-0.5.5-py3-none-any.whl': '3c57f135ec0a7a5cf6ae4ed5e0b231d7bf7e0fae588bbc1a881560f1c18db995',
    'evalscope-1.2.0-py3-none-any.whl': '880112c519893e0cbc3f96018f183f276ccc0d68594172ed5d04380a6d192a50'
}
PR = '252d02d304eafb90205405e4348814fe94a700d2'


def sources():
    files = {}
    codes = []
    for wheel,pin in PINS.items():
        name,version = wheel.split('-')[:2]
        meta = read(HERE/(name.replace('_','-')+'-'+version+'.json'))
        item, = [u for u in meta['urls'] if u['filename'] == wheel]
        assert item['digests']['sha256'] == pin == digest((HERE/wheel).read_bytes())
        with zipfile.ZipFile(HERE/wheel) as z:
            py = {p:z.read(p) for p in z.namelist() if p.endswith('.py')}
        codes.append(py)
        files[wheel] = dict(sha256=pin, url=item['url'], bytes=item['size'],
                            license_reported=meta['info']['license'].strip().splitlines()[0].strip())
    old, bfcl, sg, later = codes
    assert b"name='bfcl_v3'" in old['evalscope/benchmarks/bfcl/bfcl_adapter.py']
    assert not any(b'bfcl_v4' in t.lower() for t in old.values())
    ad = later['evalscope/benchmarks/bfcl/v4/bfcl_v4_adapter.py']
    assert b"name='bfcl_v4'" in ad and b'bfcl-eval==2025.10.27.1' in ad and b'compute_aggregate_subsets' in ad
    utils = later['evalscope/benchmarks/bfcl/v4/utils.py']
    body = next(n for n in ast.parse(utils).body if isinstance(n,ast.FunctionDef)
                and n.name == 'compute_aggregate_subsets')
    groups = {a.targets[0].id:ast.literal_eval(a.value) for a in ast.walk(body)
              if isinstance(a,ast.Assign) and isinstance(a.targets[0],ast.Name) and isinstance(a.value,ast.List)}
    weights, = [ast.literal_eval(k.value) for k in ast.walk(body) if isinstance(k,ast.keyword) and k.arg=='weights']
    assert weights == [40,30,10,10,10]
    assert groups['overall_subsets'] == ['agentic','multi_turn','non_live','live','hallucination']
    assert b'if subset_name in subset_dict and subset_dict[subset_name].num > 0' in utils
    report = later['evalscope/report/report.py']
    comb = later['evalscope/report/combinator.py']
    assert b'keep_num: int = 4' in report and b'self.score = normalize_score(self.score)' in report
    assert b'sum(scores) / len(scores) if scores else 0' in comb and b'valid_weights.append(weight)' in comb
    helper = bfcl['bfcl_eval/eval_checker/eval_runner_helper.py']
    assert b'[10, 10, 10, 30, 40]' in helper and b'"display_accuracy": "N/A"' in helper
    server = sg['sglang/srt/server_args.py']
    for flag in (b'--context-length', b'--tp-size', b'--ep-size', b'--mem-fraction-static'):
        assert flag in server
    assert not any(b'--max-model-len' in t for p,t in sg.items() if p.startswith('sglang/srt/'))
    assert b'minimax-append-think' in sg['sglang/srt/parser/reasoning_parser.py']
    assert b'minimax-m2' in sg['sglang/srt/function_call/function_call_parser.py']
    assert b'correction_bias=self.e_score_correction_bias' in sg['sglang/srt/models/minimax_m2.py']
    assert b'topk_weights = scores.gather(1, topk_ids)' in sg['sglang/srt/layers/moe/topk.py']
    pr = (HERE/'modeling_minimax_m2.py').read_bytes()
    assert blob(pr) == '9129465382815d60c331b0a36efa387c8a531e87'
    for token in (b'routing_weights + e_score_correction_bias', b'routing_weights.gather(1, top_k_index)',
                  b'top_k_weights /= top_k_weights.sum', b'hidden_states *= torch.empty_like(hidden_states).uniform_'):
        assert token in pr
    files['modeling_minimax_m2.py'] = dict(commit=PR,sha256=digest(pr),blob=blob(pr))
    return files, groups, weights


def score(text, groups, weights):
    rows = {}
    for line in text.splitlines():
        if line.startswith('| MiniMax-M2'):
            _,bench,metric,subset,n,value,_ = [s.strip() for s in line.strip('|').split('|')]
            rows[bench,subset] = int(n),Decimal(value)
    six = {}
    for (bench,subset),(n,value) in rows.items():
        if bench=='bfcl_v4' and subset.islower():
            assert n == 3
            hits, = [i for i in range(n+1) if Decimal(str(round(i/n,4)))==value]
            six[subset] = hits
    assert len(six)==6 and sum(six.values())==13
    assert groups['simple_subsets'] == ['simple_python','simple_java','simple_javascript']
    assert groups['non_live_subsets'] == ['simple_ast','multiple','parallel','parallel_multiple']
    # Reproduce the report arithmetic, without importing upstream packages.
    scores = {k:round(n/3,4) for k,n in six.items()}
    for dest, key in [('simple_ast','simple_subsets'), ('non_live','non_live_subsets')]:
        values = [scores[k] for k in groups[key]]
        scores[dest] = round(sum(values)/len(values),4)
    contributions = [scores.get(k,0)*(w/sum(weights)) for k,w in zip(groups['overall_subsets'],weights)]
    overall = round(sum(contributions),4)
    assert rows['bfcl_v4','NON_LIVE'] == (18, Decimal(str(scores['non_live'])))
    assert rows['bfcl_v4','OVERALL'] == (18, Decimal(str(overall)))
    exact = (Fraction(5,9)+1+1+Fraction(2,3))/4
    assert exact == Fraction(29,36) and scores['non_live']==.8055 and overall==.0806
    assert rows['iquiz','IQ'] == (40,Decimal('0.825')) and rows['iquiz','EQ'] == (80,Decimal('0.6375'))
    assert rows['iquiz','OVERALL'] == (120,Decimal(33+51)/120)
    assert rows['aime25','AIME2025-I'] == (5,1) and rows['live_code_bench','release_latest'] == (10,0)
    lines = text.splitlines()
    assert lines[153].rstrip().endswith('/MiniMax-M2') and lines[154].strip() == '--limit 10'
    return dict(implied_hits=six, flat=str(Fraction(13,18)), exact_grouped=str(exact), stages=scores,
                weight_order=groups['overall_subsets'], percentages=weights, contribution=contributions,
                reproduced_overall=overall, observed_items=18, observed_weight_percent=10)


def main():
    c = Corpus()
    docs = {int(Path(p).name[0]):(p,c.document(repo,p)) for repo,p in c.documents
            if repo==SELF and p.startswith('models/MiniMax-M2/') and p.endswith('.md')}
    assert len(docs)==4
    vp,vb = docs[2]
    target = c.media[568]['path']
    assert not list(anchors(vb,vp,target))
    alias, = anchors(vb,vp,target.replace('vllm','vLLM'))
    assert alias['line']==5 and not c.media[568].get('source_references')
    old = []
    for i,j in [(570,3),(571,3),(573,4)]:
        row = c.media[i]
        ref, = anchors(*reversed(docs[j]),row['path'])
        old.append(dict(row=i,sha256=digest(verified(row)),ref=ref))
    assert b'42028' in docs[1][1] and b'sglang==0.5.5' in docs[3][1]
    assert b'evalscope==1.1.1' in docs[4][1] and b'bfcl-eval==2025.10.27.1' in docs[4][1]
    files, groups, weights = sources()
    results = score(docs[4][1].decode('utf-8-sig'), groups, weights)
    report = c.review(STEM+'.jsonl',PREVIOUS)
    assert report['progress']['paths']==641 and report['progress']['outside']==1465
    assert [t['representative'] for t in report['images']]==[568,569,572]
    report.update(script=digest(Path(__file__).read_bytes()), sources_checked=files, case_difference=alias,
                  earlier=old, reported_values_reconstructed=results,
                  screenshot_mib=dict(boards=8, used_each=89049, capacity_each=97887, process_each=89038))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(results, report['progress']['by_repository'][SELF])


if __name__=='__main__':
    main()
