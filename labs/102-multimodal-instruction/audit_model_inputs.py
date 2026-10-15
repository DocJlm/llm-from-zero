"""Retained full processor audits. Constant log probabilities are authored fixtures."""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np

from audit import AuditError, load_bundle, strict_json
from run import LAB, ROOT, DATA, identity, save, verify_freeze
from model_inputs import (Encoder, POLICIES, require, validate_solo, validate_batch,
    prepare_pair, same_condition, reference_identity, validate_reference, aggregate_score)


def retain(folder,item):
    folder.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(folder/'arrays.npz',**item['arrays'])
    save(folder/'trace.json',item['metadata'])


def exercise(key,action,expected=None):
    try:
        details=action()
        return dict(id=key,passed=expected is None,expected_error=expected,actual='accepted',details=details)
    except AuditError as error:
        return dict(id=key,passed=expected==error.code,expected_error=expected,actual=error.code,
                    where=error.where,details=error.details)
    except Exception as error:
        return dict(id=key,passed=False,expected_error=expected,actual=type(error).__name__,
                    message=str(error),traceback=traceback.format_exc())


def check_span_properties(case,branches):
    expected=case['expected'];evidence={}
    for name,item in branches.items():
        mapping=item['metadata']['preference_mapping'];span=item['metadata']['assistant_spans'][-1]
        changed=mapping['changed_codepoints'];modified=mapping['modified_token_positions']
        for field,actual in [('changed_'+name+'_codepoints',changed),(name+'_modified_tokens',len(modified)),
                             ('nfc_'+name,span['nfc_answer'])]:
            if field in expected:require(actual==expected[field],'E_EXPECTATION',case['id'],field=field,actual=actual)
        if expected.get(name+'_modified_tokens_nonzero'):
            require(bool(modified),'E_EXPECTATION',case['id'],field=name+'_modified_tokens_nonzero')
        field=name+'_composed_character_origins'
        if field in expected:require(span['normalization_origins'][3]==expected[field],'E_EXPECTATION',case['id'],field=field)
        if 'unchanged_prefix_codepoints' in expected:
            prefix=set(expected['unchanged_prefix_codepoints'])
            require(not any(prefix.intersection(t['original_codepoints']) for t in mapping['modified_tokens']),
                    'E_EXPECTATION',case['id'],field='unmodified repeated occurrence')
        if 'max_token_weight' in expected:
            require(mapping['max_weight']==expected['max_token_weight'],'E_EXPECTATION',case['id'],field='max weight')
        if expected.get(name+'_token_straddles_edit'):
            require(any(set(t['original_codepoints'])-set(changed) for t in mapping['modified_tokens']),
                    'E_EXPECTATION',case['id'],field='straddles')
        evidence[name]=dict(mapping=mapping,nfc_answer=span['nfc_answer'],normalization_origins=span['normalization_origins'])
    return evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    parser.add_argument('--spec',choices=['encoding-spec-v1.json','encoding-spec-v2.json'],default='encoding-spec-v2.json')
    parser.add_argument('--span-spec',choices=['span-cases-v1.json','span-cases-v2.json'],default='span-cases-v2.json')
    args=parser.parse_args()
    out=(LAB/args.out).resolve()
    if not out.is_relative_to((LAB/'results').resolve()) or out==(LAB/'results').resolve() or out.exists():
        parser.error('--out must be a new directory strictly inside this Lab results')
    frozen=verify_freeze()
    spec=strict_json((LAB/args.spec).read_text(encoding='utf-8'))
    edge_spec=strict_json((LAB/args.span_spec).read_text(encoding='utf-8'))
    case_spec=strict_json((LAB/'model-audit-cases.json').read_text(encoding='utf-8'))
    bundle=load_bundle(DATA)
    out.mkdir(parents=True)
    sources=out/'source-copy';sources.mkdir()
    for name in ['audit_model_inputs.py','model_inputs.py','audit.py','run.py',args.spec,args.span_spec,'model-audit-cases.json']:
        shutil.copyfile(LAB/name,sources/name)
    shutil.copytree(DATA,out/'input-copy')
    report=dict(started_utc=datetime.now(timezone.utc).isoformat(),status='running',full_matrix=False,
        input_freeze=frozen,source_files=[identity(p) for p in sorted(sources.iterdir())],
        scope='Actual pinned processor and position helper; no model weights/forward, optimizer, GPU or API.',
        cases=[],span_cases=[],cache_checks=[],batches=[],known_data_issues=[],eligibility=[])
    save(out/'report.json',report)
    try:
        print('Initializing fixed offline processor',flush=True)
        encoder=Encoder(bundle,DATA,spec)
        save(out/'environment.json',encoder.metadata)
        solos={}
        for record in bundle['records']:
            item=encoder.solo(record);solos[record['id']]=item
            retain(out/'solo'/record['id'],item)
        print('Saved all solo encodings',len(solos),flush=True)
        expected=spec['expected_arithmetic']
        require(len(solos)==expected['solo_records'],'E_EXPECTATION','solo count')
        for policy in spec['supervision']:
            for side in spec['padding_sides']:
                for order in spec['batch_orders']:
                    items=list(solos.values())
                    if order=='reverse':items.reverse()
                    batch=encoder.batch(items,side,policy)
                    name=policy+'-'+side+'-'+order
                    for field,actual,wanted in [
                        ('images',batch['metadata']['images'],expected['image_occurrences_per_batch']),
                        ('patches',batch['metadata']['patch_rows'],expected['patch_rows_per_batch']),
                        ('visual',int(np.sum(batch['arrays']['input_ids']==151655)),expected['visual_tokens_per_batch'])]:
                        require(actual==wanted,'E_EXPECTATION',name,field=field,actual=actual,expected=wanted)
                    retain(out/'batches'/name,batch)
                    report['batches'].append(dict(name=name,**batch['metadata']))
                    print('Saved batch',name,batch['metadata']['input_shape'],flush=True)
        report['solo_summary']=[dict(id=k,input_tokens=x['metadata']['input_tokens'],targets=x['metadata']['targets'],
            image_order=x['metadata']['image_order'],assistant_turns=len(x['metadata']['assistant_spans'])) for k,x in solos.items()]
        report['row_checks']=sum(len(b['rows']) for b in report['batches'])
        require(report['row_checks']==expected['row_checks'],'E_EXPECTATION','row checks')
        pairs={};references={}
        for pair in bundle['preferences']:
            if pair['decision']=='needs_review':
                report['eligibility'].append(dict(id=pair['id'],encoding_status='withheld',eligible_for_training=False,reason='needs_review'))
                continue
            branches=prepare_pair(encoder,pair,edit_mode=pair['feedback_kind']=='segment_correction')
            pairs[pair['id']]=branches
            content_ok=True
            if pair['id']=='P04':
                try:
                    value=strict_json(pair['chosen'],'P04 chosen JSON')
                    require(isinstance(value,dict) and set(value)=={'value'} and type(value['value']) is int and value['value']==42,
                            'E_PREF_FORMAT','P04 chosen schema')
                except AuditError as error:
                    content_ok=False
                    report['known_data_issues'].append(dict(id='P04',code=error.code,raw_chosen=pair['chosen'],
                        finding='Frozen chosen text does not satisfy its requested JSON format; encoding cannot certify this preference.',
                        action='Retain v1 evidence; exclude optimization pending a newly versioned author correction and review.'))
            for name,item in branches.items():
                retain(out/'preferences'/pair['id']/name,item)
                header=reference_identity(item,encoder.metadata,spec,spec['reference_probe'])
                labels=item['arrays']['labels_last_assistant']
                values=np.full(labels[:,1:].shape,spec['reference_probe'][name+'_value'],dtype=np.float64)
                validate_reference(values,header,header,labels)
                reference=dict(identity=header,scores={mode:aggregate_score(values,labels,item['arrays']['preference_weights'],mode)
                    for mode in spec['score_modes']},fixture_kind='author_constant_logp_fixture',model_forward=False)
                np.savez_compressed(out/'preferences'/pair['id']/name/'reference-fixture.npz',logps=values)
                save(out/'preferences'/pair['id']/name/'reference-fixture.json',reference)
                references[(pair['id'],name)]=(values,header)
            report['eligibility'].append(dict(id=pair['id'],split=pair['planned_split'],encoding_status='passed',
                feedback_kind=pair['feedback_kind'],data_format_check=content_ok,
                eligible_for_training=pair['data_review_allows_training'] and content_ok,
                optimized=False,reason='data and encoding gate only; no model execution'))
        print('Saved five preference encodings and explicitly authored reference fixtures',flush=True)
        values,header=references[('P01','chosen')]
        labels=pairs['P01']['chosen']['arrays']['labels_last_assistant']
        report['cache_checks'].append(exercise('R01-float32-wrong-declared-dtype',
            lambda:validate_reference(values.astype(np.float32),header,header,labels),'E_REF_IDENTITY'))

        def mechanism(key):
            if key=='M01':
                ids=['T01-R1','G01-R1','G01-R3'];items=[solos[k] for k in ids]
                b=encoder.batch(items,'right','all_assistant');retain(out/'cases'/key,b)
                text=items[0]
                require(text['arrays']['image_grid_thw'].shape==(0,3) and text['arrays']['pixel_values'].shape==(0,1176)
                        and text['metadata']['image_order']==[],'E_VISUAL_ASSOCIATION',key)
                return b['metadata']
            if key=='M02':
                actual=solos['G01-R3']['metadata']['image_order']
                require(actual==['G01-P1','G01-P2','G01-P1'],'E_VISUAL_ASSOCIATION',key)
                return dict(order=actual)
            if key=='M03':
                x=solos['G01-R3'];spans=x['metadata']['assistant_spans']
                require(len(spans)==3 and x['metadata']['targets']['all_assistant']>x['metadata']['targets']['last_assistant'],
                        'E_LABEL_REGION',key)
                for p in POLICIES:validate_solo(x,p,spec['context_limit'])
                return dict(spans=spans,targets=x['metadata']['targets'])
            if key=='M04':
                x=copy.deepcopy(solos['G02-R4']);pixels=x['arrays']['pixel_values']
                x['arrays']['pixel_values']=np.concatenate([pixels[240:],pixels[:240]])
                retain(out/'cases'/key,x)
                encoder.image_trace(x['arrays'],x['metadata']['image_order'])
            elif key in ['M05','M07']:
                x=copy.deepcopy(solos['G01-R1']);labels=x['arrays']['labels_last_assistant']
                if key=='M05':
                    position=int(np.flatnonzero(x['arrays']['input_ids'][0]==151655)[0]);labels[0,position]=151655
                else:labels.fill(-100)
                retain(out/'cases'/key,x);validate_solo(x,'last_assistant',spec['context_limit'])
            elif key=='M06':
                items=[solos[k] for k in ['T01-R1','G01-R3']];b=encoder.batch(items,'left','last_assistant')
                pos=np.argwhere(b['arrays']['attention_mask']==0)[0];r,c=map(int,pos)
                b['arrays']['labels'][r,c]=b['arrays']['input_ids'][r,c]
                retain(out/'cases'/key,b);validate_batch(b,items,'last_assistant')
            elif key in ['M08','M09','M10']:
                x=solos['G01-R3'];length=x['metadata']['input_tokens'];limit=length-1 if key=='M10' else length
                validate_solo(x,'last_assistant',limit,truncation=key=='M08')
                return dict(length=length,limit=limit)
            elif key=='M11':
                details={}
                for pid in ['P01','P02','P05']:
                    details[pid]={n:x['metadata']['preference_mapping'] for n,x in pairs[pid].items()}
                    require(all(v['modified_token_positions'] for v in details[pid].values()),'E_SPAN_TOKEN_MAPPING',pid)
                return details
            elif key=='M12':
                outcomes=[]
                for mutation in ['pixels','prompt']:
                    b=copy.deepcopy(pairs['P01'])
                    if mutation=='pixels':b['rejected']['arrays']['pixel_values'][0,0]+=1.0
                    else:b['rejected']['arrays']['input_ids'][0,5]=123
                    retain(out/'cases'/key/mutation,b['rejected'])
                    outcomes.append(exercise(mutation,lambda:same_condition(b['chosen'],b['rejected']),'E_PREF_CONDITION'))
                require(all(x['passed'] for x in outcomes),'E_EXPECTATION',key,outcomes=outcomes)
                # Both variants independently hit the declared error; retain their evidence.
                save(out/'cases'/key/'outcomes.json',outcomes)
                raise AuditError('E_PREF_CONDITION',key,outcomes=outcomes)
            elif key in ['M13','M14']:
                x=copy.deepcopy(pairs['P01']['chosen']);values,header=references[('P01','chosen')];values=values.copy()
                if key=='M13':x['arrays']['input_ids'][0,-3]+=1
                else:
                    valid=np.argwhere(x['arrays']['labels_last_assistant'][:,1:]!=-100)[0]
                    values[tuple(valid)]=np.nan
                retain(out/'cases'/key,x)
                np.savez_compressed(out/'cases'/key/'reference.npz',logps=values)
                current=reference_identity(x,encoder.metadata,spec,spec['reference_probe'])
                save(out/'cases'/key/'cache-identities.json',dict(recorded=header,current=current))
                validate_reference(values,header,current,x['arrays']['labels_last_assistant'])
            elif key=='M15':
                details={}
                for pid in ['P03','P04']:
                    details[pid]={}
                    for name,x in pairs[pid].items():
                        m=x['metadata']['preference_mapping'];labels=x['arrays']['labels_last_assistant'];w=x['arrays']['preference_weights']
                        require(x['metadata']['feedback_mode']=='response_preference' and m['modified_token_positions']==[] and
                            np.array_equal(w,(labels!=-100).astype(float)),'E_SPAN_TOKEN_MAPPING',pid)
                        details[pid][name]=m
                return dict(mapping=details,scope='Encoding mode only; content-format and split gates checked separately.')
            elif key=='M16':
                counts=[solos[k]['metadata']['targets']['all_assistant'] for k in ['G01-R3','T01-R1']]
                losses=spec['loss_denominator_probe']['sft_constant_losses_per_target'];sums=[n*v for n,v in zip(counts,losses)]
                direct=np.concatenate([np.full(n,v,dtype=float) for n,v in zip(counts,losses)]).mean()
                reduced=sum(sums)/sum(counts);pair_losses=spec['loss_denominator_probe']['pair_losses']
                pair_mean=sum(pair_losses)/len(pair_losses)
                require(direct==reduced and pair_mean==spec['loss_denominator_probe']['pair_mean'],'E_LOSS_DENOMINATOR',key)
                return dict(kind='authored constant losses with observed target counts',target_counts=counts,loss_sums=sums,
                    sft_mean=reduced,incorrect_microbatch_mean=sum(losses)/len(losses),pair_losses=pair_losses,pair_mean=pair_mean,
                    sft_denominator=sum(counts),preference_denominator=len(pair_losses),model_loss=False)
            return None

        for case in case_spec['cases']:
            result=exercise(case['id'],lambda:mechanism(case['id']),case.get('expected_error'))
            report['cases'].append(result);print(case['id'],result['actual'],result['passed'],flush=True)
        for case in edge_spec['cases']:
            (out/'span-inputs').mkdir(exist_ok=True)
            save(out/'span-inputs'/(case['id']+'.json'),dict(case,condition=edge_spec['condition']))
            def span_action():
                pair=dict(case,condition=edge_spec['condition'])
                b=prepare_pair(encoder,pair,encoded_mutation=case.get('encoded_mutation'))
                for name,x in b.items():retain(out/'span-cases'/case['id']/name,x)
                return check_span_properties(case,b)
            result=exercise(case['id'],span_action,case['expected'].get('code'))
            report['span_cases'].append(result);print(case['id'],result['actual'],result['passed'],flush=True)
        require(verify_freeze()==frozen,'E_INPUT_MUTATION','frozen source after run')
        report['full_matrix']=True
        report['passed']=all(x['passed'] for x in report['cases']+report['span_cases']+report['cache_checks'])
        report['status']='passed_mechanisms_with_data_issue' if report['passed'] and report['known_data_issues'] else 'passed' if report['passed'] else 'failed'
    except Exception as error:
        report['status']='failed';report['passed']=False
        report['fatal']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        print(traceback.format_exc(),flush=True)
    report['finished_utc']=datetime.now(timezone.utc).isoformat()
    if not report.get('passed',False):
        for row in report['eligibility']:
            row['eligible_for_training']=False
            row['run_gate']='incomplete or failed audit run'
    save(out/'report.json',report)
    files=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()]
    save(out/'manifest.json',dict(files=files,excludes_self=True))
    print(json.dumps(dict(status=report['status'],row_checks=report.get('row_checks',0),
        mechanisms_passed=sum(r['passed'] for r in report['cases']),span_cases_passed=sum(r['passed'] for r in report['span_cases']),
        known_data_issues=report['known_data_issues']),ensure_ascii=False),flush=True)
    return 0 if report['passed'] else 1


if __name__=='__main__':sys.exit(main())
