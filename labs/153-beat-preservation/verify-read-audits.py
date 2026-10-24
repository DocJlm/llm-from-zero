"""Inspect actual Python-open logs and exercise forbidden neighboring reads."""
from pathlib import Path
import argparse,json,shutil
from protocol import *
from runtime_data import Inputs,CONTRACT,contract
from views import View
from read_audit import Gate
import checkpoint as ck

def verify(views,runs,output):
    out=new_dir(output);views=Path(views).resolve();runs=Path(runs).resolve();reports=[];checks=[]
    for arm in ('timed','pooled'):
        for suffix in ('cont-v2','part-v2','resume-v2','G-v2','E-v2'):
            folder=runs/(arm+'-'+suffix);events=parse_json((folder/'actual-opens.json').read_bytes());assert events and all(e['allowed'] for e in events)
            is_sample=suffix in ('G-v2','E-v2');keys=['smoke'+suffix[0]] if is_sample else ['trainG','trainE','devG','devE'];allowed_roots=[(views/k).resolve() for k in keys]
            data_events=[e for e in events if Path(e['path']).is_relative_to(views)]
            assert data_events and all(any(Path(e['path']).is_relative_to(root) for root in allowed_roots) and not e['write'] for e in data_events)
            assert not any(Path(e['path']).is_relative_to(ck.ROOT/'data-v1') for e in events)
            if is_sample:
                assert not any('/targets/' in Path(e['path']).as_posix() for e in events)
                if suffix=='G-v2':assert not any(Path(e['path']).suffix in ('.wav','.npy') and Path(e['path']).is_relative_to(views) for e in events)
            reports.append({'run':folder.name,'actual_open_events':len(events),'view_reads':len(data_events),'allowed_view_keys':keys,'master_reads':0,'forbidden_reads':0,'sample_has_target_reads':False if is_sample else None})
    gate=Gate([ck.ROOT.parent,views],allowed=[CONTRACT]);before={}
    with gate.active('boundary-probes'):
        inputs=Inputs(views/'smokeG','smokeG',gate);inputs.conditions([inputs.ids[0]])
        forbidden=[ck.ROOT/'data-v1/worlds.jsonl',ck.ROOT/'data-v1/source/w0456.wav',ck.ROOT/'data-v1/target/t003649.npy',views/'smokeE/inputs/source/w0456.wav',views/'trainG/targets/r000000.npy']
        for path in forbidden:
            try:path.read_bytes()
            except PermissionError:checks.append({'name':'blocked read '+str(path),'passed':True})
            else:raise AssertionError('forbidden read allowed: '+str(path))
        frame=next(name for name,spec in inputs.view.store.files.items() if spec['role']=='frame');frame_path=inputs.root/frame;original=frame_path.read_bytes()
        try:
            with frame_path.open('wb') as handle:handle.write(b'wrong')
        except PermissionError:checks.append({'name':'blocked write to allowed input','passed':True})
        else:raise AssertionError('input write allowed')
        assert frame_path.read_bytes()==original
    write_json(out/'probe-opens.json',gate.events)
    # Re-sign a local copy to reach View's structural validation, independently
    # of the stronger external identity binding used by production entrypoints.
    for name,tokens in [('empty-token-list',[]),('null-token-list',None)]:
        copied=out/name;shutil.copytree(views/'smokeG',copied);m=parse_json((copied/'manifest.json').read_bytes());rows=jsonl_read((copied/'requests.jsonl').read_bytes());rows[0]['tokens']=tokens;raw=jsonl_bytes(rows);(copied/'requests.jsonl').write_bytes(raw);m['files']['requests.jsonl'].update(sha256=sha(raw),bytes=len(raw));m.pop('identity');m['identity']=sha(canonical(m));(copied/'manifest.json').write_bytes(canonical(m))
        try:View(copied)
        except ProtocolError as exc:checks.append({'name':name,'passed':True,'error':str(exc)})
        else:raise AssertionError(name+' accepted')
    assert sum(not e['allowed'] for e in gate.events)==6
    report={'passed':True,'runs':reports,'boundary_checks':checks,'boundary_check_count':len(checks),'actual_denied_opens':6,'neural_calls':0,'scope':'Python open audit under declared roots; not an OS sandbox or native-library read interception'}
    write_json(out/'results.json',report);print(json.dumps({'passed':True,'runs':len(reports),'boundary_checks':len(checks),'denied_opens':6}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--views',required=True);p.add_argument('--runs',required=True);p.add_argument('--output',required=True);a=p.parse_args();verify(a.views,a.runs,a.output)
