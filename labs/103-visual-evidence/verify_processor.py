"""Audit real offline preprocessing; generated sequence fixtures remain authored."""
from pathlib import Path
import argparse
import json
import platform
import traceback

import numpy as np

from evidence_eval import (HERE, ContractError, fresh_output, identity, load_materials,
    project_request, rgb_descriptor, write_json)
from processor_inputs import (Processor, array_identity, check_budget, decode_sequences,
    model_arrays)


def reject(function):
    try:
        function()
    except ContractError as exc:
        return str(exc)
    raise AssertionError('Expected rejection, but operation succeeded')


def save_encoding(directory,arrays,trace):
    directory.mkdir()
    np.savez_compressed(directory/'arrays.npz',**arrays)
    write_json(directory/'trace.json',trace)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    materials=load_materials()
    processor=Processor()
    output=fresh_output(args.output)
    for folder in ('low','other-budgets','decoder-fixtures'):(output/folder).mkdir()
    results=[];solo={};traces={};payloads={}
    try:
        for row,expected in zip(materials['rows'],materials['registry'],strict=True):
            payload=project_request({k:row[k] for k in ('question','image_order')},materials['assets'],materials['root'])
            arrays,trace=processor.encode([payload])
            assert trace['rows'][0]['request_sha256']==expected['request_sha256']
            save_encoding(output/'low'/row['id'],arrays,trace)
            solo[row['id']]=arrays;traces[row['id']]=trace;payloads[row['id']]=payload
        results.append(dict(id='I01',passed=True,rows=len(solo),text_only=sum(not p['images'] for p in payloads.values()),input_tokens_range=[min(t['rows'][0]['input_tokens'] for t in traces.values()),max(t['rows'][0]['input_tokens'] for t in traces.values())]))
        extra=[]
        for budget in processor.spec['matrix']['other_budgets']:
            for key in processor.spec['matrix']['extra_ids']:
                arrays,trace=processor.encode([payloads[key]],budget)
                save_encoding(output/'other-budgets'/(key+'-'+budget),arrays,trace)
                extra.append(dict(id=key,budget=budget,input_tokens=trace['rows'][0]['input_tokens'],grid=arrays['image_grid_thw'].tolist(),visual_tokens=trace['rows'][0]['visual_tokens'],rope_delta=int(arrays['rope_deltas'][0,0])))
        results.append(dict(id='I02',passed=True,encodings=extra))
        batch_ids=processor.spec['matrix']['batch_ids']
        batch,batch_trace=processor.encode([payloads[k] for k in batch_ids])
        save_encoding(output/'mixed-batch',batch,batch_trace)
        assert len(batch['image_grid_thw'])==5 and batch['pixel_values'].shape==(1080,1176)
        patch=grid=0
        for i,key in enumerate(batch_ids):
            old=solo[key];mask=batch['attention_mask'][i].astype(bool)
            assert np.array_equal(batch['input_ids'][i,mask],old['input_ids'][0])
            assert np.array_equal(batch['position_ids'][:,i,:][:,mask],old['position_ids'][:,0,:])
            count=len(old['pixel_values']);images=len(old['image_grid_thw'])
            assert np.array_equal(batch['pixel_values'][patch:patch+count],old['pixel_values'])
            assert np.array_equal(batch['image_grid_thw'][grid:grid+images],old['image_grid_thw'])
            patch+=count;grid+=images
        results.append(dict(id='I03',passed=True,ids=batch_ids,padded_width=int(batch['input_ids'].shape[1]),lengths=[int(batch['attention_mask'][i].sum()) for i in range(4)],patches=patch,images=grid))
        a,b=solo['S01-Q1-base'],solo['S01-Q1-bytes']
        assert all(np.array_equal(a[k],b[k]) for k in a)
        results.append(dict(id='I04',passed=True,all_arrays_equal=True))
        a,b=solo['S06-Q1-base'],solo['S06-Q1-change'];n=216
        assert np.array_equal(a['input_ids'],b['input_ids'])
        assert not np.array_equal(a['pixel_values'],b['pixel_values'])
        assert np.array_equal(a['pixel_values'][:n],b['pixel_values'][n:]) and np.array_equal(a['pixel_values'][n:],b['pixel_values'][:n])
        results.append(dict(id='I05',passed=True,token_ids_equal=True,pixel_blocks_reversed=True))
        a=solo['S06-Q1-repeat'];assert len(a['image_grid_thw'])==2 and np.array_equal(a['pixel_values'][:n],a['pixel_values'][n:])
        results.append(dict(id='I06',passed=True,occurrences=2,patch_rows=len(a['pixel_values'])))
        key='S04-Q1-no_image';fresh,trace=processor.encode([payloads[key]])
        assert all(np.array_equal(fresh[k],solo[key][k]) for k in fresh)
        assert set(model_arrays(fresh))=={'input_ids','attention_mask'}
        results.append(dict(id='I07',passed=True,after_visual_arrays_unchanged=True,raw_keys=trace['raw_processor_keys'],generation_keys=list(model_arrays(fresh))))
        changed=[]
        for edge in materials['edges']:
            if edge['expected_relation']=='answer_change':
                assert not np.array_equal(solo[edge['base']]['pixel_values'],solo[edge['changed']]['pixel_values'])
                changed.append([edge['base'],edge['changed']])
        assert len(changed)==14
        results.append(dict(id='I08',passed=True,changed_edges=changed))
        original=payloads['S01-Q1-base'];im=original['images'][0].copy()
        assert im.getpixel((180,220))==(200,40,40)
        im.putpixel((180,220),(201,40,40))
        derived=dict(text=original['text'],images=[im])
        altered,trace=processor.encode([derived])
        assert rgb_descriptor(im)['rgb_sha256']!=rgb_descriptor(original['images'][0])['rgb_sha256']
        same=all(np.array_equal(altered[k],solo['S01-Q1-base'][k]) for k in altered)
        save_encoding(output/'one-pixel-observation',altered,trace)
        results.append(dict(id='I09',passed=True,operation=dict(x=180,y=220,before=[200,40,40],after=[201,40,40]),original=rgb_descriptor(original['images'][0]),derived=rgb_descriptor(im),processed_all_arrays_equal=same,scope='One-level RGB change, not a changed semantic gold or model result.'))
        length=traces['S01-Q1-base']['rows'][0]['input_tokens']
        check_budget(length,64,length+64)
        message=reject(lambda:check_budget(length,64,length+63))
        results.append(dict(id='I10',passed=True,boundary=length+64,rejection=message))
        message=reject(lambda:processor.encode([dict(text='<|image_pad|>',images=[])]))
        results.append(dict(id='I11',passed=True,rejection=message))
        bad={k:v.copy() for k,v in solo['S01-Q1-base'].items()};index=int(np.where(bad['input_ids'][0]==151655)[0][0]);bad['input_ids'][0,index]=0
        message=reject(lambda:processor.audit([original],[traces['S01-Q1-base']['rows'][0]['raw_template']],bad,set(traces['S01-Q1-base']['raw_processor_keys']),'low'))
        results.append(dict(id='I12',passed=True,changed_input_position=index,rejection=message))

        tokenizer=processor.tokenizer;generation=processor.spec['generation']
        pad=generation['pad_token_id'];eos=generation['eos_token_id'][0]
        yes=tokenizer('yes',add_special_tokens=False)['input_ids']
        x=tokenizer('X',add_special_tokens=False)['input_ids'];assert len(x)==1
        for case in processor.spec['decode_checks']:
            name=case['case'];inputs=solo['S01-Q1-base']['input_ids'].copy()
            bodies=['yes'];suffix=[yes+[eos]]
            if name in ('mixed_batch','row_mismatch'):
                inputs=batch['input_ids'].copy();bodies=['unknown','yes','12','12']
                suffix=[tokenizer(t,add_special_tokens=False)['input_ids']+[eos] for t in bodies]
                width=max(map(len,suffix));suffix=[v+[pad]*(width-len(v)) for v in suffix]
            if name=='limit_no_eos':suffix=[x*64]
            elif name=='nonpad_after_eos':suffix=[yes+[eos]+x]
            elif name=='control_in_body':suffix=[[151644]+yes+[eos]]
            elif name=='short_without_eos':suffix=[yes]
            elif name=='unknown_token':suffix=[[max(tokenizer.get_vocab().values())+100,eos]]
            elif name=='zero_new_tokens':suffix=[[]]
            elif name=='over_budget':suffix=[x*65]
            sequences=np.concatenate([inputs,np.asarray(suffix,dtype=np.int64)],axis=1)
            if name=='bad_prefix':sequences[0,0]+=1
            if name=='row_mismatch':sequences=sequences[:-1]
            np.savez_compressed(output/'decoder-fixtures'/(case['id']+'.npz'),input_ids=inputs,sequences=sequences)
            if case['expected']=='reject':
                actual=dict(rejection=reject(lambda:decode_sequences(sequences,inputs,tokenizer,generation)))
            else:
                actual=decode_sequences(sequences,inputs,tokenizer,generation)
                if name=='limit_no_eos':
                    assert actual[0]['status']=='length' and actual[0]['finish_reason']=='length' and actual[0]['raw_text']=='X'*64
                else:
                    assert [r['raw_text'] for r in actual]==bodies and all(r['status']=='ok' and r['finish_reason']=='eos' and r['input_width']==inputs.shape[1] for r in actual)
            write_json(output/'decoder-fixtures'/(case['id']+'.json'),dict(case=case,kind='authored_token_sequence_not_model_output',actual=actual))
            results.append(dict(id=case['id'],passed=True,actual=actual))
        assert len(results)==23 and [r['id'] for r in results]==[r['id'] for r in processor.spec['checks']+processor.spec['decode_checks']]
        write_json(output/'generation-config.json',processor.generation_config.to_dict())
        report=dict(status='real_processor_and_authored_decoder_checks_passed_no_model',python=platform.python_version(),backend=processor.metadata,passed=len(results),total=23,low_solos=90,extra_solos=6,mixed_batches=1,results=results,sources=[identity(HERE/name) for name in ('processor-spec-v1.json','processor_inputs.py','verify_processor.py','evidence_eval.py')],outputs=[identity(p) for p in sorted(output.rglob('*')) if p.is_file()])
        write_json(output/'report.json',report)
        print(json.dumps(dict(status=report['status'],passed=23,report=identity(output/'report.json'),range=results[0]['input_tokens_range'],batch=results[2],one_pixel_all_arrays_equal=same),ensure_ascii=False))
    except Exception as exc:
        write_json(output/'failure.json',dict(completed=results,error_type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc()))
        raise


if __name__=='__main__':
    main()
