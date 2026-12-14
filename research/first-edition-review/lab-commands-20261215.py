"""Read, but never execute, lab command examples and the linked archive members."""
from collections import Counter,defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import ast
import re

from part17_reader_zip import ROOT,digest,write
PAGES=ROOT/'docs/zh-cn/labs'
PUBLIC=ROOT/'docs/public'
ARCHIVES=PUBLIC/'labs/archive-checksums.txt'
LINK=re.compile(r'\]\((/labs/[^)\s]+?\.zip)\)')
INTERPRETER=re.compile(r'^(?:python(?:3(?:\.\d+)?)?|py|torchrun|\.\\\S*python(?:\.exe)?)\s+',re.I)
SAVED={'mimo-v2-flash':'try_one.py','unified-multimodal':'compare_cards.py','video-generation':'frame_reasons.py',
       'reservation-translation':'fix_quantity.py','warehouse-route':'pick_routes.py'}
# These pages deliberately link different programs with the same name.
EXACT={'beat-preservation':'seed-video-v1.zip','unified-multimodal':'seed-vision-v1.zip',
       'bebop-rejection':'bebop-rejection-v2.zip','glm5-async-credit':'glm5-async-credit-v2.zip',
       'glmv-curriculum-sampling':'glmv-curriculum-sampling-v2.zip'}


def lines(text):
    fence=None
    for i,raw in enumerate(text.splitlines(),1):
        if fence is not None and raw.strip()==fence:
            fence=None
            continue
        if fence is None and raw.startswith(('```','~~~')):
            fence=raw[:3]
            continue
        if (fence or raw.startswith('    ')) and INTERPRETER.match(raw.strip()):
            yield i,raw.strip()


@lru_cache(None)
def members(url):
    with ZipFile(PUBLIC/url[1:]) as z:
        files=[f for f in z.namelist() if not f.endswith('/')]
    assert len(files)==len(set(files)),url
    return tuple(files)


@lru_cache(None)
def code(url,name):
    with ZipFile(PUBLIC/url[1:]) as z:
        return z.read(name)


def choices(urls,script):
    return [(u,n[:-len(script)]) for u in sorted(urls) for n in members(u) if n==script or n.endswith('/'+script)]


def select(page,prior,cmd,options):
    if len(options)==1:
        return options[0]
    if page=='warehouse-route':
        if 'data-v1/diagnostic' in cmd:
            name='warehouse-source-v2.zip'
        elif 'queue/' in cmd or 'prefix_queue_cli' in cmd:
            name='warehouse-prefix-queue-v2.zip'
        elif 'sft.pt' in cmd or 'predictions/responses' in cmd:
            name='warehouse-neural-v2.zip'
        else:
            name='warehouse-score-v2.zip'
        selected,=[x for x in options if x[0].endswith('/'+name)]
        return selected
    if page=='reservation-translation':
        name=('ptq-package-v1.zip' if 'fusion4.qpack' in cmd else 'scorer-package-v2.zip'
              if 'audit_entry.py' in cmd else 'translation-source-v1.zip')
        selected,=[x for x in options if x[0].endswith('/'+name) and not x[1]]
        return selected
    urls=LINK.findall(prior)
    for url in reversed(urls):
        match=[x for x in options if x[0]==url]
        if match:
            one,=match
            return one
    raise ValueError((page,cmd))


def indirect(page,script,source,url,member,flags):
    # Check the specific dynamic option builders present in this pinned corpus.
    raw=source.decode('utf-8-sig')
    if script=='audit_entry.py' and page=='reservation-translation':
        calls=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Call)
               and ast.unparse(n.func)=='runpy.run_path']
        target,=[ast.literal_eval(n.args[0]) for n in calls]
        assert target in ('backend_queue_cli.py','score_cli.py')
        forwarded=code(url,target)
        text={n.value for n in ast.walk(ast.parse(forwarded)) if isinstance(n,ast.Constant) and type(n.value) is str}
        if flags-text:
            assert indirect(page,target,forwarded,url,target,flags-text)=='loop'
        return 'runpy:'+target
    if flags=={'--help'} and 'ArgumentParser' in raw:
        return 'argparse_help'
    if page in ('faithful-cells','preserve-edits'):
        module='training' if script=='train.py' else 'generation'
        if 'defaults.items()' in raw:
            tree=ast.parse(source)
        else:
            assert module+'.DEFAULTS.items()' in raw
            tree=ast.parse(code(url,member[:-len(script)]+module+'.py'))
        specs=[node for node in ast.walk(tree) if isinstance(node,ast.Assign)
               and any(isinstance(k,ast.Name) and k.id.lower()=='defaults' for k in node.targets)]
        data=ast.literal_eval(specs[0].value)
        assert flags<={'--'+k.replace('_','-') for k in data}
        return 'defaults_dict'
    assert 'add_argument(' in raw and ('"--"+' in raw or "'--'+" in raw)
    # Match all names within one literal loop rather than arbitrary mentions elsewhere.
    for loop in ast.walk(ast.parse(source)):
        if not isinstance(loop,ast.For) or not isinstance(loop.iter,(ast.List,ast.Tuple)):
            continue
        entries=[item.elts[0] if isinstance(item,ast.Tuple) else item for item in loop.iter.elts]
        keys={'--'+x.value for x in entries if isinstance(x,ast.Constant) and isinstance(x.value,str)}
        if flags<=keys and 'add_argument' in ast.unparse(loop):
            return 'loop'
    raise ValueError((page,script,flags))


