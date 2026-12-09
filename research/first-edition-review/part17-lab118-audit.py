"""Replay the public v1 archive and cross-check the supplemental enumeration independently."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys
import runpy

from part17_reader_zip import HERE,ROOT,digest,read,write,refuse_overwrite

NAME='118-controlled-comparisons'
LAB=Path('labs')/NAME
SITE=ROOT/'docs/public'/LAB
DIST=ROOT/'docs/.vitepress/dist'/LAB
CLI=[sys.executable,'-B','-S','-X','utf8']
KEYS=['00','10','01','11']
IDS=[f'Q{i}' for i in range(1,9)]
COLUMNS=['a_at_b0','a_at_b1','b_at_a0','b_at_a1','a_balanced_average','b_balanced_average',
         'interaction_difference_of_differences','joint_vs_base','sum_of_full_model_drops']


def extract(root):
    for line in (SITE/'SHA256SUMS.txt').read_text().splitlines():
        h,n=line.split()
        assert Path(n).name==n and digest(SITE/n)==digest(DIST/n)==h
    archive=SITE/'controlled-comparisons-v1.zip'
    members={}
    with ZipFile(archive) as z:
        assert len(z.namelist())==len(set(z.namelist()))==10 and z.testzip() is None
        for n in z.namelist():
            dest=(root/n).resolve()
            assert dest.is_relative_to(root)
            raw=z.read(n)
            if n not in ['START.txt','SOURCES.txt']:
                assert (ROOT/n).read_bytes()==raw
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:
                f.write(raw)
            members[n]=digest(dest)
    tests=subprocess.run(CLI+[LAB/'test_compare_v1.py'],cwd=root,capture_output=True,check=True,timeout=30)
    checks=[line.split()[0] for line in tests.stderr.decode().splitlines() if line.endswith(' ... ok')]
    assert len(checks)==8 and tests.stderr.strip().endswith(b'OK')
    return dict(sha256=digest(archive),members=members,tests=checks)


def replay(root):
    src=LAB/'author-table-v1.json'
    runner=LAB/'compare_v1.py'
    out=root/'observed'
    cmd=CLI+[runner,'--input',src,'--output',out]
    stdout=json.loads(subprocess.check_output(cmd,cwd=root,timeout=20))
    observed=read(out/'report.json')
    previous=read(root/LAB/'results/reference-v1/execution/report.json')
    for k in ['question','parent','rng','source']:
        assert previous[k]==observed[k]
    for k in ['question','parent']:
        assert stdout[k]==observed[k]['contrasts']
    assert not observed['model_executed'] and not observed['training_executed'] and observed['confidence_interval'] is None
    assert digest(root/src)==digest(out/'input.json')==observed['source']['input_sha256']
    assert digest(root/runner)==digest(out/runner.name)==observed['source']['script_sha256']
    assert refuse_overwrite(cmd,root,out)
    design=read(root/LAB/'study-design-v1.json')
    assert design['status']=='design_only_not_executed' and design['fixed_checkpoint_design']['checkpoint'] is None
    assert all(c['status']=='not_executed' for c in design['controls'])
    ext=design['training_extension']
    assert ext['planned_training_runs']==4*3 and ext['planned_evaluation_records']==4*3*8*2
    rng=observed['rng']
    generator=Random(0)
    init=[generator.random(),generator.random()]
    state=generator.getstate()
    aux=Random(1)
    independent=[aux.random() for i in range(3)]
    for label,extra in [('two',False),('three',True)]:
        generator.setstate(state)
        prefix=init+([generator.random()] if extra else [])
        shared=[generator.random() for i in range(3)]
        for kind,expected in [('shared',shared),('separate',independent)]:
            assert rng[f'{kind}_{label}_draws']==dict(initialization_draws=prefix,augmentation_draws=expected)
    assert rng['shared_two_draws']['augmentation_draws'][1:]==rng['shared_three_draws']['augmentation_draws'][:2]
    assert not rng['shared_next_stream_equal'] and rng['separate_next_stream_equal'] and not rng['independence_claim']
    return dict(report=observed,report_sha256=digest(out/'report.json'),refused=True,
                matched_previous=['question','parent','rng','source'],restored_streams=4,design_executed=False)


def row_terms(w,x,y,z):
    # In order 00,10,01,11. Analyze paired scores first, without any group averages.
    return (x-w,z-y,y-w,z-x,x-w+z-y,y-w+z-x,w+z-x-y,z-w,2*z-y-x)


def verify(data,summary,hidden,weights):
    scores={f"{c['a']}{c['b']}":c['scores'] for c in data['cells']}
    vectors=[row_terms(*(scores[k][q] for k in KEYS)) for q in IDS]
    assert list(summary['per_question_interaction'][q] for q in IDS)==[v[6] for v in vectors]
    for i,name in enumerate(COLUMNS):
        value=F(sum(m*v[i] for m,v in zip(weights,vectors)),sum(weights)*(2 if i in (4,5) else 1))
        assert summary['contrasts'][name]==str(value),(hidden,name)
    for key in KEYS:
        assert F(summary['means'][key])==F(sum(m*scores[key][q] for m,q in zip(weights,IDS)),sum(weights))
    return F(summary['contrasts'][COLUMNS[6]])


def histogram(data,hidden,weights):
    sign={'00':1,'11':1,'10':-1,'01':-1}
    base=0
    for cell in data['cells']:
        key=f"{cell['a']}{cell['b']}"
        if key!=hidden:
            base+=sign[key]*sum(cell['scores'][q]*w for q,w in zip(IDS,weights))
    hist=Counter()
    for u,v in product(range(5),repeat=2):
        value=F(base+sign[hidden]*(weights[0]*u+weights[-1]*v),sum(weights))
        hist[value]+=comb(4,u)*comb(4,v)
    return hist


def audit(root):
    sys.path.insert(0,str(root/LAB))
    try:
        compare=runpy.run_path(str(root/LAB/'compare_v1.py'))['summarize']
    finally:
        sys.path.pop(0)
    original=read(root/LAB/'author-table-v1.json')
    extra=ROOT/LAB/'missing_cell.py'
    script=root/LAB/extra.name
    script.write_bytes(extra.read_bytes())
    runs={}
    for key in KEYS:
        known=[c for c in original['cells'] if f"{c['a']}{c['b']}"!=key]
        incomplete=dict(original,cells=known)
        path=root/'missing.json'
        write(path,incomplete)
        cmd=CLI+[LAB/'compare_v1.py','--input',path,'--output','should-not-exist']
        bad=subprocess.run(cmd,capture_output=True,cwd=root,timeout=20)
        assert bad.returncode and b'four_conditions_required' in bad.stderr and not (root/'should-not-exist').exists()
        report=json.loads(subprocess.check_output(CLI+[script,'--hide',key],cwd=root,timeout=20))
        assert report['order']==IDS and report['hidden']==key and report['number_of_completions']==256
        for mode,weights in [('question',[1]*8),('parent',[2]*4+[1]*4)]:
            counts=Counter()
            for bits in product([0,1],repeat=8):
                cell=dict(a=int(key[0]),b=int(key[1]),scores=dict(zip(IDS,bits)))
                data=dict(incomplete,cells=[cell,*known])
                summary=compare(data,mode)
                value=verify(data,summary,key,weights)
                counts[value]+=1
                code=''.join(map(str,bits))
                if code in report['examples']:
                    assert report['examples'][code][mode]==dict(mean=summary['means'][key],interaction=str(value))
            assert counts==histogram(original,key,weights)
            assert report[mode]==dict(minimum=str(min(counts)),maximum=str(max(counts)),zero=counts[0],
                                      counts={str(k):v for k,v in counts.items()})
        runs[key]=report
        # If the concealed scores were all reversed, the set of completions must be identical.
        changed=read(root/LAB/'author-table-v1.json')
        for cell in changed['cells']:
            if f"{cell['a']}{cell['b']}"==key:
                cell['scores']={q:1-v for q,v in cell['scores'].items()}
        altered=root/'inverted'
        altered.mkdir(exist_ok=True)
        for source in [script,root/LAB/'compare_v1.py']:
            (altered/source.name).write_bytes(source.read_bytes())
        write(altered/'author-table-v1.json',changed)
        assert json.loads(subprocess.check_output(CLI+[altered/script.name,'--hide',key],cwd=altered,timeout=20))==report
    assert [runs['11'][m]['zero'] for m in ('question','parent')]==[28,10]
    assert [runs['11']['examples'][s]['parent']['interaction'] for s in ('11001111','11111100')]==['-1/6','0']
    cmd=CLI+[script,'--hide','01','--example','00000000','--example','11111111']
    examples=json.loads(subprocess.check_output(cmd,cwd=root,timeout=20))['examples']
    for mode,ends in [('question',['3/4','-1/4']),('parent',['2/3','-1/3'])]:
        assert [examples[s][mode]['interaction'] for s in ['00000000','11111111']]==ends
    for code in ['0','1100x110','111111111']:
        bad=subprocess.run(CLI+[script,'--example',code],cwd=root,capture_output=True,timeout=20)
        assert bad.returncode and b'eight binary digits' in bad.stderr
    assert original==read(root/LAB/'author-table-v1.json')
    a,b,c,d=[F(v,10) for v in [2,3,3,4]]
    def odds(p):
        return p/(1-p)
    ratio=odds(a)*odds(d)/(odds(b)*odds(c))
    assert a+d-b-c==0 and ratio==F(49,54)
    return dict(by_hidden_cell=runs,missing_rejections=4,invalid_examples_rejected=3,
                concealed_cell_inversions_unchanged=4,examples_01=examples,
                hypothetical_tables=4*256,contrast_checks=4*256*2*len(COLUMNS),odds_ratio=str(ratio))


if __name__=='__main__':
    assert not sys.flags.optimize
    with TemporaryDirectory(prefix='lab118-') as tmp:
        directory=Path(tmp).resolve()
        proof=dict(archive=extract(directory),execution=replay(directory),enumeration=audit(directory),
                   script=digest(Path(__file__)),helper=digest(HERE/'part17_reader_zip.py'),
                   plan=digest(HERE/'part17-lab118-plan.md'),supplement=digest(ROOT/LAB/'missing_cell.py'))
        write(HERE/'part17-lab118-audit.json',proof)
        for k,entry in proof['enumeration']['by_hidden_cell'].items():
            print(k,*[(entry[m]['minimum'],entry[m]['maximum'],entry[m]['zero']) for m in ('question','parent')])
