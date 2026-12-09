"""Recheck the cited bytes and three specific claims. No training, sampling, or checkpoint loading."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

INDEX=ROOT/'labs/119-failure-evidence/archived-cases-v1.json'


def ppo(case):
    path=Path('labs/61-ppo-clipping/outputs/cpu-formal-v1')
    report=ROOT/path/'report.json'
    note=(ROOT/case['evidence'][0]['path']).read_text(encoding='utf8')
    before=digest(report)
    assert before in note and "ValueError:" in note and "relative_to" in note
    verify=ROOT/'labs/61-ppo-clipping/verify_saved.py'
    def check(directory):
        return json.loads(subprocess.check_output([sys.executable,'-B','-S','-X','utf8',verify,directory],
                                                  cwd=ROOT,timeout=60))
    relative=check(path)
    assert check(ROOT/path)==relative
    assert relative['report']['sha256']==before==digest(report)
    assert not relative['verifier_identity']['report_rewritten'] and relative['new_optimizer_steps']==0
    assert relative['mechanism_checks']==32 and relative['status']=='verified'
    return dict(relative_equals_absolute=True,current_reader=relative,reran_old_failure=False)


def dpo(case):
    folder=ROOT/'labs/55-dpo'
    before=ROOT/case['evidence'][2]['path']
    after=ROOT/case['evidence'][3]['path']
    assert read(ROOT/case['evidence'][0]['path'])==case['observed']
    assert after==folder/'dpo.py'
    sys.path.insert(0,str(folder))
    try:
        old=runpy.run_path(str(before))['identity']
        new=runpy.run_path(str(after))['identity']
        # The archived code was moved under research/. Resolve both functions against the same
        # present-day path inventory. Compare a pair within each version, not hashes across releases.
        old.__globals__.update(HERE=folder,ROOT=ROOT)
        original=read(folder/'fixture.json')
        altered=copy.deepcopy(original)
        assert altered['labels_unshifted'][0][2]==5
        altered['labels_unshifted'][0][2]=4
        old_equal=old(original)==old(altered)
        new_equal=new(original)==new(altered)
        assert old_equal and not new_equal
        old_obj=old(original)
        new_obj=new(original)
        old_snapshot=copy.deepcopy(old_obj)
        new_snapshot=copy.deepcopy(new_obj)
        original['vocabulary'][3]='different-local-copy'
        assert old_obj!=old_snapshot and new_obj==new_snapshot
        return dict(in_memory_only=True,mutation='labels_unshifted[0][2]: 5 to 4',
                    original_fixture_sha256=digest(folder/'fixture.json'),same_current_source_paths=True,
                    before_equal=old_equal,after_equal=new_equal,after_snapshot_stable=True,before_alias_seen=True,
                    torch=new_snapshot['runtime']['torch'],scope='identity functions only; no label validation, training or model creation')
    finally:
        sys.path.pop(0)


def lora(case):
    prior=read(ROOT/case['evidence'][0]['path'])
    replay=HERE/'part17-lab117/original.json'
    assert digest(replay)==read(HERE/'part17-lab117/audit.json')['runs']['original']['projection_sha256']
    second=read(replay)
    matches=[]
    for item in case['observed']:
        _,cases,i,controls,j=item['pointer'].split('/')
        assert cases=='cases' and controls=='sensitivity_controls'
        row=prior[cases][int(i)]
        control=row[controls][int(j)]
        assert control==second[cases][int(i)][controls][int(j)]
        observed=dict(pointer=item['pointer'],zero_b=row['zero_b_control'],reference_variant=control['reference_variant'],
                      passed=control['comparison']['passed'],max_abs_error=control['comparison']['max_abs_error'])
        assert observed==item
        matches.append(observed)
    assert len(matches)==4
    return dict(prior_matches_replay=matches,replay_sha256=digest(replay),new_forward=False)


if __name__=='__main__':
    assert not sys.flags.optimize
    cases=read(INDEX)['cases']
    files={entry['path']:entry for c in cases for entry in c['evidence']}
    assert len(files)==6
    for name,entry in files.items():
        path=ROOT/name
        assert path.stat().st_size==entry['bytes'] and digest(path)==entry['sha256']
    result=dict(script=digest(Path(__file__)),index=digest(INDEX),checked={k:v['sha256'] for k,v in files.items()},
                ppo=ppo(cases[0]),dpo=dpo(cases[1]),lora=lora(cases[2]))
    assert all(digest(ROOT/name)==h for name,h in result['checked'].items())
    write(HERE/'part17-lab119-history.json',result)
    print('6 evidence files, both PPO paths, DPO identity before/after, 4 LoRA pointers checked')
