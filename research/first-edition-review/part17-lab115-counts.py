"""Audit the production ZIP using integer numerators, with two distinct 2^16 sweeps. No model runs."""
from collections import Counter
from hashlib import sha256
import json
from math import comb, gcd
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=Path('labs/115-research-question')
SITE=ROOT/'docs/public/labs/115-research-question'
DIST=ROOT/'docs/.vitepress/dist/labs/115-research-question'
ARCHIVE=DIST/'research-question-v1.zip'


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def ratio(n,d):
    if not d:
        return None
    common=gcd(n,d)
    a,b=n//common,d//common
    return str(a) if b==1 else f'{a}/{b}'


def sweeps(data, summarize):
    rows=data['cases']
    assert [r['question_id'] for r in rows]==[f'Q{i+1}' for i in range(8)]
    assert [r['parent_id'] for r in rows]==['P1']*2+['P2']*2+['P3']*4
    groups=[range(2),range(2,4),range(4,8)]
    old=[r[k] for r in rows for k in ('A','B')]
    # A and B occupy consecutive bits for each question. Timeout counts as zero in the task outcome.
    unknown={'state':'not_run','success':None}
    binary=[{'state':'complete','success':bool(i)} for i in range(2)]
    counts=Counter()
    example=None
    for sweep in ('unresolved','binary'):
        for mask in range(1<<16):
            cells=[(unknown if mask>>i&1 else old[i]) if sweep=='unresolved'
                   else binary[mask>>i&1] for i in range(16)]
            for i,r in enumerate(rows):
                r['A'],r['B']=cells[2*i:2*i+2]
            result=summarize(data)
            assert result['model_execution'] is False
            assert result['planned_questions']==8 and result['parent_materials']==3
            for col,k in enumerate(('A','B')):
                part=cells[col::2]
                nums=Counter(t['state'] for t in part)
                successes=sum(t['success'] is True for t in part)
                missing=nums['not_run']
                known=nums['complete']
                assert result['conditions'][k]==dict(planned=8, complete=known,timeout=nums['timeout'],
                    not_run=missing,success=successes,task_success=None if missing else ratio(successes,8),
                    task_success_bounds=[ratio(successes,8),ratio(successes+missing,8)],
                    completion_fraction=ratio(known,8),success_given_complete=ratio(successes,known))
            # Resolve each missing cell against and then in favor of B. This also checks rows missing both.
            low=high=0
            diffs=[]
            for i in range(8):
                a,b=cells[2*i:2*i+2]
                x=int(b['success'] is True)-int(a['success'] is True)
                low+=x-int(a['state']=='not_run')
                high+=x+int(b['state']=='not_run')
                diffs.append(None if 'not_run' in (a['state'],b['state']) else x)
            assert result['difference_bounds']==[ratio(low,8),ratio(high,8)]
            assert result['paired_differences']==diffs
            for pid,group in enumerate(groups,1):
                vals=[diffs[i] for i in group]
                assert result['parent_differences'][f'P{pid}']==(None if None in vals else ratio(sum(vals),len(vals)))
            if None in diffs:
                assert result['question_weighted_difference'] is result['equal_parent_difference'] is None
                counts['with_unresolved_cells']+=1
            else:
                # Each P1/P2 question contributes 2/12. Each P3 question contributes 1/12.
                q=sum(diffs)
                p=2*sum(diffs[:4])+sum(diffs[4:])
                assert result['question_weighted_difference']==ratio(q,8)
                assert result['equal_parent_difference']==ratio(p,12)
                if sweep=='binary':
                    if q*p<0:
                        counts['opposite_sign']+=1
                        if q>0 and example is None:
                            example=dict(mask=mask,A=[int(c['success']) for c in cells[::2]],
                                         B=[int(c['success']) for c in cells[1::2]],deltas=diffs,
                                         question_difference=ratio(q,8),parent_difference=ratio(p,12))
                    elif (q==0)!=(p==0):
                        counts['only_one_tie']+=1
                    else:
                        counts['same_sign_including_both_tied']+=1
            counts[sweep]+=1
    assert counts['with_unresolved_cells']==65535 and counts['binary']==counts['unresolved']==65536
    assert example is not None
    # u = B successes - A successes on the first four questions.
    # u+4 counts B successes plus A failures on eight binary cells. Repeat for v on P3.
    cross=Counter()
    reversed_cases=[]
    for u in range(-4,5):
        for v in range(-4,5):
            weight=comb(8,u+4)*comb(8,v+4)
            if (u+v)*(2*u+v)<0:
                cross['opposite_sign']+=weight
                reversed_cases.append(dict(first_four=u,last_four=v,assignments=weight))
            elif (u+v==0)!=(2*u+v==0):
                cross['only_one_tie']+=weight
            else:
                cross['same_sign_including_both_tied']+=weight
    assert sum(cross.values())==2**16 and all(counts[k]==v for k,v in cross.items())
    return dict(counts=dict(counts), independent_binomial_check=dict(cross),
                opposite_groups=reversed_cases, constructed_example=example)


