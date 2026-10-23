from pathlib import Path
import argparse,copy,hashlib,json,sys,tempfile
from request_data import load_dataset,validate_requests,make_requests,data_sha
from task_data import TOKEN,json_bytes

def main():
    if not __debug__:raise SystemExit('run without -O')
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.out.exists():raise SystemExit('output exists; no overwrite')
    rows=load_dataset(a.data);assert len(rows)==512
    short=[r for r in rows if r['kind']=='short'];assert len(short)==128
    expected,_=make_requests();assert [r['world_id'] for r in short]==[w['world_id'] for w in expected]
    assert all(w['split']=='SFT' for w in expected)
    for i in range(0,len(rows),4):
        group=rows[i:i+4];assert [r['kind'] for r in group]==['short','long-first','after-observation','rewrite']
        first,after=group[1],group[2]
        assert after['prompt_ids'][:len(first['input_ids'])]==first['input_ids']
        assert group[3]['context_epoch']!=after['context_epoch'] and group[3]['position_ids'][0]==0
        assert all(sum(r['response_mask'])==len(r['response_ids']) for r in group)
    rejected=[]
    changes={
        'duplicate-request':lambda r:r[1].update(request_id=r[0]['request_id']),
        'foreign-parent':lambda r:r[2].update(parent_request_id='absent'),
        'parent-cycle':lambda r:r[0].update(parent_request_id=r[0]['request_id']),
        'response-mask-from-token':lambda r:r[0].update(response_mask=[False]*len(r[0]['input_ids'])),
        'mask-is-integer':lambda r:r[0]['response_mask'].__setitem__(-1,1),
        'bool-token':lambda r:r[0]['input_ids'].__setitem__(0,True),
        'position-overflow':lambda r:r[0]['position_ids'].__setitem__(0,64),
        'future-ancestor':lambda r:r[0]['ancestor_indices'].__setitem__(0,[1]),
        'missing-self':lambda r:r[0]['ancestor_indices'].__setitem__(2,[0,1]),
        'wrong-weight':lambda r:r[0].update(sample_weight=0.5),
        'nonfinite-weight':lambda r:r[0].update(sample_weight=float('nan')),
        'missing-version':lambda r:r[0].update(model_version=''),
        'unknown-tool':lambda r:r[2]['tool_calls'][0].update(name='other'),
        'unknown-tool-argument':lambda r:r[2]['tool_calls'][0]['arguments'].update(extra=1),
        'missing-required':lambda r:r[2]['tool_calls'][0]['arguments'].pop('a'),
        'bool-tool-number':lambda r:r[2]['tool_calls'][0]['arguments'].update(a=True),
        'nonfinite-tool-number':lambda r:r[2]['tool_calls'][0]['arguments'].update(a=float('inf')),
        'JSON-string-arguments':lambda r:r[2]['tool_calls'][0].update(arguments='{"a":1,"b":2}'),
        'missing-tool-result':lambda r:r[2].update(tool_results=[]),
        'wrong-tool-ID':lambda r:r[2]['tool_results'][0].update(tool_call_id='absent'),
        'duplicate-tool-result':lambda r:r[2]['tool_results'].append(copy.deepcopy(r[2]['tool_results'][0])),
        'wrong-tool-value':lambda r:r[2]['tool_results'][0].update(value=-1),
        'incomplete-world':lambda r:r.pop(),
    }
    for name,change in changes.items():
        damaged=copy.deepcopy(rows[:4]);change(damaged)
        try:validate_requests(damaged)
        except (ValueError,TypeError) as e:rejected.append({'case':name,'error':str(e)})
        else:raise AssertionError('accepted '+name)
    # PAD can be an emitted action; metadata, not its token ID, selects loss.
    emitted=copy.deepcopy(rows[:4]);r=emitted[0];r['response_ids'][0]=TOKEN['PAD'];r['input_ids'][len(r['prompt_ids'])]=TOKEN['PAD']
    validate_requests(emitted);assert r['response_mask'][len(r['prompt_ids'])]
    # Recomputed self-reported SHA is insufficient to turn changed input into canonical data.
    corrupt=[]
    with tempfile.TemporaryDirectory(prefix='Lab138 数据损坏 ') as tmp:
        target=Path(tmp)
        for mode in ['request','world','vocabulary']:
            case=target/mode;case.mkdir()
            manifest=json.loads((a.data/'MANIFEST.json').read_bytes())
            for item in manifest['files']:
                data=(a.data/item['path']).read_bytes()
                if item['path']=={'request':'requests.jsonl','world':'worlds.jsonl','vocabulary':'vocabulary.json'}[mode]:
                    parsed=[json.loads(line) for line in data.splitlines()]
                    if mode=='request':parsed[0]['position_ids'][0]=1
                    elif mode=='world':parsed[0]['split']='test'
                    else:parsed[0][0]='CHANGED'
                    data=b''.join(json_bytes(x) for x in parsed)
                (case/item['path']).write_bytes(data);item.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            (case/'MANIFEST.json').write_text(json.dumps(manifest),encoding='utf8')
            try:load_dataset(case)
            except ValueError as e:corrupt.append({'case':mode,'error':str(e),'self_SHA_recomputed':True})
            else:raise AssertionError('accepted modified canonical '+mode)
    assert not target.exists()
    result={'passed':True,'worlds':128,'requests':512,'canonical_data_sha256':data_sha(rows),'max_total_tokens':max(len(r['input_ids']) for r in rows),'max_response_tokens':max(len(r['response_ids']) for r in rows),'contract_rejections':rejected,'corrupt_packages_rejected':corrupt,'emitted_PAD_mask_preserved':True,'temp_removed':True,'model_calls':0,'actual_tool_calls':0}
    a.out.mkdir(parents=True);(a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (a.out/'provenance.json').write_text(json.dumps({'orig_argv':sys.orig_argv,'sources':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in ['check-data.py','request_data.py','task_data.py']}},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'passed':True,'requests':512,'contract_rejections':len(rejected),'corrupt_packages_rejected':len(corrupt)}))
if __name__=='__main__':main()
