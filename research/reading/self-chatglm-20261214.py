"""Join the media table, offline tokenizer checks, source text, and pinned samples."""
import ast
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, MAN, ROOT, digest, read, rows, D

STEM = Path(__file__).stem
HERE = ROOT/'.references/chatglm-check-20261214'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl']
SELF = 'datawhalechina/self-llm'


def literal(text, name):
    block = re.search(r'(?ms)^ *'+name+r' = (\[\n.*?^ *\])', text)[1]
    return ast.literal_eval(block)


def examples(pipe, data):
    # Distinguish a count printed by a retriever from a relevance judgment.
    assert len(literal(pipe, 'tar_dir')) == 5
    assert "len(result['source_documents'])" in pipe
    assert len(literal(pipe, 'questions')) == 3
    assert 'chunk_size=500, chunk_overlap=150' in pipe
    assert 235+30+149 == 414 and 450-414-16 == 20
    # Only the fourth folder's total found, not its success count, is visible.
    tests = literal(pipe, 'test_questions')
    matches = [sum(x['instruction'] == q for x in data) for q in tests]
    assert matches == [51, 0, 0, 0]
    answers = Counter(digest(r['output'].encode()) for r in data if r['instruction'] == tests[0])
    visible = '1c449fb2f2866702aa920cf8aa541d91213fc7f9978b2cc99d36ce26687561c9'
    assert len(answers) == 2 and answers[visible] == 50
    # Transcribed values, no attempt to reconstruct or resample the missing random sequence.
    sd, avg = 28.709390780718422, 50.109
    implied = 1000*(sd**2+avg**2)
    assert abs(implied-3335141) < 1e-6 and f'{sd:.3f}' == '28.709'
    assert 2*Fraction(7, 2)+3 == 10
    return dict(row191=dict(visible_questions=2, listed_questions=3, returned=[4, 4]),
                row190=dict(documents=450, chunks=25768), row193=dict(exact_questions=matches,
                first_answer_sha256=visible, matching_pairs=answers[visible]),
                row197=dict(mean=avg, median=49.5, std=sd, implied_sum=round(avg*1000),
                            implied_sum_squares=round(implied), random_sequence_verified=False))


def main():
    c = Corpus()
    texts = {p: c.document(repo, p) for repo, p in c.documents
             if repo == SELF and p.startswith('models/ChatGLM/') and p.endswith(('.md', '.ipynb', '.py', '.txt'))}
    assert len(texts) == 13
    raw = c.document(SELF, 'dataset/huanhuan.json')
    pipe = texts['models/ChatGLM/Extra-ChatGLM3-6B-Pipeline.md'].decode('utf-8-sig')
    run, = [v for k, v in texts.items() if k.endswith('/run_gradio.py')]
    assert b'return_source_documents=True' in run and b'self.chain({"query": question})["result"]' in run
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert len(report['images']) == 28
    assert {r['row'] for r in rows(D/(STEM+'.jsonl'))} == set(range(185, 214))-{205}
    positions = [ref for item in report['images'] for loc in item['locations'] for ref in loc['refs']]
    assert len(positions) == 28 and sum(p['path'].endswith('Pipeline.md') for p in positions) == 20
    token = read(HERE/'checks.json')
    assert token['script'] == digest((D/(STEM+'-tokens.py')).read_bytes())
    for name, expected in token['files'].items():
        assert digest((ROOT/'.references'/name).read_bytes()) == expected
    assert token['lengths']['rows'] == len(json.loads(raw)) == 3729
    assert token['lengths']['notebook']['max_combined'] == 245
    assert token['lengths']['literal']['max_combined'] == 248
    assert token['lengths']['literal']['counts']['evaluation_differs'] == 3729
    assert token['lengths']['synthetic']['retained_targets'] == 0
    assert [len(v) for v in token['examples'][0]['routes']] == [10, 10, 7, 8]
    assert [[len(v) for v in e['marker']] for e in token['examples']] == [
        [5, 5, 1], [5, 1, 1], [6, 1, 1], [7, 7, 1]]
    assert report['progress']['outside'] == 1842
    report.update(script=digest(Path(__file__).read_bytes()), tokenizer=token, figures=examples(pipe, json.loads(raw)),
                  tokenizer_receipt=digest((HERE/'checks.json').read_bytes()), ran_notebook=False,
                  ran_model=False, ran_service=False, ran_interpreter_demo=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(len(positions), report['progress']['outside'], report['progress']['by_repository'])


if __name__ == '__main__':
    main()