def classify(cmd):
    if ' -m ' in cmd:
        return cmd.split(' -m ',1)[1].split()[0]
    if ' -c ' in cmd:
        return 'inline'
    if '--version' in cmd:
        return 'version'
    assert '你复制的完整路径/audit.py' in cmd
    return 'path_template'

def scan():
    known={name:key for key,name in (r.split('  ',1) for r in ARCHIVES.read_text('utf8').splitlines())}
    totals=Counter()
    pages={}
    referenced=set()
    choices_by_name=[]
    dynamic=[]
    templates=[]
    for page in sorted(PAGES.glob('*.md')):
        if page.stem=='index':
            continue
        text=page.read_text('utf8')
        urls=set(LINK.findall(text))
        assert urls and all(u[1:] in known for u in urls)
        referenced.update(urls)
        inventory=defaultdict(list)
        paths={}
        command_lines=list(lines(text))
        for i,cmd in command_lines:
            m=re.search(r'(?:^|\s)([.\w/\\-]+\.py)(?:\s|$)',cmd)
            if not m:
                group=classify(cmd)
                totals[group]+=1
                inventory[group].append(i)
                if group=='pip' and ' -r ' in cmd:
                    name=cmd.split(' -r ',1)[1].split()[0]
                    assert choices(urls,name),(page.stem,i,name)
                    totals['requirements_present']+=1
                if group=='unittest':
                    match=re.search(r' -s (\S+)',cmd)
                    name=match[1]+'/' if match else ''
                    tests={p for u in urls for p in members(u) if name in p and Path(p).name.startswith('test') and p.endswith('.py')}
                    assert tests and (name or 'test_contracts.py' in tests)
                continue
            script=m[1].replace('\\','/').removeprefix('./')
            options=choices(urls,script)
            prior='\n'.join(text.splitlines()[:i-1])
            if not options:
                name=SAVED[page.stem]
                assert Path(script).name==name and name in prior
                templates.append([page.stem,i,name])
                inventory['saved_by_reader'].append(i)
                totals['saved_by_reader']+=1
                continue
            url,base=select(page.stem,prior,cmd,options)
            member=base+script
            body=code(url,member)
            tree=ast.parse(body)
            labels={node.value for node in ast.walk(tree) if isinstance(node,ast.Constant)
                    and type(node.value) is str and node.value.startswith('--')}
            flags=set(re.findall(r'(?:^|\s)(--[\w-]+)',cmd[m.end(1):]))
            if flags-labels:
                label=indirect(page.stem,script,body,url,member,flags-labels)
                dynamic.append([page.stem,i,label,sorted(flags-labels)])
            distinct={sha256(code(a,b+script)).hexdigest() for a,b in options}
            if len(distinct)>1:
                if page.stem!='reservation-translation':
                    assert url.endswith('/'+EXACT[page.stem])
                choices_by_name.append([page.stem,i,script,url])
            totals['single' if len(options)==1 else 'same_bytes' if len(distinct)==1 else 'different_bytes']+=1
            key=(url,base,script)
            if key not in paths:paths[key]=[]
            paths[key].append(i)
            for path in re.findall(r' --(?:out|output|scratch|save|dest|work)(?:=|\s+)(?!-)([^\s]+)',cmd):
                out=base+path.strip('"').replace('\\','/').removeprefix('./')
                assert not any(n==out or n.startswith(out+'/') for n in members(url)),(page,i,path)
                totals['output_names']+=1
        assert command_lines
        pages[page.stem]=dict(lines=len(command_lines),other=dict(inventory),
            scripts=[[url,base,script,numbers] for (url,base,script),numbers in paths.items()])
    assert {r[0] for r in templates}==set(SAVED)
    for url in sorted(referenced):
        h=sha256()
        with (PUBLIC/url[1:]).open('rb') as stream:
            for chunk in iter(lambda:stream.read(1048576),b''):
                h.update(chunk)
        assert known[url[1:]]==h.hexdigest(),url
    report=dict(collector=digest(Path(__file__)),downloads=digest(ARCHIVES),pages=len(pages),
        commands=sum(row['lines'] for row in pages.values()),archives=len(referenced),counts=totals,
        directory_columns=['archive','working_directory_inside_archive','script','lines'],
        reader_files=templates,dynamic_options=dynamic,different_programs=choices_by_name,by_page=pages)
    assert report['commands']==sum(v for k,v in totals.items() if k not in ('requirements_present','output_names'))
    write(Path(__file__).with_suffix('.json'),report)
    print(len(pages),report['commands'],len(referenced),totals,len(dynamic))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Use ordinary mode')
    scan()
