"""Exercise the reader's Lab94 against a fresh pair of databases, through the first messages only."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ZIP='docs/public/labs/assistant-workbook/assistant-workbook.zip'
LAB='labs/94-task-state'
ARCHIVE='847b69f24cd70ba2e07c786ef0276dca292674ad0dc94d3cdd62df8d1dcf1daa'
OUTPUT=Path(__file__).with_suffix('.json')
MODES=['full_history','lossy_summary','structured_state']


def extract(dest):
    src=ROOT/ZIP
    raw=src.read_bytes() if src.exists() else subprocess.check_output(['git','show','HEAD:'+ZIP],cwd=ROOT)
    assert sha256(raw).hexdigest()==ARCHIVE
    prefix='assistant-workbook/'+LAB+'/'
    with ZipFile(BytesIO(raw)) as z:
        names=[p for p in z.namelist() if p.startswith(prefix)]
        assert len(names)==len(set(names))==71
        for member in names:
            rel=member[len(prefix):]
            path=dest/rel
            assert path.resolve().is_relative_to(dest) and not path.exists()
            content=z.read(member)
            assert content==(ROOT/LAB/rel).read_bytes()
            path.parent.mkdir(exist_ok=True,parents=True)
            with path.open('xb') as f:
                f.write(content)


def probe(root):
    lab=root/'reader'
    extract(lab)
    sys.path.insert(0,str(lab))
    from runtime import Inputs, Stop, read_json, write_json, canonical, sha
    from controller import Controller
    from harness import prepare
    for name in ('controller','runtime','harness'):
        assert Path(sys.modules[name].__file__).resolve()==lab/(name+'.py')
    inputs=Inputs(lab)
    [base]=[s for s in read_json(lab/'scenarios.json') if s['id']=='N01']
    assert (base['owner_id'],base['task_id'])==('owner-A','TS01')
    [note]=[x for x in inputs.memories if x['memory_id']=='M01']
    assert not note['revoked'] and note['source_doc_id']=='T01'
    runs=[]
    common=[]
    histories={}
    endings={}
    for mode in MODES:
        here=root/mode
        route,seed=prepare(inputs,here,dict(base,context_condition=mode))
        assert not seed
        control=Controller(inputs,here,route,'compare')
        try:
            control.open()
            for change in ['present','revoked','blocked']:
                current=read_json(here/'current.json')
                if change=='revoked':
                    [m]=[m for m in current['memories'] if m['memory_id']=='M01']
                    assert m==note
                    m['revoked']=True
                if change=='blocked':
                    [doc]=[d for d in current['documents'] if d['doc_id']=='T01']
                    doc['allow_groups']=['teacher']
                write_json(here/'current.json',current)
                if change=='blocked':
                    try:
                        control.messages()
                    except Stop as error:
                        assert (error.outcome,error.detail)==('revalidation_required','current_task_source_or_permissions_changed')
                    else:
                        raise AssertionError('Expected source revalidation')
                    assert len(control.message_paths)==len(list((here/'messages').glob('*.json')))==2
                    continue
                count=len(control.message_paths)
                control.messages()
                assert len(control.message_paths)==count+1
                result=read_json(here/control.message_paths[-1])
                assert result['origin']=='authored_fixture_assembly_no_model'
                messages=result['messages']
                front,middle,tail=messages[:2],messages[2:-1],messages[-1]
                assert len(messages)==(5 if mode=='full_history' else 4)
                if not common:
                    common=front
                assert common==front
                assert histories.setdefault(mode,middle)==middle
                assert endings.setdefault(change,tail)==tail
                state=json.loads(tail['content'])['current_application_status_and_filtered_memories']
                assert state['status']['phase']=='ready' and state['last_accepted_receipt'] is None
                assert all(v==0 for v in state['status']['counters'].values())
                assert result['visible_evidence_ids']==['E01','E02','E04']
                assert result['excluded_memory_reasons']['M02']=='owner'
                assert 'excluded_memory_reasons' not in canonical(messages).decode()
                included=change=='present'
                assert state['filtered_memories']==([note] if included else [])
                assert result['included_memory_ids']==(['M01'] if included else [])
                assert result['excluded_memory_reasons'].get('M01')==(None if included else 'revoked')
                raw=canonical(messages)
                assert (len(raw),sha(raw))==(result['messages_utf8_bytes'],result['messages_sha256'])
                runs.append(dict(mode=mode,note=change,bytes=len(raw),sha256=sha(raw),count=len(messages)))
        finally:
            control.close()
    assert len(set(row['sha256'] for row in runs))==6
    assert histories['full_history']==inputs.contexts['TS01']['prior_history']
    return dict(archive=ARCHIVE,setup=base['id'],common=common,history=histories,last=endings,runs=runs,
                revalidation=MODES)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    cli=ArgumentParser()
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory(prefix='message-visibility-') as work:
        data=probe(Path(work).resolve())
    assert not Path(work).exists()
    text=(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()
    if args.write:
        OUTPUT.write_bytes(text)
    assert OUTPUT.read_bytes()==text
    print(sys.version.split()[0],version('jsonschema'),sha256(text).hexdigest())
    for row in data['runs']:
        print(row['mode'],row['note'],row['count'],row['bytes'],row['sha256'][:12])
