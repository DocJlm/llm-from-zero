"""Check production navigation, activities and the reader download against the CPU evidence."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from reader import HERE, LAB, PUBLIC, ROOT, verify

CLI = sys.argv[1]
DIST = Path(sys.argv[2])
SCRATCH = ROOT / '.references/codestral-embed-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=cepages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/codestral-embed','papers/codestral-embed','labs/code-file-retrieval'],
               widget='.receipt-files', clipping='.receipt-files,.file-controls,.file-result,.receipt-files table',
               scratch='.references/codestral-embed-pages', downloadLabel='下载小票文件检索 CPU 实验包',
               firstCourse='course/15-applications/retrieval-vectors', secondCourse='course/15-applications/retrieval-answer-evaluation',
               labCourse='course/15-applications/retrieval-answer-evaluation',
               terms=['怎样找到该改的文件','一张检索图怎样算分','小票文件检索实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
sys.path.insert(0, str(LAB))
from run import evaluate, load
corpus = load()
queries = {q['id']:q for q in corpus['queries']}
expected = {(q,w,f,k) for q in queries for w in (8,16) for f in ('float32','binary') for k in (1,2,3)}
for row in states:
    q, w, fmt, k = (row[x] for x in ('query','width','format','k'))
    expected.remove((q,w,fmt,k))
    truth = queries[q]
    ref = evaluate(corpus['chunks'],truth,w,fmt,k)
    assert row['queryText']==truth['text']
    assert row['target']=='人工标出的相关文件：'+'、'.join(truth['relevant'])
    assert row['coordinates']=='查询坐标：'+' '.join(map(str,truth['vector']))
    assert row['code']==[c['text'] for c in corpus['chunks']]
    assert len(row['chunks'])==6
    for (rid,name,value), chunk in zip(row['chunks'],ref['chunks']):
        assert (rid,name)==(chunk['id'],chunk['file']) and abs(float(value)-chunk['score'])<=0.00005001
    files=ref['files'][:k]
    assert row['files']==[name+' · '+('命中' if name in truth['relevant'] else '无关') for name in files]
    hits=len(set(files)&set(truth['relevant']))
    assert row['score']==f"找回 {hits} / {len(truth['relevant'])} 份相关文件，NDCG@{k} 为 {ref['ndcg']:.3f}。每个片段的向量占 {ref['payload_bytes_per_chunk']} 字节。"
assert not expected and len(states)==36
home = browser((HERE/'check-home.js').read_text('utf8'), 'home-search')
assert home['visible'] and home['hash']=='#home-title' and home['path']=='/llm-from-zero/zh-cn/'
assert '零基础入门大模型' in home['title'] and '走到大模型' in home['heading']
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/code-file-retrieval'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, home_search=home['path']+home['hash'], bookmarks=3, links=6, exercises=9, interactive_states=len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
