"""Strict scoring of this Lab's reviewed final-answer tasks; never runs a model."""
import argparse
from collections import Counter
import copy
import json
import re
import shutil
from pathlib import Path

from audit import AuditError,digest,load_bundle,strict_json
from run import LAB,DATA,identity,save,verify_freeze

INTEGER=r'-?[0-9]+'


def targets_from_bundle(bundle):
    result=[]
    for record in bundle['records']:
        ev=record['evidence'][-1];kind=ev['kind'];claims=ev.get('claims',[])
        if ev['assistant_message']!=len(record['messages'])-1:raise ValueError('final evidence position')
        if kind=='field':expected={k:claims[0][k] for k in ['column','value']}
        elif kind=='comparison':
            values=[c['value'] for c in claims];larger=claims[0 if values[0]>values[1] else 1]
            asset=record['image_order'][larger['occurrence']]
            expected=dict(page=bundle['annotations'][asset]['page'],difference=abs(values[0]-values[1]))
        elif kind=='ordered_fields':expected=dict(first=claims[0]['value'],second=claims[1]['value'])
        elif kind=='region':expected=dict(page=ev['page'],row=claims[0]['row'],column=claims[0]['column'],value=claims[0]['value'])
        elif kind=='text':expected=dict(value=ev['value'])
        elif kind=='unknown':expected=dict(missing_column=ev['missing_column'])
        else:raise ValueError('unhandled evidence kind')
        result.append(dict(id=record['id'],task=record['task'],group=record['group'],split=bundle['splits'][record['group']],kind=kind,
            expected_fields=expected,expected_answer=record['messages'][-1]['content'],final_evidence=copy.deepcopy(ev)))
    return result


def parse_answer(kind,text):
    try:
        if kind in ['region','text']:
            value=strict_json(text,'prediction')
            if not isinstance(value,dict):return None
            names={'value'} if kind=='text' else {'page','row','column','value'}
            if set(value)!=names or any(type(value[k]) is not int for k in names-{'column'}):return None
            if kind=='region' and (value['page']<1 or value['row']<1 or value['column'] not in ['VALUE','DETAIL']):return None
            return value
        patterns={
            'field':(r'(VALUE|DETAIL)是('+INTEGER+r')。',['column','value']),
            'comparison':(r'第('+INTEGER+r')页更大，差('+INTEGER+r')。',['page','difference']),
            'ordered_fields':(r'第一张是('+INTEGER+r')，第二张是('+INTEGER+r')。',['first','second']),
            'unknown':(r'无法确定，(VALUE|DETAIL)列未显示。',['missing_column'])}
        pattern,names=patterns[kind];match=re.fullmatch(pattern,text)
        if match is None:return None
        values={k:(v if k in ['column','missing_column'] else int(v)) for k,v in zip(names,match.groups())}
        if kind=='comparison' and (values['page']<1 or values['difference']<0):return None
        return values
    except (AuditError,ValueError):return None


def abstention_state(text):
    if re.fullmatch(r'无法确定，(?:VALUE|DETAIL)列未显示。',text) or text in ['无法确定','无法确定。','不知道','不知道。','看不清','看不清。','信息不足','信息不足。']:
        return 'recognized'
    if any(part in text for part in ['无法确定','不知道','看不清','信息不足']):return 'mention_needs_review'
    return 'none'


def score_one(target,prediction):
    text=prediction['text'];normal=prediction['status']=='ok' and prediction['finish_reason']=='eos'
    result=dict(id=target['id'],task=target['task'],group=target['group'],split=target['split'],kind=target['kind'],
        status=prediction['status'],finish_reason=prediction['finish_reason'],raw_prediction=text,
        normal_completion=normal,raw_exact=isinstance(text,str) and text==target['expected_answer'],
        format_valid=None,supported_fields=None,factual_all=None,success=False,abstention='none',false_abstention=False,manual_review=False)
    if 'error' in prediction:result['error']=prediction['error']
    if not normal:return result
    parsed=parse_answer(target['kind'],text);result['format_valid']=parsed is not None
    result['parsed_fields']=parsed;result['abstention']=abstention_state(text)
    if parsed is not None:
        result['supported_fields']={k:parsed[k]==v for k,v in target['expected_fields'].items()}
        result['factual_all']=all(result['supported_fields'].values())
        result['success']=result['factual_all']
    result['false_abstention']=target['kind']!='unknown' and result['abstention']=='recognized'
    result['manual_review']=(target['kind']=='unknown' and parsed is None) or result['abstention']=='mention_needs_review'
    return result


