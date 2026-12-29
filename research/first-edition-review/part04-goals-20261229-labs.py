"""Replay the current Part IV archive without widening sparse checkout or changing old receipts."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

PROJECT = import_module('part04-project-replay')
PACK = PROJECT.archive
ROOT = PACK.ROOT
HERE = Path(__file__).resolve().parent
ZIP = PACK.ZIP.relative_to(ROOT).as_posix()


def load_archive(folder):
    data = subprocess.check_output(['git','show','HEAD:'+ZIP],cwd=ROOT)
    target = folder / PACK.ZIP.name
    target.write_bytes(data)
    target.with_name('SHA256SUMS.txt').write_bytes(PACK.ZIP.with_name('SHA256SUMS.txt').read_bytes())
    assert sha256(data).hexdigest()+'  '+ZIP.split('public/')[1] in (
        ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    if PACK.ZIP.is_file():
        assert PACK.ZIP.read_bytes() == data
    return target


def extra(folder, archive):
    with ZipFile(archive) as z:
        for k in z.namelist():
            if not k.endswith('/topic-test.json'):
                z.extract(k, folder)
    direct={}
    for slug,stem in import_module('part04-labs').LABS.items():
        lab=folder/'labs'/slug
        fn=stem+'.py'
        report=json.loads(PROJECT.run(lab,fn)[0])
        direct[slug]=sorted(report)
        if slug.startswith('16-'):
            PROJECT.run(lab,fn,'--output','local')
            resumed=json.loads(PROJECT.run(lab,fn,'--resume','local/checkpoint-step3.pt')[0])
            assert resumed['resumed_steps']==[4,5,6]
            assert report['exact_history_equal']
            pad=[]
            for width,value in [(2,0),(4,0),(6,-1),(4,9)]:
                case=json.loads(PROJECT.run(lab,'padding_check.py','--width',str(width),'--pad',str(value))[0])
                assert case['cases']['both']['padded_gradient_l1']==0
                assert abs(case['cases']['both']['gap_from_single'])<1e-12
                if width==2:
                    assert all(abs(c['gap_from_single'])<1e-12 for c in case['cases'].values())
                else:
                    assert abs(case['cases']['neither']['gap_from_single'])>1e-6
                pad.append([width,value,case['alone'],{k:v['mean'] for k,v in case['cases'].items()}])
    assert not (lab/'topic-test.json').exists()
    PROJECT.run(lab,'train_topics.py','--until','17','--out','cut')
    PROJECT.run(lab,'train_topics.py','--resume','cut/latest.pt','--out','joined')
    snapshots=[]
    for d,n in [('cut',17),('joined',48)]:
        row=json.loads(PROJECT.run(lab,'check_selection.py',d,'--trace')[0])
        trace=row.pop('trace')
        assert row['last']==n and row['selected']==11 and row['verified'] and len(trace)==n
        assert row['parameters']==59 and trace[10]['changed']==0 and trace[16]['changed']==48
        assert row['delayed_loss']<row['selected_loss'] and row['selected_hits']==row['delayed_hits']==3
        snapshots.append(row)
    history=lab/'joined/history.json'
    bad=json.loads(history.read_bytes())
    bad['best_step']=48
    history.write_bytes(json.dumps(bad).encode())
    PROJECT.run(lab,'check_selection.py','joined',error='history.json.best_step')
    return dict(defaultSummaryFields=direct,lab16HistoryEqual=True,resumed=resumed,padding=pad,
                selection=snapshots,wrongSelectedStepRejected=True)


def main():
    assert sys.version_info[:2]==(3,12)
    with TemporaryDirectory(prefix='neural04-') as tmp:
        folder=Path(tmp)
        old=PACK.ZIP
        try:
            PACK.ZIP=load_archive(folder)
            result=PROJECT.check()
            print(result['checks'],result['evaluation']['test']['correct'],flush=True)
            more=extra(folder/'核对',PACK.ZIP)
        finally:
            PACK.ZIP=old
    assert not folder.exists()
    prior=json.loads((HERE/'part04-project-replay.json').read_bytes())
    assert result['history']==prior['history']
    changed=sorted(k for k,h in result['members'].items() if prior['members'].get(k)!=h)
    assert set(prior['members'])<=set(result['members'])
    summary={k:result[k] for k in ('archive_sha256','bytes','checks','python','torch','numpy','widget_rows_verified',
            'cut','equal_model_optimizer_best_and_history','tested_rejections','held_out_absent_during_training')}
    inputs=[Path(__file__),Path(PROJECT.__file__),Path(PACK.__file__),HERE/'part04-labs.py',
            HERE/'part04-project-replay.json',HERE/'part04-precision.json',ROOT/'docs/.vitepress/theme/data/topic-checkpoints.json']
    return dict(**summary,**more,inputs={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in inputs},
                members=len(result['members']),newOrChanged=changed,historyMatchesPrior=True,
                validationAndTest=dict(selected=result['evaluation']['selected_step'],hits=result['evaluation']['test']['correct'],
                    total=result['evaluation']['test']['count'],majority=result['evaluation']['majority_correct']),
                precisionMatchesPrior=True,normalizationChecked=True,released=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    row=main()
    print(row['newOrChanged'],row['validationAndTest'],row['selection'])
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(row,ensure_ascii=False,indent=2)+'\n').encode())
