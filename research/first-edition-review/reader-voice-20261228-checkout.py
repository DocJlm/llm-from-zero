"""Read back a minimal, deterministic checkout from the *new* object store only."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

SELF=Path(__file__).resolve()
receiver=import_module('reader-voice-20261228-copy')
project=receiver.project
p, b, prev = project.p,project.b,project.prev
trial, git = project.trial,project.git


def checkout(root,old,files,names,tip):
    assert digest(old/'inputs.json')==b.base.base_review.prior['build']['input_digest']
    wanted=set(read(old/'inputs.json'))|names
    assert wanted-files.keys()==project.clips
    wanted.difference_update(project.clips)
    groups=['docs','tests','scripts','publishing','.github','licenses']
    assert all(p in wanted for p in files if p.split('/')[0] in groups)
    # The new directory test walks all 204 lab folders. Include real tracked files for every one.
    folders={}
    for path in sorted(files):
        if path.startswith('labs/') and path.split('/')[1].split('-')[0].isdigit():
            folders.setdefault(path.split('/')[1],[]).append(path)
    assert len(folders)==204
    missing=[]
    for lab,paths in folders.items():
        if not wanted.intersection(paths):
            missing.append(lab)
            wanted.add(next((p for p in paths if p.endswith('/README.md') and p.count('/')==2),paths[0]))
    for p in files:
        if p.startswith(('labs/04-practice-audit/','labs/06-notebook-state/')):
            wanted.add(p)
    wanted.add('research/first-edition-review/notebook-state-pack.py')
    assert wanted<=files.keys()
    rules=['/'+g+'/' for g in groups]
    for p in sorted(wanted):
        if p.split('/')[0] in groups:
            continue
        assert not p.startswith(('.references/','.git/','node_modules/')) and '\n' not in p and '\\' not in p
        rules.append('/'+''.join(('\\' if ch in '*?[]' else '')+ch for ch in p))
    git(root,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(rules)+'\n').encode())
    git(root,'read-tree','-m','-u','HEAD')
    entries=git(root,'ls-files','-t','-z').decode().split('\0')[:-1]
    assert len(entries)==len(files) and {r[:2] for r in entries}=={'H ','S '}
    assert {r[2:] for r in entries if r.startswith('H ')}==wanted
    prev.verify(root,tip)
    size=0
    for p in sorted(wanted):
        item=root/p
        assert item==item.resolve(strict=True) and item.stat().st_nlink==1
        data=item.read_bytes()
        assert trial.identify('blob',data)==files[p][1],p
        size+=len(data)
    return dict(selected=len(wanted),skipped=len(files)-len(wanted),bytes=size,additional_folders=sorted(missing),
                names=trial.summary(p+'\t'+files[p][1] for p in wanted))



def main(logs):
    root, header = receiver.locate(logs)
    proof = read(logs/'integrity.json')
    view = read(logs/'view.json')
    assert proof['transfer']==digest(Path(receiver.__file__))
    assert view['driver']==digest(Path(project.__file__))
    tip = proof['projection']['source']
    assert git(root,'rev-parse','HEAD').decode().strip()==tip
    assert not git(root,'remote') and tip==view['filter']['candidate']
    current=p.step.files(root,tip)
    delta = p.history.transitions(git(ROOT,*p.history.RAW[:-1],project.BASE+'..'+project.PIN))
    names = set(read(logs/'baseline.json'))
    names.update(k for _,rows in delta for k,_,_,_,h in rows if h!=trial.ZERO)
    # Use the recorded checkout plus new files and lab-specific fixtures.
    names.update(k for k in current if k.startswith(('labs/90-','labs/91-','labs/92-')))
    names.update(['research/application-rag-eval-lab-freeze.json','research/reading/application-rag-eval-hand-inputs.json',
                  'research/results/application-rag-eval-hand-v1.json'])
    names.update(['labs/15-batches-loss-optimization/batches_loss_optimization.py'])
    names.update(k for k in current if k.startswith('labs/202-graph-paths/'))
    assert {'research/reading/rag-arrows-20261227.json','docs/.vitepress/tensor-files.json',
            'research/first-edition-review/edge-budget-20261227-practice.py'} <= names
    assert {'research/reading/qwen4-shards-20261227.json','research/reading/qwen4-pieces-20261227.json',
            'research/first-edition-review/axis-inputs-20261227.json','START_HERE.md'}<=names
    table='research/bge-m3-v1/paper.json'
    names.add(table)
    old=logs.parent/header['old']
    assert old.resolve()==old and old.name.startswith('queues-') and old.parent==logs.parent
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
    assert {'research/first-edition-review/model-directories-20261227.json',
            'research/first-edition-review/model-branches-20261227-final.json',
            'research/first-edition-review/voice-replay-20261227.json',
            'research/first-edition-review/counted-answers-20261227-final.json',
            'tests/voice-trials.test.mjs','tests/model-directory-examples.test.mjs'}<=names
    assert {'README.md','labs/SAMPLE_ORIGINS.md','scripts/verify-sample-origins.py',
            'docs/.vitepress/theme/utils/paper-links.mjs','tests/paper-links.test.mjs',
            'docs/zh-cn/models/mimo-7b.md','docs/zh-cn/models/minimax-h3.md',
            'docs/zh-cn/models/minimax-music3.md','docs/zh-cn/papers/hunyuan3d21.md'} <= names
    assert {'tests/handbook-context.test.mjs','tests/seed-audio.test.mjs',
            'docs/.vitepress/theme/components/HandbookContext.vue','docs/.vitepress/theme/utils/seed-audio.mjs',
            'research/first-edition-review/endpoints-site-20261228.json',
            'docs/zh-cn/course/09-modern-architectures/architecture-budgets.md'}<=names
    names.update({'research/first-edition-review/vision-denominators-20261228.'+suffix
                  for suffix in ('json','py')})
    assert {'docs/.vitepress/theme/components/PhiPairing.vue','tests/phi-pairing.test.mjs',
            'docs/.vitepress/theme/utils/phi-pairing.mjs','tests/voice-trials.test.mjs'}<=names
    names.add('research/first-edition-review/part16-voice-record/roundtrip.json')
    names.update(k for k in current if k.startswith('research/first-edition-review/part16-voice-record/'))
    assert names-current.keys()<=project.clips
    names.difference_update(project.clips)
    assert names <= current.keys()
    selected=checkout(root,old,current,names,tip)
    assert selected['selected']+selected['skipped']==len(current)
    assert digest(root/table)==read(root/'research/reading/rank-gain-20261227-miracl.json')['table']
    assert not any((root/k).exists() for k in project.clips)
    prev.verify(root,tip)
    print('checked out',selected['selected'],selected['bytes'],tip,flush=True)
    write(logs/'projection.json',dict(**proof, driver=view['driver'], filter=view['filter'],
          difference=view['difference'], delta=view['delta'], selection=selected, owner=header['owner'],
          packs=header['packs'], prior=header['prior'], checkout=digest(SELF)))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    b.repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
