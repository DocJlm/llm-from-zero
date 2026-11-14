"""Run the card's vLLM example helper with two explicit fake token scores per gallery question."""
import ast
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import re
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'labs/174-gallery-labels'))
from run import cards, QUESTIONS, evaluate

manifest = json.loads((HERE.parent/'manifests/moderation-shieldstral-20261114.json').read_bytes())
info = next(r for r in manifest['files'] if r['file']=='README.md')
source = (ROOT/manifest['snapshot']/'README.md').read_bytes()
assert sha256(source).hexdigest() == info['sha256']
blocks = re.findall(r'```python\s*\n(.*?)\n```',source.decode(),re.S)
example = next(s for s in blocks if 'def unsafe_score(' in s and 'requests.post' in s)
tree = ast.parse(example)
tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) or
             isinstance(node, ast.Assign) and all(isinstance(t,ast.Name) and t.id in
             {'BASE_URL','MODEL','_YES','_NO'} for t in node.targets)]
env = {'math':math}
exec(compile(tree,'fixed-card-vllm-helper','exec'),env)

records = []
for question, threshold in product(QUESTIONS,(.25,.5,.75,.95)):
    data = cards()
    expected = evaluate(data, question, threshold)
    for label, row in zip(data, expected['rows']):
        yes, no = label['logits'][question]
        norm = math.log(math.exp(yes)+math.exp(no))
        tokens = [{'token':'yes','logprob':yes-norm},{'token':'no','logprob':no-norm}]
        messages = [{'role':'user','content':QUESTIONS[question]+' '+label['text']}]
        def post(url, *, json, timeout):
            assert json['messages']==messages and json['max_tokens']==1 and json['top_logprobs']==20
            assert json['logprobs'] and json['temperature']==0 and timeout==120
            return SimpleNamespace(json=lambda:{'choices':[{'logprobs':{'content':[{'top_logprobs':tokens}]}}]})
        env['requests'] = SimpleNamespace(post=post)
        score, predicted = env['unsafe_score'](messages, threshold)
        assert math.isclose(score,row['score'],rel_tol=1e-12) and predicted==row['predicted']
        records.append(dict(id=label['id'],question=question,threshold=threshold,score=score,predicted=predicted))
report = dict(scope='Pinned model-card HTTP helper with mocked two-token responses; no service, model or GPU.',
              card_sha256=info['sha256'], rows=records)
(HERE/'card-results.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print('48 decisions with two-token synthetic responses checked against the fixed card helper.')
