"""Check 70 existing assignment references against pinned files, then isolate one evaluation call."""
from collections import Counter
from contextlib import redirect_stdout
from functools import lru_cache
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Box
import ast, io, json, os, re, subprocess, sys, textwrap
import fitz

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='0283405fa0e988a4997fac73e253ea20ac124b8f'
REPORT=ROOT/'research/manifests'/SELF.with_suffix('.json').name
SHA={
    'grpo_experiments':'afa3ff257f812dceb67cf82f06b4bb23b68b00d6407b3fd96ffef9f6aec725d4',
    'evaluate_math':'650976ea328c53456f828fe2e2ea11096117680b415816bf1bd550b7e5cd0cf8',
    'gpro_helper':'df8ef0e7a7504f76665db46e35de8e6c0f074e6b69c4355688d9dda554de7a54',
    'drgrpo_grader':'f88b29b0e76b3c28f969cb8b2f945e01b70aed2753306445d30822a192c54ec7'}


@lru_cache(None)
def stored(key):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':research/'+key],cwd=ROOT)


def inventory():
    src=stored('manifests/datawhale-notebooks-20261227.json')
    index=json.loads(src)
    rows=[]
    checked={}
    seen=set()
    full={}
    for repo,record in index['sources'].items():
        duplicates=[e for e in record['files'] if e['namedTask'] and e['status']=='duplicate']
        if not duplicates:continue
        manifest=json.loads(stored('manifests/'+repo.replace('/','--')+'.json'))
        assert record['commit']==manifest['commit'] and manifest['tree_complete']
        lookup={f['path']:f for f in manifest['files']}
        notes={e['path']:e for e in record['files']}
        def check(name):
            b=(ROOT/'.references'/repo/name).read_bytes()
            assert len(b)==lookup[name]['bytes']
            assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==lookup[name]['blob_sha']
            digest=sha256(b).hexdigest()
            if name in notes:assert digest==notes[name]['sha256']
            checked[repo+'/'+name]=digest
            return b
        def note(entry):
            log,i,status=next(a for a in entry['notes'] if a[2]==entry['status'])
            item=json.loads(stored('reading/'+log).decode('utf-8-sig').splitlines()[i-1])
            assert (item['repository'],item['path'],item['commit'],item['status'])==(repo,entry['path'],record['commit'],status)
            assert item['read_scope']
            if status=='duplicate':assert (item.get('canonical_path') or item.get('duplicate_of'))==entry['referTo']
            else:assert status=='full_text_read' and (item.get('observation') or item.get('knowledge_points'))
        for entry in duplicates:
            original=notes[entry['referTo']]
            note(entry)
            note(original)
            a,b=check(entry['path']),check(entry['referTo'])
            assert not entry['sameBytes'] and a!=b
            seen.add(entry['referTo'])
            if repo.endswith('/easy-vibe'):
                def count(raw):
                    s=raw.decode('utf-8-sig')
                    blocks=re.findall(r'^\x60{3}([^\n]*)\n(.*?)^\x60{3}[ \t]*$',s,re.M|re.S)
                    kinds=Counter(k for k,_ in blocks)
                    assert kinds['mermaid']==1 and set(kinds)=={'text','mermaid'}
                    return [len(re.findall('^## ',s,re.M)),kinds['text'],s.count('- [ ]')]
                x,y=count(a),count(b)
                assert x[0]==y[0]
                rows.append([entry['path'].split('/')[1],entry['path'].split('/')[-2],x,y])
            else:
                assert repo=='datawhalechina/diy-llm'
                full['system' if entry['referTo'].endswith('.pdf') else 'alignment']=(a,b)
        if repo.endswith('/diy-llm'):
            base='coursework/assignment5-alignment/'
            for key,h in SHA.items():
                assert sha256(check(base+'cs336_alignment/'+key+'.py')).hexdigest()==h
            for name in ('eval_acc','train_loss','train_grad_norm','train_entropy'):
                check(base+'images/grpo_length_norm_'+name+'.png')
    assert len(seen)==10 and len(rows)==68 and len(full)==2 and len(checked)==88
    changes=[row for row in rows if row[2]!=row[3]]
    assert len(changes)==3 and all(r[0]=='de-de' for r in changes)
    return dict(source=sha256(src).hexdigest(),associations=70,distinctTargets=10,
                treeHash=sha256(json.dumps(checked,sort_keys=True).encode()).hexdigest(),
                languages=dict(Counter(r[0] for r in rows)),fences=[sum(r[i][1] for r in rows) for i in (2,3)],
                fields=['locale','assignment','translation [H2,text blocks,check boxes]','Chinese version [same fields]'],
                differences=changes,diy={k.split('/',2)[-1]:v for k,v in checked.items() if '/diy-llm/' in k}),full


