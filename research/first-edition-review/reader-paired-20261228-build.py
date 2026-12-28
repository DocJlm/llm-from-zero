"""Check out the reviewed sources in the isolated receiver; test and stage only on loopback."""
import shutil
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
history=import_module('reader-paired-20261228-history')
project,proof,receiver=history.pr,history.proof,history.receiver
p,b,his,trial,git,prev=history.p,history.b,history.his,history.trial,history.git,history.prev
PIN,BASE,START=history.PIN,history.BASE,history.START

selector=import_module('reader-voice-20261228-checkout')
py=[sys.executable,'-B','-X','utf8']


def baseline_names(current, old):
    # Rebuild the previously verified set before adding any new paths.
    assert digest(old/'inputs.json')==b.base.base_review.prior['build']['input_digest']
    names=set(read(old/'inputs.json'))
    reviews=his.transitions(git(ROOT,*his.RAW[:-1],b.base.base_review.prev.PIN+'..'+BASE))
    names.update(n for _,rows in reviews for n,*_ in rows)
    names.difference_update(project.clips)
    upgrades=read(HERE/'repository-targets-20261226.json')['build']['tail']['replacements']
    names.update(item['file'] for item in upgrades)
    names.update(k for k in current if k.startswith(('labs/90-','labs/91-','labs/92-','labs/202-graph-paths/',
                                                    'research/first-edition-review/part16-voice-record/')))
    names.update(['research/application-rag-eval-lab-freeze.json','research/reading/application-rag-eval-hand-inputs.json',
                  'research/results/application-rag-eval-hand-v1.json','research/bge-m3-v1/paper.json',
                  'labs/15-batches-loss-optimization/batches_loss_optimization.py'])
    names.update({'labs/30-first-lm-training/outputs/formal-20260920/evaluation.csv',
                  'labs/86-limited-tools/replay.py','labs/86-limited-tools/task.json',
                  'labs/86-limited-tools/cards.json','labs/86-limited-tools/parameters.json',
                  'labs/86-limited-tools/answer.schema.json','labs/86-limited-tools/fixtures.jsonl',
                  'labs/86-limited-tools/requirements.txt'})
    names.update({'research/first-edition-review/reader-revision-index-20261214.json',
                  'research/first-edition-review/application-recall-20261227.json',
                  'research/first-edition-review/application-packs-20261227.json',
                  'research/first-edition-review/application-tables-20261227.json',
                  'research/first-edition-review/application-reader-20261227-retest.json',
                  'research/first-edition-review/plot-edition-20261227.json',
                  'labs/96-assistant-delivery/tests/run_http_lifecycle.py',
                  'labs/96-assistant-delivery/src/llm_study_assistant/server.py'})
    names.add('labs/22-constitutional-feedback/constitutional_feedback.py')
    names.update({'research/first-edition-review/part16-voice-record/'+f+'.json'
                  for f in ('trials','lesson','asr-preview')})
    names.update({'research/first-edition-review/'+f+'.json' for f in ('model-source-links-20261227',
                  'model-endpoints-20261227','model-source-link-repairs-20261211','revised-links-20261227')})

    names.update({'research/first-edition-review/vision-denominators-20261228.'+suffix
                  for suffix in ('json','py')})
    for label in proof['build']['selection']['additional_folders']:
        paths=sorted(k for k in current if k.startswith('labs/'+label+'/'))
        names.add(next((k for k in paths if k.endswith('/README.md') and k.count('/')==2),paths[0]))
    names.update(k for k in current if k.startswith(('labs/04-practice-audit/','labs/06-notebook-state/')))
    names.add('research/first-edition-review/notebook-state-pack.py')
    frozen=proof['build']['selection']
    assert len(names)==frozen['selected']==9250
    assert trial.summary(k+'\t'+current[k][1] for k in names)==frozen['names']
    return names


def locate(logs):
    evidence=read(logs/'integrity.json')
    root=logs/'reader'
    assert evidence['private']==PIN and evidence['base']==START and evidence['strict'] and evidence['independent']
    assert evidence['program']==digest(history.SELF) and evidence['copy']==digest(receiver.SELF)
    assert git(root,'rev-parse','HEAD').decode().strip()==evidence['candidate']
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    return root,evidence


def checkout(logs,old):
    root,evidence=locate(logs)
    tip=evidence['candidate']
    prior=p.step.files(root,START)
    current=p.step.files(root,tip)
    initial=baseline_names(prior,old)
    changes=his.transitions(git(ROOT,*his.RAW[:-1],BASE+'..'+PIN))
    affected={name for rev,rows in changes for name,_,_,_,h in rows if h!=trial.ZERO}
    assert len(affected)==evidence['paths']==60 and initial|affected<=current.keys()
    assert all(current[n]==prior[n] for n in initial-affected)
    selected=selector.checkout(root,old,current,initial|affected,tip)
    assert selected['selected']==len(initial|affected)
    assert selected['selected']+selected['skipped']==len(current)
    assert digest(root/'docs/.vitepress/theme/data/catalog.json')==digest(ROOT/'docs/.vitepress/theme/data/catalog.json')
    assert not any((root/n).exists() for n in project.clips)
    assert git(root,'show',tip+':'+p.MANIFEST)==git(root,'show',START+':'+p.MANIFEST)
    assert digest(root/project.voice.ZIP)==project.voice.CURRENT
    index=p.a.v.table(git(root,'show',tip+':'+p.a.v.TABLE))
    records=p.a.v.verify(index,p.a.v.load(root,tip,index))
    assert records==proof['build']['difference']['records']
    prev.verify(root,tip)
    write(logs/'selection.json',dict(source=tip,prior=len(initial),added=len(affected-initial),
                                    records=records,selection=selected,program=digest(selector.SELF)))
    print('selected',selected,flush=True)


