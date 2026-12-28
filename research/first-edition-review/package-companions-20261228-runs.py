"""Check current CPU examples in fresh temporary folders. Never load a remote model."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import sys

from reader_copies import (ROOT, HERE, PUBLIC, read, checksum, stable, save, inputs_after,
                           run, environment, invoke, sha, compare_script)

SELF = Path(__file__).resolve()
INDEX = ROOT/'docs/.vitepress/notice-versions.json'
assert checksum(INDEX)=='0e68614437218d2eb7881efec4b911a76b1e9f42f6ac571a8b267034ff23a6e1'
star, asset, evaluation, translation = read(INDEX)
old156 = read(HERE/'reader-156-157-check-20261215.json')
old154 = read(HERE/'reader-runs-20261227-examples.json')['entries'][1]


def reserve(i, root, log):
    assert i==21
    lesson=(ROOT/'docs/zh-cn/labs/reservation-translation.md').read_text('utf8')
    calls=[c for c in old156['first']['calls'] if c['key']=='translation']
    assert len(calls)==4
    queue=root/'runs/new-reader-F'
    new_rows=[]
    processed=0
    for k,c in enumerate(calls):
        cmd=c['command']
        assert 'python -B -X utf8 '+cmd+'\n' in lesson
        invoke(root,cmd,log)
        if k in (1,2):
            state=read(queue/'summary.json')
            count=len((queue/'responses.jsonl').read_bytes().splitlines())
            assert state['pending_rows']==16-count
            new_rows.append(count-processed)
            processed=count
    report=read(queue/'report.json')['summary']
    old=old156['translation']
    assert (report['total'],report['missing'],report['unknown_grammar'],report['joint_rate'])==(16,11,5,0)
    assert new_rows==old['new_rows'][:2]==[4,12]
    assert state['statuses']==old['statuses']=={'budget_exhausted':11,'eos':5}
    responses=checksum(queue/'responses.jsonl')
    assert responses==old['responses']==checksum(root/'runs/ptq-probes-v1/fusion-int4/queue/responses.jsonl')
    return dict(processed=processed,new_rows=new_rows,responses=responses,statuses=state['statuses'],
                unknown=report['unknown_grammar'],joint_rate=report['joint_rate'],
                controls=checksum(root/'scored-controls/summary.json'))


def door(base, row):
    log=[]
    source=PUBLIC/row['path']
    assert checksum(source)==row['current']
    with TemporaryDirectory(prefix='门洞 ',dir=base) as tmp:
        folder=Path(tmp)
        inputs={}
        with ZipFile(source) as z:
            for f in z.infolist():
                path=folder/f.filename
                assert path.resolve().is_relative_to(folder) and not f.is_dir() and not path.exists()
                raw=z.read(f)
                if path.suffix=='.py':
                    compare_script(None,f.filename,raw)
                inputs[f.filename]=sha(raw)
                path.parent.mkdir(exist_ok=True,parents=True)
                with path.open('xb') as sink:
                    sink.write(raw)
        if row==asset:
            cmd='run.py render --asset assets/M_dual1 --targets targets.json --out rendered'
            assert 'python '+cmd in (folder/'ASSETS.txt').read_text('utf8')
            invoke(folder,cmd,log)
            out=folder/'rendered'
        else:
            root=folder/'155-doorway-world'
            cmd='run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode single --split test --out my-evaluation'
            lesson=(ROOT/'docs/zh-cn/labs/doorway-world.md').read_text('utf8')
            out=root/'my-evaluation'
            for c in [cmd+' --max-worlds 1',cmd,cmd]:
                assert 'python -B '+c+'\n' in lesson
                invoke(root,c,log)
        added=inputs_after(folder,inputs)
        tree={p.relative_to(out).as_posix():checksum(p) for p in out.rglob('*') if p.is_file()}
        assert added>=len(tree)>0
        result=dict(zip=row['path'],sha256=row['current'],members=len(inputs),tree=stable(inputs),
                    commands=log,added=added,outputs=len(tree),output_tree=stable(tree))
    assert not folder.exists()
    return result


def finish(work):
    a,b=read(work/'20.json'),read(work/'21.json')
    assert a['environment']==b['environment']==environment()
    assert a['driver']==old154['driver'] and b['driver']==checksum(SELF)
    results=[a['record'],read(work/'assets.json'),read(work/'evaluation.json'),b['record']]
    for row,record in zip(read(INDEX),results,strict=True):
        assert record['zip']==row['path'] and record['sha256']==row['current']==checksum(PUBLIC/row['path'])
    before=old154['record']
    after=a['record']
    assert before['sha256']==star['previous']
    assert old156['first']['packages']['translation']['sha256']==translation['previous']
    assert after['evidence']==before['evidence']
    for key in ['command','exit']:
        assert [c[key] for c in before['commands']]==[c[key] for c in after['commands']]
    save(SELF.with_suffix('.json'),dict(index=checksum(INDEX),driver=checksum(SELF),star_driver=a['driver'],
        environment=environment(),records=results))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    work=Path(sys.argv[1]).resolve(strict=True)
    assert not work.is_relative_to(ROOT)
    action=sys.argv[2]
    if action=='translation':
        record=run(work,21,reserve)
        save(work/'21.json',dict(environment=environment(),driver=checksum(SELF),row=21,record=record))
    elif action in ('assets','evaluation'):
        save(work/(action+'.json'),door(work,asset if action=='assets' else evaluation))
    elif action=='finish':
        finish(work)
    else:
        raise ValueError(action)
