"""Check two separate exercise entry points without installing packages, launching workers or collecting tests."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import ast
import json
import subprocess
import sys
import tomllib

SELF=Path(__file__).resolve()
sys.path.insert(0,str(SELF.parent))
source=import_module('diy-systems-20261226')
METADATA='cs336_systems/__init__.py'
ADAPTER='tests/adapters.py'
TESTS=['test_attention','test_ddp','test_ddp_individual_parameters','test_sharded_optimizer']


def check_metadata(inputs):
    doc=tomllib.loads(inputs['pyproject.toml'].decode())
    project=doc['project']
    assert project['name']=='assignment2-system' and project['version']=='0.1.0'
    assert doc['tool']['setuptools']['packages']['find']['where']==['src']
    assert source.sha(inputs[METADATA])=='5aa147fa196459ea7e80bffb47932cdf8f4f6b885a6a64d320c24f022dc56bef'
    probe="""import sys,importlib.metadata
sys.path.insert(0,sys.argv[1])
try:
    import cs336_systems as module
except importlib.metadata.PackageNotFoundError as e:
    assert e.name=='cs336-systems'
    print('PackageNotFoundError')
else:
    print(module.__version__)
"""
    results=[]
    for extra in (False,True):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            mod=folder/METADATA
            mod.parent.mkdir()
            mod.write_bytes(inputs[METADATA])
            # Deliberately minimal, artificial .dist-info data. Neither project is actually installed.
            pairs=[(project['name'],project['version'])]
            if extra:
                pairs.append(('cs336-systems','9.8.7'))
            for name,number in pairs:
                meta=folder/(name.replace('-','_')+'-'+number+'.dist-info')
                meta.mkdir()
                (meta/'METADATA').write_bytes(f'Metadata-Version: 2.1\nName: {name}\nVersion: {number}\n'.encode())
            output=subprocess.check_output([sys.executable,'-I','-S','-B','-X','utf8','-c',probe,tmp],
                                           cwd=folder,timeout=20).decode().strip()
            results.append(dict(synthetic_metadata=pairs,observed=output))
    assert [r['observed'] for r in results]==['PackageNotFoundError','9.8.7']
    return results


def check_adapters(inputs):
    import torch
    assert torch.__version__.startswith('2.9.1')
    assert source.sha(inputs[ADAPTER])=='48a8c73c2aceb5d8840a437d1d5bebf1b1b53c35f984a3c3779322d005ec9cc4'
    definitions={x.name:x for x in ast.parse(inputs[ADAPTER]).body if isinstance(x,ast.FunctionDef)}
    assert len(definitions)==8
    functions={'__name__':'checked_exercise_adapters'}
    exec(compile(inputs[ADAPTER],ADAPTER,'exec'),functions)
    records={}
    for name,node in definitions.items():
        assert len(node.body)==2 and ast.get_docstring(node)
        stop=node.body[-1]
        assert isinstance(stop,ast.Raise) and stop.exc.id=='NotImplementedError'
        try:
            functions[name](*(None for arg in node.args.args))
        except NotImplementedError as e:
            point=e.__traceback__.tb_next
            assert point.tb_frame.f_code.co_filename==ADAPTER and point.tb_lineno==stop.lineno
            records[name]=dict(raise_line=stop.lineno,uses=[])
        else:
            raise AssertionError(name)
    for key in TESTS:
        tree=ast.parse(inputs['tests/'+key+'.py'])
        imported={alias.name for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.module=='adapters'
                  and n.level==1 for alias in n.names}
        reached=set()
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in imported:
                reached.add(n.func.id)
                records[n.func.id]['uses'].append([key,n.lineno])
        assert reached and imported==reached
    assert all(r['uses'] for r in records.values()) and sum(len(r['uses']) for r in records.values())==10
    return records


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--record']):
        raise SystemExit('Optional --record for first capture')
    files=[METADATA,'pyproject.toml',ADAPTER]+['tests/'+name+'.py' for name in TESTS]
    inputs={n:source.source(n) for n in files}
    meta=check_metadata(inputs)
    hooks=check_adapters(inputs)
    receipt=dict(repository=source.PROJECT,commit=source.PIN,script=source.sha(SELF.read_bytes()),
                 helper=source.sha(source.SELF.read_bytes()),python=list(sys.version_info[:3]),
                 torch=sys.modules['torch'].__version__,files={k:source.provenance(v) for k,v in inputs.items()},
                 metadata=meta,adapters=hooks,installed=False,ran_upstream_tests=False,workers=0)
    dest=source.MAN/(SELF.stem+'.json')
    raw=(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode()
    if sys.argv[1:]:
        dest.write_bytes(raw)
    else:
        assert dest.read_bytes()==raw
    print([r['observed'] for r in meta],len(hooks),sum(len(x['uses']) for x in hooks.values()))