def main():
    assert not sys.flags.optimize
    for line in (SITE/'SHA256SUMS.txt').read_text().splitlines():
        h,n=line.split()
        assert sha(SITE/n)==sha(DIST/n)==h
    with TemporaryDirectory(prefix='lab115-') as work:
        root=Path(work).resolve()
        with ZipFile(ARCHIVE) as z:
            assert z.testzip() is None and len(z.namelist())==9
            for n in z.namelist():
                path=(root/n).resolve()
                assert path.is_relative_to(root)
                data=z.read(n)
                if n!='START.txt':
                    assert data==(ROOT/n).read_bytes(),n
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(data)
        cli=[sys.executable,'-B','-S','-X','utf8']
        tests=subprocess.run(cli+[LAB/'test_summary_v1.py'],cwd=root,capture_output=True,check=True)
        assert b'Ran 8 tests' in tests.stderr and tests.stderr.strip().endswith(b'OK')
        src=LAB/'author-cases-v1.json'
        runner=LAB/'summarize_v1.py'
        original=json.loads((root/src).read_bytes())
        design=json.loads((root/LAB/'study-question-v1.json').read_bytes())
        assert design['status']=='design_only' and not design['model_execution'] and design['actual_results'] is None
        reports={}
        for name in ['author','change_Q6B_only']:
            if name!='author':
                original['cases'][5]['B']['state']='not_run'
                src=Path('my-cases.json')
                (root/src).write_text(json.dumps(original),encoding='utf8')
            args=cli+[runner,'--input',src,'--output',name]
            got=json.loads(subprocess.check_output(args,cwd=root))
            files={p.name:sha(p) for p in (root/name).iterdir()}
            assert got==json.loads((root/name/'report.json').read_bytes())
            assert files['input.json']==sha(root/src)==got['input_sha256']
            assert files[runner.name]==sha(root/runner)
            if name=='author':
                assert got==json.loads((root/LAB/'results/reference-v1/summary/report.json').read_bytes())
            else:
                assert got['difference_bounds']==['3/8','1/2'] and got['equal_parent_difference'] is None
            fail=subprocess.run(args,cwd=root,capture_output=True)
            assert fail.returncode and b'FileExistsError' in fail.stderr
            assert files=={p.name:sha(p) for p in (root/name).iterdir()}
            reports[name]=got
        summaries=sweeps(json.loads((root/LAB/'author-cases-v1.json').read_bytes()),runpy.run_path(str(root/runner))['summarize'])
        out=dict(archive=sha(ARCHIVE),source=sha(Path(__file__)),model_execution=False,tests=8,
                 duplicate_output_rejected_unchanged=2,cli=reports,**summaries)
        (HERE/'part17-lab115-counts.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
        print(summaries)


if __name__=='__main__':
    main()
