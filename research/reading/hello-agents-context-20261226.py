"""Reconcile three illustrated token budgets and compare observed returns in Lab93."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from importlib.metadata import version
import json
import subprocess
import sys

from systems_figure_checks_20261226 import m,cache,review,finish

PREVIOUS='hello-agents-source-fields-20261226'
CHECK='e3d06c9b7b203c84b6dca98b56d33a64d764f6e48b8a0a91f28d4048fc9a5c22'
SELF=Path(__file__).resolve()
LAB='labs/93-agent-control'
PACKAGE='labs/assistant-workbook/assistant-workbook.zip'


def figures():
    with cache.detached():
        c,result=review(SELF,PREVIOUS,CHECK,[*range(2246,2259),*range(2285,2316)])
        assert len(result['images'])==44 and len(c.used)==7
        rows={row['row']:row for img in result['images'] for row in img['locations']}
        assert [i for i,r in rows.items() if not r['refs']]==[2255]
        assert all(r['prior']=='full_text_read' for r in c.used.values())
        ref=rows[2287]['refs'][0]['path']
        text=c.document(c.media[2287]['repository'],ref).decode().splitlines()
        assert '16,000' in text[120] and '500' in text[121] and '初始' in text[121]
        assert [rows[i]['refs'][0]['line'] for i in range(2287,2293)]==[70,131,205,215,596,800]
    # Hand transcription. No model or tokenizer outputs.
    examples=[(2289,30000,[5000,3000,1000]),(2291,16000,[3*100,3000,500,800]),(2292,16000,[500])]
    assert 50*100==examples[0][2][0]
    result['illustrated_budgets']=[dict(row=i,base=n,parts=parts,total=sum(parts),
                                         percent=100*(n-sum(parts))/n) for i,n,parts in examples]
    assert [r['percent'] for r in result['illustrated_budgets']]==[70,71.25,96.875]
    return c,result


def replay():
    public=m.ROOT/'docs/public'
    sums=(public/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    expected,=[line.split('  ')[0] for line in sums if line.endswith('  '+PACKAGE)]
    path=public/PACKAGE
    assert expected==m.digest(path.read_bytes()) and version('jsonschema')=='4.26.0'
    with ZipFile(path) as z,TemporaryDirectory() as workspace:
        base=Path(workspace).resolve()
        shared=json.loads(z.read('assistant-workbook/'+LAB+'/source-bindings.json'))['files']
        assert len(shared)==6
        includes={'assistant-workbook/'+item['path'] for item in shared}
        includes.add('assistant-workbook/research/application-agent-control-lab-freeze.json')
        assert includes<=set(z.namelist())
        wanted=[name for name in z.namelist() if (name.startswith('assistant-workbook/'+LAB+'/')
                and '/results/' not in name) or name in includes]
        assert len(set(wanted))==len(wanted)
        for name in wanted:
            rel=name.removeprefix('assistant-workbook/')
            dest=(base/rel).resolve()
            assert dest.is_relative_to(base) and '\\' not in name
            raw=z.read(name)
            assert raw==(m.ROOT/rel).read_bytes()
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:
                f.write(raw)
        output=base/'actual'
        process=subprocess.run([sys.executable,'-B','-X','utf8',LAB+'/replay.py','--output',str(output)],
                               cwd=base,capture_output=True,timeout=100)
        if process.returncode:
            raise RuntimeError(process.stderr.decode('utf8','replace')[-380:])
        assert json.loads(process.stdout)['model_requests']==0
        report=m.read(output/'report.json')
        assert report['invalid_diagnostics']=={'cases':20,'matches_design':20}
        assert Counter(r['origin'] for r in report['runs'])=={'authored_replay':67,'code_workflow':3}
        results,chosen={},{}
        for row in report['runs']:
            sid=row['scenario_id']
            assert sid not in results
            key='runs/'+sid+'/run.json'
            actual=m.read(output/key)
            reference=json.loads(z.read('assistant-workbook/'+LAB+'/results/reference-v1/'+key))
            for field in ('counters','stop_reason','accepted_cursors','evidence_doc_ids','deliverable',
                          'final_check','tool_attempts','delivered_return_files','request_message_files'):
                assert actual[field]==reference[field],(sid,field)
            results[sid]=dict(stop=actual['stop_reason'],counters=actual['counters'])
            if sid in ('S01','S67'):
                one=actual['tool_attempts'][0]
                chosen[sid]=dict(arguments=one['arguments'],accepted=one['accepted'],
                                 backend=one['fault_diagnostics']['backend_return']['result'],
                                 cursor=actual['accepted_cursors'],evidence=actual['evidence_doc_ids'],
                                 receipts=len(actual['delivered_return_files']),requests=len(actual['requests']))
        good,lost=chosen['S01'],chosen['S67']
        assert good['arguments']==lost['arguments'] and good['backend']==lost['backend']
        assert good['accepted'] and not lost['accepted']
        assert good['cursor']=={'甲组':1} and good['evidence']==['T01'] and good['receipts']==2
        assert lost['backend']['cursor_after']==1 and not lost['cursor'] and not lost['evidence']
        assert lost['receipts']==0 and lost['requests']==1 and results['S67']['stop']=='execution_unknown'
        assert results['S67']['counters']['tool_body_returns']==1
        assert results['S67']['counters']['observations_accepted']==0
        assert sum(r['counters']['model_requests_started'] for r in results.values())==0
        return dict(package=PACKAGE,sha256=expected,source_paths=len(wanted),jsonschema=version('jsonschema'),
                    diagnostic=report['invalid_diagnostics'],cases=len(results),pair=chosen,
                    selected_counts={i:results[i] for i in chosen},group_counts=report['groups'],
                    fields_digest=m.digest(json.dumps(results,sort_keys=True).encode()))


if __name__=='__main__':
    c,result=figures()
    result['lab93']=replay()
    finish(SELF,c,result)