def summarize(rows):
    n=len(rows);normal=sum(r['normal_completion'] for r in rows);success=sum(r['success'] for r in rows)
    return dict(registered=n,normal_completions=normal,successful=success,missing=sum(r['status']=='missing' for r in rows),
        errors=sum(r['status']=='error' for r in rows),length=sum(r['finish_reason']=='length' for r in rows),
        raw_exact_normal=sum(r['raw_exact'] and r['normal_completion'] for r in rows),
        format_valid=sum(r['format_valid'] is True for r in rows),fields_evaluable=sum(r['factual_all'] is not None for r in rows),
        false_abstentions=sum(r['false_abstention'] for r in rows),manual_review=sum(r['manual_review'] for r in rows),
        overall_success_fraction=[success,n],conditional_success_fraction=[success,normal] if normal else None)


def score_dataset(targets,predictions):
    registered={t['id']:t for t in targets}
    if len(registered)!=len(targets):raise AuditError('E_TARGET_ID','duplicate target')
    indexed={}
    for p in predictions:
        if not isinstance(p,dict) or not {'id','status','finish_reason','text'}<=p.keys()<= {'id','status','finish_reason','text','error'}:
            raise AuditError('E_PRED_SCHEMA','prediction fields')
        if not isinstance(p['id'],str) or p['id'] not in registered:raise AuditError('E_PRED_ID','unknown ID')
        if p['id'] in indexed:raise AuditError('E_PRED_ID','duplicate prediction')
        if (p['status'],p['finish_reason']) not in [('ok','eos'),('ok','length'),('error','error')]:raise AuditError('E_PRED_SCHEMA','status and finish reason')
        if (p['status']=='ok' and not isinstance(p['text'],str)) or (p['status']=='error' and p['text'] is not None and not isinstance(p['text'],str)):
            raise AuditError('E_PRED_SCHEMA','text type')
        if 'error' in p and not isinstance(p['error'],str):raise AuditError('E_PRED_SCHEMA','error type')
        indexed[p['id']]=p
    rows=[score_one(t,indexed.get(t['id'],dict(id=t['id'],status='missing',finish_reason='missing',text=None))) for t in targets]
    return dict(summary=summarize(rows),by_split={k:summarize([r for r in rows if r['split']==k]) for k in sorted({r['split'] for r in rows})},
        by_task={k:summarize([r for r in rows if r['task']==k]) for k in sorted({r['task'] for r in rows})},
        by_group={k:summarize([r for r in rows if r['group']==k]) for k in sorted({r['group'] for r in rows})},rows=rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--targets',required=True);parser.add_argument('--predictions',required=True);parser.add_argument('--out',required=True);args=parser.parse_args()
    out=(LAB/args.out).resolve()
    if not out.is_relative_to(LAB/'results') or out==LAB/'results' or out.exists():parser.error('--out must be a new Lab results directory')
    target_path=(LAB/args.targets).resolve();prediction_path=(LAB/args.predictions).resolve()
    frozen=verify_freeze();targets=targets_from_bundle(load_bundle(DATA))
    target_file=strict_json(target_path.read_text(encoding='utf-8'),'targets')
    if target_file['targets']!=targets or target_file['input_freeze']!=frozen:parser.error('targets do not match current frozen data')
    envelope=strict_json(prediction_path.read_text(encoding='utf-8'),'predictions')
    if set(envelope)!={'kind','targets_digest','rows'} or envelope['kind'] not in ['model_predictions','authored_scoring_fixtures_not_model_outputs'] or envelope['targets_digest']!=digest(targets):
        parser.error('prediction envelope identity or kind mismatch')
    try:result=score_dataset(targets,envelope['rows'])
    except AuditError as error:parser.error(str(error))
    out.mkdir(parents=True)
    shutil.copyfile(target_path,out/'targets-copy.json');shutil.copyfile(prediction_path,out/'predictions-copy.json')
    (out/'source-copy').mkdir()
    for name in ['score_predictions.py','audit.py','run.py']:shutil.copyfile(LAB/name,out/'source-copy'/name)
    result.update(kind=envelope['kind'],model_executed_by_scorer=False,targets_file=identity(target_path),prediction_file=identity(prediction_path),
        scope='Scores supplied text/status against frozen authored evidence. Supplied model_predictions provenance is not authenticated by this scorer.')
    save(out/'report.json',result);save(out/'manifest.json',dict(files=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()],excludes_self=True))
    print(json.dumps(dict(kind=result['kind'],**result['summary']),ensure_ascii=False))
    return 0


if __name__=='__main__':raise SystemExit(main())
