"""Release rehearsal in a new linked checkout of the *offline* candidate, no remote or publication."""
from pathlib import Path
from importlib import import_module
import os
import sys
import shutil
import subprocess
from part17_reader_zip import ROOT, HERE, digest, read, write

trial=import_module('history-projection-20261226')
SELF=Path(__file__).resolve()
LINTER_SHA='54ca21be3de4c7cfa26914aa8b61bd76bf573ef3caac5f80d110558cdf241718'
DIRECTORIES=('docs','labs','scripts','tests','publishing','.github','licenses')


def git(path,*args,data=b''):
    return trial.git(path,'-c','core.longpaths=true','-c','core.autocrlf=false',
                     '-c','maintenance.auto=false','-c','gc.auto=0',*args,data=data)


def paths(work):
    root=work/'shipping'
    assert root.resolve()==root and not root.is_relative_to(ROOT)
    repo,pairs=trial.revised(work)
    assert repo==work/'candidate.git' and repo.parent==root.parent
    return root,repo,pairs[-1][1]


def required(work,repo,tip):
    tree=trial.tip_tree(repo,tip)
    expected={p for p in tree if '/' not in p or p.split('/')[0] in DIRECTORIES}
    expected.update(read(work/'reader-paths.json'))
    expected.update(read(work/'render-inputs.json'))
    assert not any(n.startswith(('.references/','.git/','node_modules/')) for n in expected)
    assert len(expected)>72000 and len(tree)>len(expected)
    return {p:tree[p][1] for p in sorted(expected)}


def checkout(work):
    root,repo,tip=paths(work)
    assert not root.exists() and shutil.disk_usage(work).free>8*1024**3
    selection=required(work,repo,tip)
    patterns=['/'+n+'/' for n in DIRECTORIES]
    for n in selection:
        if n.split('/')[0] not in DIRECTORIES:
            assert '\n' not in n and '\\' not in n
            patterns.append('/'+''.join(('\\' if ch in '*?[]' else '')+ch for ch in n))
    git(repo,'worktree','add','--quiet','--no-checkout','--detach',root.as_posix(),tip)
    assert {p.name for p in root.iterdir()}=={'.git'}
    assert git(root,'rev-parse','HEAD').decode().strip()==tip
    requested=('\n'.join(patterns)+'\n').encode()
    print('Sparse selection',len(selection),len(patterns),flush=True)
    git(root,'sparse-checkout','set','--no-cone','--stdin',data=requested)
    git(root,'read-tree','-m','-u','HEAD')
    check(work)


def check(work):
    root,repo,tip=paths(work)
    assert git(root,'rev-parse','HEAD').decode().strip()==tip
    assert not git(root,'remote') and not (root/'.references').exists()
    common=git(root,'rev-parse','--path-format=absolute','--git-common-dir').decode().strip()
    assert Path(common).resolve()==repo
    assert not (root/'node_modules').exists()
    selection=required(work,repo,tip)
    status=git(root,'ls-files','-t','-z').rstrip(b'\0').split(b'\0')
    assert all(k[:2] in (b'H ',b'S ') for k in status)
    here={s[2:].decode() for s in status if s.startswith(b'H ')}
    assert here==selection.keys(),(len(selection),len(here),sorted(selection.keys()-here)[:4],sorted(here-selection.keys())[:4])
    assert not git(root,'diff','--name-only',tip)
    assert not git(root,'ls-files','--others','--exclude-standard')
    for file in ['publishing/site_release.py','publishing/prepare.py','publishing/check_local.py',
                 'research/first-edition-review/pages-payload.py','research/first-edition-review/part17_reader_zip.py',
                 '.github/workflows/pages.yml']:
        assert digest(root/file)==digest(ROOT/file)
    report=dict(tip=tip,loaded=len(here),skipped=len(status)-len(here),
                complete_roots={n:sum(p.startswith(n+'/') for p in here) for n in DIRECTORIES},
                selected=trial.summary(p+'\t'+h for p,h in selection.items()))
    write(work/'checked-checkout.json',report)
    print(report,flush=True)


