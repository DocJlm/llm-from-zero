"""Compare configuration examples and record source locations, without running the upstream scripts."""
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import shlex

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
M = ROOT / 'research/manifests'
SRC = ROOT / '.references/datawhalechina/happy-llm'
MAN = json.loads((M/'datawhalechina--happy-llm.json').read_bytes())
TAG = '1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96'
CH = 'docs/chapter8/'
FILES = {r['path']:r for r in MAN['files']}
checked = {}


def text(relative):
    name = CH + relative
    data = (SRC/name).read_bytes()
    h = sha256(data).hexdigest()
    assert MAN['commit'] == TAG and len(data) == FILES[name]['bytes']
    assert sha1(f'blob {len(data)}\0'.encode()+data).hexdigest() == FILES[name]['blob_sha']
    assert h == FILES[name].get('sha256',h)
    s = data.decode('utf-8')
    checked[relative] = dict(sha256=h,lines=len(s.splitlines()))
    return s


def commands(s):
    # Parse the fixed examples as data only. No shell commands are evaluated.
    for i,line in enumerate(s.splitlines()):
        if not line.startswith('python '+CH):
            continue
        y = s.splitlines()
        j = i
        while y[j].endswith('\\'):
            j += 1
        raw = ' '.join(t.removesuffix('\\') for t in y[i:j+1])
        tokens = shlex.split(raw)
        assert len(tokens)%2==0 and all(k.startswith('--') for k in tokens[2::2])
        params = dict(zip(tokens[2::2],tokens[3::2],strict=True))
        assert len(params)*2+2==len(tokens)
        yield tokens[1].removeprefix(CH),[i+1,j+1],params


def inspect(name, params):
    body = text(name)
    code = ast.parse(body)
    defaults = {}
    sites = []
    for node in ast.walk(code):
        if not isinstance(node,ast.Call):
            continue
        head = ast.unparse(node.func)
        if head.endswith('.add_argument') and node.args and isinstance(node.args[0],ast.Constant):
            arg = node.args[0].value
            if arg in ('--batch-size','--group-size','--max-tokens','--sampler-refresh-steps'):
                value, = [p.value for p in node.keywords if p.arg=='default']
                defaults[arg] = [ast.literal_eval(value),node.lineno]
        if head.split('.')[-1] in ['save_weights_and_get_sampling_client_async','sample_async','gather',
                'forward_backward_async','optim_step_async','save_weights_and_get_sampling_client',
                'sample','forward_backward','optim_step']:
            sites.append([node.lineno,head])
    doc = ast.get_docstring(code)
    _,_,demo = next(commands(doc))
    keys = ['--batch-size','--group-size','--max-tokens']
    assert all(k in defaults for k in keys)
    n,g,limit = [int(params[k]) for k in keys]
    assert params['--steps']=='1' and limit==512 and '--all-data' not in params
    return dict(requested=n*g,token_limit=n*g*limit,step_example=[n,g,limit],defaults=defaults,
                header_example=[int(demo[k]) for k in keys],sites=sorted(sites))


def run():
    chapter = text('第八章 大模型强化学习.md')
    chapter_cmds = {k:(a,b) for k,a,b in commands(chapter) if k.endswith(('-sync.py','-async.py')) and
                     k.split('/')[0] in ('grpo','opd')}
    assert len(chapter_cmds)==4
    assert 'pytrio==0.2.6' in text('requirements.txt').splitlines()
    main = {}
    tools = {}
    for i,kind in enumerate(('grpo','opd','search-r1','retool'),1):
        doc = text(kind+'/README.md')
        section = '8.'+str(i)
        assert re.search(r'^## '+re.escape(section)+r' ',chapter,re.M) and section in doc
        examples = list(commands(doc))
        if i<=2:
            assert len(examples)==2
            for path,lines,params in examples:
                here,stated = chapter_cmds[path]
                assert params==stated
                main[path]=dict(readme_lines=lines,chapter_lines=here,**inspect(path,params))
        else:
            train, = [(p,ls,q) for p,ls,q in examples if p==kind+'/train.py']
            path,lines,q = train
            tool = 'search' if i==3 else 'code'
            flag = '--max-'+tool+'-calls'
            cap = '--search-concurrency' if i==3 else '--sandbox-workers'
            script,loop = text(path),text(kind+'/rollout.py')
            assert 'args.'+cap[2:].replace('-','_') in script
            assert tool+'_calls < config.max_'+tool+'_calls' in loop
            assert tool+'_calls += 1' in loop and 'len(trajectory.turns) < config.max_assistant_turns' in loop
            assert 'len(response.sequences) != config.group_size' in loop
            n,g,maximum,workers = [int(q[f]) for f in ('--questions-per-batch','--group-size',flag,cap)]
            tools[path]=dict(readme_lines=lines,branches=n*g,trajectory_call_cap=maximum,
                             total_cap=n*g*maximum,worker_parameter=cap,workers=workers)
    assert [v['requested'] for v in main.values()]==[4,16,1,8]
    assert [v['total_cap'] for v in tools.values()]==[8,8]
    return dict(source=MAN['repository'],revision=TAG,files=checked,command_pairs=main,
                multi_turn=tools,program=sha256(SELF.read_bytes()).hexdigest(),upstream_executed=False)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    record=run()
    (M/(SELF.stem+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(len(checked),[(k,v['requested'],v['token_limit']) for k,v in record['command_pairs'].items()])
