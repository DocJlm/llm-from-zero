"""Check recorded marker spans and run both hand-written patches against both suffixes."""
import ast
from collections import Counter
import json
from run import HERE, inspect

cases = json.loads((HERE/'cases.json').read_bytes())
rows = json.loads((HERE/'encodings.json').read_bytes())
assert len(rows)==8
verified = Counter()
for model,native in [('santacoder','-'),('starcoder2-3b','_')]:
    for case in cases:
        for delimiter in ('-','_'):
            row = inspect(model,case['id'],delimiter)
            marks = [f'<fim{delimiter}{part}>' for part in ('prefix','suffix','middle')]
            assert row['text']==marks[0]+case['prefix']+marks[1]+case['suffix']+marks[2]
            assert row['native']==(native==delimiter)
            assert len(row['ids'])==len(row['pieces'])==len(row['offsets'])
            for expected,m in zip(marks,row['markers'],strict=True):
                indexes = m['positions']
                assert indexes and indexes==list(range(indexes[0],indexes[-1]+1))
                assert m['ids']==[row['ids'][j] for j in indexes]
                start=row['text'].index(expected)
                end=start+len(expected)
                assert expected==m['text']
                assert indexes==[j for j,(a,b) in enumerate(row['offsets']) if a<end and b>start]
                if row['native']:
                    assert row['pieces'][indexes[0]]==expected and row['offsets'][indexes[0]]==[start,end]
                assert (len(indexes)==1)==row['native']
            verified['inputs']+=1
assert cases[0]['prefix']==cases[1]['prefix']
for case in cases:
    for patch in cases:
        # Both sources are the original toy function fragments shipped with this experiment.
        program = case['prefix']+patch['middle']+case['suffix']
        tree = ast.parse(program)
        assert len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef)
        scope={'__builtins__':{'max':max}}
        exec(compile(tree,'<cup exercise>','exec'),scope)
        for cups,broken,wanted in case['tests']:
            try:
                actual=scope['remaining'](cups,broken)
            except NameError as error:
                assert case['id']!=patch['id'] and error.name in ('count','balance')
                verified['wrong_patch_name_errors']+=1
            else:
                assert case['id']==patch['id'] and json.loads(json.dumps(actual))==wanted
                verified['correct_patch_outputs']+=1
assert verified=={'inputs':8,'wrong_patch_name_errors':6,'correct_patch_outputs':6}
print(json.dumps(verified))