def pages(files):
    zh,en=files['system']
    export,notebook=files['alignment']
    def page(buf,n,total):
        with fitz.open(stream=buf,filetype='pdf') as doc:
            assert len(doc)==total
            return ' '.join(doc[n-1].get_text().split())
    assert 'n should divide d' in page(en,27,37)
    assert 'n 必须能被 d 整除' in page(zh,27,37)
    nb=json.loads(notebook)['cells']
    assert len(nb)==229
    def values(s):
        return re.findall(r'(masked_mean|masked_normalize)[^0-9\n]{0,8}([0-9]+\.[0-9]+)%',s)
    pdf=page(export,72,85)
    assert '+1.4%' in pdf
    shown=[values(pdf),values(''.join(nb[189]['source']))]
    assert shown==[[('masked_mean','69.37'),('masked_normalize','63.38')],
                   [('masked_mean','63.38'),('masked_normalize','69.37')]]
    return json.loads(json.dumps(shown))


def isolated():
    """Only the pinned loaders, validation snippets and evaluator, with an in-memory generator."""
    lib=ROOT/'.references/datawhalechina/diy-llm/coursework/assignment5-alignment/cs336_alignment'
    def select(key,names):
        raw=(lib/(key+'.py')).read_bytes()
        assert sha256(raw).hexdigest()==SHA[key]
        tree=ast.parse(raw)
        wanted=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in names]
        assert {f.name for f in wanted}==set(names) and not any(f.decorator_list for f in wanted)
        env=dict(json=json,os=os,Counter=Counter)
        # No top-level training imports. Preserve the two modules' different format_prompt functions.
        import __future__
        exec(compile(ast.Module(body=wanted,type_ignores=[]),key,'exec',
                     flags=__future__.annotations.compiler_flag),env)
        return raw.decode().splitlines(),env
    _,evaluation=select('evaluate_math',['format_prompt','evaluate_vllm'])
    lines,training=select('grpo_experiments',['format_prompt','extract_question','extract_ground_truth','load_json_or_jsonl'])
    def segment(lo,hi):return textwrap.dedent('\n'.join(lines[lo-1:hi]))
    tasks=[]
    with TemporaryDirectory(prefix='task-scores-') as folder:
        root=Path(folder)
        examples=[dict(question=f'{k} + 1',answer=f'work #### {k+1}') for k in range(4)]
        def score(text,truth,fast):
            assert fast
            value=float(text==truth)
            return dict(reward=value,answer_reward=value,format_reward=1.)
        for fmt,n,cap,returned in [('jsonl',4,2,4),('jsonl',4,3,4),('jsonl',2,2,2),
                                   ('json',4,2,4),('jsonl',4,2,3),('jsonl',257,256,257)]:
            batch=examples[:n] if n<=4 else [dict(question=f'{k} + 1',answer=f'work #### {k+1}') for k in range(n)]
            file=root/('examples.'+fmt)
            file.write_text(json.dumps(batch) if fmt=='json' else '\n'.join(map(json.dumps,batch)),'utf8')
            def generate(prompts,params):
                assert params is None and prompts==['Q '+r['question'] for r in batch]
                return [Box(prompt=p,outputs=[Box(text=str(i+1) if i<2 else 'incorrect')])
                        for i,p in enumerate(prompts[:returned])]
            env=dict(training,cfg=Box(val_data_path=str(file),eval_max_examples=cap,reward_fn=score),
                     llm=Box(generate=generate),eval_params=None,template='Q {question}',eval_dir=folder,
                     evaluate_vllm=evaluation['evaluate_vllm'])
            with redirect_stdout(io.StringIO()):
                exec(segment(223,230),env)
                exec(segment(432,440),env)
            obj=env['metrics']
            rows=[json.loads(l) for l in (root/'results.jsonl').read_text('utf8').splitlines()]
            assert len(env['val_prompts'])==min(cap,n)
            assert len(rows)==obj['n']==returned and obj['answer_accuracy']==2/returned
            assert [v['question'] for v in rows]==[e['question'] for e in batch[:returned]]
            tasks.append(dict(format=fmt,fileRows=n,cap=cap,prepared=len(env['val_prompts']),
                              returned=returned,scored=obj['n'],correct=2,ratio=obj['answer_accuracy']))
    assert not root.exists()
    return tasks


def compatible():
    # Integer arithmetic, nearest hundredth of a percent, round nonnegative ties upward.
    def candidates(n,x):
        return list(range(((2*x-1)*n+19999)//20000,((2*x+1)*n+19999)//20000))
    pairs=[]
    for n in range(1,1320):
        a,b=[candidates(n,x) for x in (6338,6937)]
        if a and b:pairs.append([n,*a,*b])
    assert len(pairs)==9 and pairs[0]==[284,180,197] and pairs[-1]==[1319,836,915]
    assert not candidates(256,6338) and not candidates(256,6937)
    return pairs


if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    records,files=inventory()
    proof=dict(author=PIN,driver=sha256(SELF.read_bytes()).hexdigest(),sources=records,
               comparisons=pages(files),trials=isolated(),denominators=compatible(),
               historyStepsIfDefault=[2*i+i//10-1 for i in range(10,51,10)],
               trained=False,newFullTextRecords=0,imagesIncluded=False)
    if sys.argv[1:]==['--record']:
        with REPORT.open('x',encoding='utf8',newline='\n') as out:
            json.dump(proof,out,indent=2,ensure_ascii=False)
            out.write('\n')
    assert json.loads(REPORT.read_bytes())==proof
    print(records['fences'],records['differences'])
    print(proof['denominators'],[(t['prepared'],t['scored']) for t in proof['trials']])