def transfer(work,linter):
    root,repo,tip=paths(work)
    assert read(work/'checked-checkout.json')['tip']==tip
    assert digest(linter)==LINTER_SHA
    stage,=(work/'render-final').glob('pages-*')
    assert digest(stage/'manifest.json')==read(work/'checked-site.json')['manifest']
    assert read(stage/'manifest.json')['tag']=='first-edition-rehearsal'
    package=work/'package'
    report=work/'transport.json'
    assert not report.exists()
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_') and k not in
         {'PYTHONPATH','NODE_OPTIONS','BOOK_TEST_INPUTS','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY'}}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_ALLOW_PROTOCOL='file',
               GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',NO_PROXY='localhost,127.0.0.1')
    # The generated nested checkout can exceed 260 characters. Verify the actual bytes before
    # enabling the same long-path handling that was used to create the linked checkout.
    paths_in_check=['docs','labs','scripts','tests','package.json','package-lock.json',
                    'preview.config.mjs','publishing/site_release.py','.github/workflows/pages.yml']
    def differences():
        raw=subprocess.check_output(['git','diff','--name-only','-z',tip,'--',*paths_in_check],cwd=root,env=env)
        return raw.decode().rstrip('\0').split('\0') if raw else []
    initial=differences()
    if initial:
        versions=trial.tip_tree(repo,tip)
        for name in initial:
            file=root/name
            assert len(str(file))>=260 and file.resolve()==file and file.is_relative_to(root)
            assert trial.identify('blob',file.read_bytes())==versions[name][1]
    env.update(GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='core.longpaths',GIT_CONFIG_VALUE_0='true')
    assert not differences()
    write(work/'checked-long-paths.json',dict(initial=len(initial),verified=len(initial),after=0,
                                              long_paths_only=True,configuration='child processes'))
    def run(*args):
        subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=root,
                       env=env,stdout=subprocess.DEVNULL,check=True)
    if not package.exists():
        run('publishing/prepare.py',stage,'--source',tip,'--out',package)
    receipt=read(package/'receipt.json')
    assert receipt['commit']==tip and receipt['rehearsal'] and not receipt['uploaded']
    print('Packaged',receipt['tree_deployed'],flush=True)
    run('publishing/check_local.py',stage,package,linter,'--report',report)
    verified=read(report)
    assert verified['prepared']==receipt and verified['read_back']==receipt['tree_deployed']
    assert verified['tests']==19 and verified['local_http_responses']==30 and not verified['uploaded']
    print('Loopback',verified['transferred'],verified['read_back'],flush=True)


def fresh_env():
    return {k:v for k,v in os.environ.items() if k not in {
        'PYTHONPATH','BOOK_TEST_INPUTS','NODE_OPTIONS','SOURCE_HOME','EDITION_PRIVATE',
        'TRIAL_PATH','PREVIEW_NEW','PREVIEW_OLD','PREVIEW_CLI','ED_PREVIOUS'}}


def record_inputs(work):
    inputs=work/'test-inputs'
    inputs.mkdir()
    env=dict(fresh_env(),BOOK_TEST_INPUTS=str(inputs))
    with (work/'primary.log').open('xb') as log:
        subprocess.run(['node','--require','./research/first-edition-review/source-test-inputs-20261214.cjs',
                        '--test','--test-concurrency=3','tests/*.test.mjs'],cwd=ROOT,env=env,
                       stdout=log,stderr=subprocess.STDOUT,check=True)


def directory(work):
    root=work/'reader'
    assert root.resolve()==root and (root/'node_modules').resolve()==(ROOT/'node_modules').resolve()
    assert not (root/'.git').exists() and not (root/'.references').exists()
    return root


def isolated_tests(work):
    root=directory(work)
    for name,argv in [('candidate.log',['node','--test','--test-concurrency=3','tests/*.test.mjs']),
                      ('publish.log',[sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','publishing'])]:
        with (work/name).open('xb') as log:
            subprocess.run(argv,cwd=root,env=fresh_env(),stdout=log,stderr=subprocess.STDOUT,check=True)


def build(work,initial=False):
    import time
    import json
    root=directory(work)
    dest=work/('render' if initial else 'render-final')
    dest.mkdir()
    env=dict(fresh_env(),LLM_BOOK_REVIEW_DIR=str(dest),GOMEMLIMIT='480MiB',GOMAXPROCS='3',RAYON_NUM_THREADS='3')
    cmds=[['node','scripts/build-catalog.mjs'],
          ['node','--max-old-space-size=4864','--max-semi-space-size=8',
           'scripts/stage-pages.mjs','first-edition-rehearsal']]
    started=time.monotonic()
    with (dest/'build.log').open('xb') as log:
        for argv in cmds:
            result=subprocess.run(argv,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
            if result.returncode:
                if initial and argv==cmds[1] and 'Could not resolve "../../../../labs/20-text-tokenization/corpus.json"' in (
                        dest/'build.log').read_text('utf8',errors='replace'):
                    print('Reproduced the initial missing input; no site generated')
                    return
                result.check_returncode()
    assert not initial
    report=dict(commands=cmds,elapsed=round(time.monotonic()-started,1),
                node=subprocess.check_output(['node','--version']).decode().strip(),code=0)
    (dest/'result.json').write_text(json.dumps(report,indent=2),'utf8')


def initial_build(work):
    build(work,initial=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv) not in (3,4):
        raise SystemExit('record_inputs|isolated_tests|initial_build|build|checkout|check WORK or transfer WORK ACTIONLINT')
    functions={f.__name__:f for f in (checkout,check,transfer,record_inputs,isolated_tests,initial_build,build)}
    functions[sys.argv[1]](*(Path(p).resolve(strict=True) for p in sys.argv[2:]))
