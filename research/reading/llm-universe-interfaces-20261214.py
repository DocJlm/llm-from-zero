"""Run historical request builders with in-memory responses. No imports from notebooks."""
import ast
from collections import defaultdict
import inspect
import json
from pathlib import Path
from types import SimpleNamespace as Object

from systems_image_batch import ImageBatch
import systems_detached_media as cache
from systems_media_evidence import digest

REPO = 'datawhalechina/llm-universe'
PRIOR = '88627d77ae9f2211abd502b8e08234a9eb1538dd244d624adeed2a7646b7c828'


def definitions(source):
    nodes = [n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)]
    assert nodes[-1].name=='get_completion'
    assert all(not fn.decorator_list and all(isinstance(v,ast.Constant) for v in fn.args.defaults)
               for fn in nodes)
    return ast.Module(body=nodes,type_ignores=[])


def probes(source, notebook):
    cells = json.loads(notebook)['cells']
    lines = source.splitlines()
    observed = []
    empty = False
    def create(**kw):
        assert kw['messages']==[dict(role='user',content='甲')]
        observed.append(kw['temperature'])
        return Object(choices=[] if empty else [Object(message=Object(content='已答'))])
    def qianfan(**kw):
        assert kw['messages']==[dict(role='user',content='甲')]
        observed.append(kw['temperature'])
        return {} if empty else {'result':'已答'}
    def spark(**kw):
        assert not kw['streaming']
        observed.append(kw['temperature'])
        def generate(groups,**opts):
            assert groups==[[dict(role='user',content='甲')]]
            return Object(generations=[] if empty else [[Object(text='已答')]])
        return Object(generate=generate)
    ns = dict(client=Object(chat=Object(completions=Object(create=create))),
              qianfan=Object(ChatCompletion=lambda:Object(do=qianfan)),
              os=Object(environ=defaultdict(lambda:'placeholder')),
              ChatSparkLLM=spark,ChatMessage=dict,ChunkPrintHandler=object)
    tests = []
    for i,(start,end) in zip([15,26,40,50,59],[(223,250),(328,357),(471,541),(606,635),(706,722)]):
        md = definitions('\n'.join(lines[start-1:end]))
        nb = definitions(''.join(cells[i]['source']))
        # Ignore line numbers and docstrings. Compare the code actually invoked.
        for tree in (md,nb):
            for fn in tree.body:
                if ast.get_docstring(fn) is not None:
                    fn.body.pop(0)
        same = ast.dump(md)==ast.dump(nb)
        outcomes = []
        for tree in (md,nb):
            exec(compile(tree,'fixed-helpers','exec'),ns)
            complete = ns['get_completion']
            parameters = inspect.signature(complete).parameters
            results = []
            for empty in [False,True]:
                try:
                    result = complete('甲')
                    result = result.generations[0][0].text if i==40 else result
                    results.append(result)
                except (IndexError,KeyError) as exc:
                    results.append(type(exc).__name__)
            assert results[0]=='已答'
            outcomes.append(dict(default_model=parameters['model'].default,
                                 accepts_temperature='temperature' in parameters,
                                 sent_temperature=observed[-2:],if_empty=results[1]))
        assert outcomes[0]==outcomes[1]
        tests.append(dict(cell=i,start=start,end=end,same_executable_ast=same,**outcomes[0]))
    assert len(observed)==20
    assert [r['if_empty'] for r in tests]==['generate answer error','KeyError','IndexError',
                                            'generate answer error','IndexError']
    try:
        ns['get_completion']('甲',temperature=.2)
    except TypeError as exc:
        assert 'temperature' in str(exc)
    else:
        raise AssertionError('last definition accepted a removed argument')
    assert len(observed)==20
    return dict(cases=tests,stand_in_calls=len(observed),last_temperature='TypeError',network_calls=0)


if __name__=='__main__':
    with cache.detached():
        batch = ImageBatch(__file__,'llm-universe-environments-20261214',PRIOR,
                           [*range(1398,1416),*range(1533,1551)],repo=REPO)
        for i in range(1398,1416):
            a,b = [batch.corpus.media[j] for j in (i,i+135)]
            assert Path(a['path']).name==Path(b['path']).name
            assert (a['blob_sha']==b['blob_sha'])==(i<1413)
        md = batch.document(r'docs/C2/C2\.md')
        nb = batch.document(r'notebook/C2 .*/C2\.ipynb')
        proof = probes(md,nb)
        proof.update(cache=digest(Path(cache.__file__).read_bytes()),limited_to_blurred_strip=[1412,1547])
        batch.finish(proof,expected_unique=21)