def build(logs,lint):
    root,projection=locate(logs)
    tip=projection['candidate']
    selection=read(logs/'selection.json')
    assert selection['source']==tip and selection['program']==digest(selector.SELF)
    assert digest(lint)==b.step.ship.LINTER_SHA
    assert not (logs/'build.json').exists() and shutil.disk_usage(logs).free>4_000_000_000
    prev.verify(root,tip)
    tasks={}
    def run(name,args,extra=None):
        saved=logs/(name+'-success.json')
        if not saved.exists():
            path=logs/(name+'.log')
            if path.exists():
                failed=logs/(name+'-attempt-'+digest(path)[:16]+'.log')
                if failed.exists():raise ValueError('repeated failure '+name)
                path.rename(failed)
            value=prev.command(root,logs,name,args,extra)
            write(saved,dict(commit=tip,**value))
        result=read(saved)
        assert result.pop('commit')==tip and result['log']==digest(logs/(name+'.log')) and result['exit']==0
        tasks[name]=result

    npm=shutil.which('npm.cmd')
    assert npm
    run('install',[npm,'ci','--offline','--ignore-scripts','--no-audit','--no-fund','--registry=https://registry.npmjs.org'])
    lock=read(root/'package-lock.json')['packages']
    installed=read(root/'node_modules/.package-lock.json')['packages']
    assert digest(root/'package-lock.json')==b.base.prior['build']['runs']['install']['lock']
    assert len(installed)==249
    assert all((obj['version'],obj['integrity'])==(lock[k]['version'],lock[k]['integrity']) for k,obj in installed.items())
    run('catalog',['node','scripts/build-catalog.mjs'])
    prev.verify(root,tip)
    assert (root/p.MANIFEST).read_bytes()==git(root,'show',START+':'+p.MANIFEST)
    run('tests',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
    text=(logs/'tests.log').read_text('utf8').splitlines()
    assert all('# '+k in text for k in ['tests 882','pass 882','fail 0','cancelled 0','skipped 0','todo 0'])
    passes=history.proof['build']['rechecked']+[
        '两遍有一处重叠，指数分数共用分母',
        '每开一组留足四个位置，前面最多取 511 组',
        '查询投影的主体、附表、文件头和助手分开核算',
        '家族目录保留版本字段供检索，其他目录不增加此字段',
        '四列各自枚举可能的共同命中数，净差不变，题目变化数按两题递增',
        '固定依赖下旧卡多占一个位置的记录和小实验脚本一致',
        '第 1505、1510 课在站内搜索和正文都能沿锚点来回核对'
    ]
    passes.extend(key+' 目录、正文和检索保留计算条件' for key in ['GLM-5.4','Hy4.1 Flash','Glimmer 1.5'])
    for name in passes:
        assert len([s for s in text if s.startswith('ok ') and s.endswith(' - '+name)])==1,name
    run('sample-origins',[sys.executable,'-I','-B','-X','utf8','-S','scripts/verify-sample-origins.py'])
    samples=(logs/'sample-origins.log').read_text('utf8')
    assert all(k in samples for k in ('204','195','62','29','94','D03-0011','128','156'))
    run('records-only',py+['research/first-edition-review/voice-distribution-20261228.py'])
    assert read(logs/'records-only.log')['zip']==project.voice.CURRENT
    assert read(logs/'records-only.log')['members']==118
    run('publish',py+['-m','unittest','discover','-s','publishing'])
    text=(logs/'publish.log').read_text('utf8')
    assert 'Ran 28 tests' in text and text.strip().endswith('OK')
    run('records',py+['scripts/verify-records.py'])
    text=(logs/'records.log').read_text('utf8')
    assert tip in text and '4205' in text and '读者副本' in text
    prev.verify(root,tip)
    run('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8',
                  'scripts/stage-pages.mjs',prev.PREVIEW],
        dict(LLM_BOOK_REVIEW_DIR=str(logs),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    site,=logs.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
    prev.verify(root,tip)
    package=logs/'package'
    run('prepare',py+['publishing/prepare.py',str(site),'--source',tip,'--out',str(package)])
    proof=read(package/'receipt.json')
    assert proof['commit']==tip and proof['rehearsal'] and not proof['uploaded']
    assert proof['site']['pages']==560 and proof['site']['local']==172 and proof['site']['remote']==29
    assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
    assert proof['gzip_sha256']==b.stream_digest(package/proof['package'])
    assert proof['manifest_sha256']==digest(site/'manifest.json')
    run('receive',py+['publishing/check_local.py',str(site),str(package),str(lint)])
    result=read(package/'transport.json')
    assert result['prepared']==proof and not result['uploaded']
    assert result['read_back']==proof['tree_deployed'] and result['local_http_responses']==30
    assert result['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes'] and result['tests']==28
    prev.verify(root,tip)
    record=dict(projection=projection,source=tip,private=PIN,builder=digest(SELF),installed=len(installed),
                selection=selection,actions=tasks,uploaded=False,heapMiB=5760,tests=882,failedTests=0,rechecked=passes,
                publishing=28,manifest=proof['manifest_sha256'],transport=result)
    write(logs/'finished.json',record)
    (logs/'finished.json').replace(logs/'build.json')
    print('prepared',tip,record['manifest'],flush=True)


if __name__=='__main__':
    logs=history.workdir(sys.argv[1])
    if not (logs/'selection.json').exists():
        checkout(logs,Path(sys.argv[2]).resolve(strict=True))
    build(logs,Path(sys.argv[3]).resolve(strict=True))
