"""Project immutable retrieval and authored state evidence for the reader-facing viewers."""
from pathlib import Path
import base64
import json
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'labs/123-assistant-research'))
from common_v1 import LAB,canonical,identity,read,read_rows,require,sha,write

questions=read_rows(LAB/'prepared-v2/questions.jsonl')
metrics=read_rows(LAB/'results/evidence-measurement-v1/per-question.jsonl')
heads=read(LAB/'prepared-v2/current-heads.json')
paragraphs={}
for doc in read_rows(LAB/'prepared-v2/documents.jsonl'):
    if doc['collection_id']!='course' or heads.get(doc['doc_id'])!=doc['revision']:continue
    for index,text in enumerate(doc['text'].split('\n\n')):
        paragraphs[f"{doc['doc_id']}:r{doc['revision']}:c{index}"]=text
require(len(paragraphs)==60,'public paragraph count')
processor=read(LAB/'results/processor-v1/report.json')
inputs={(r['question_id'],r.get('policy')):r for r in processor['records'] if r['family']=='main_text'}
cases=[]
for q in questions:
    policies={}
    for policy in ('atomic','adjacent'):
        folder=LAB/'results/retrieval-v1'/policy/q['question_id']
        selection=read(folder/'selection.json')
        for e in selection['evidence']:
            require(paragraphs[e['evidence_id']]==e['text'],'paragraph projection')
        metric=next(m for m in metrics if m['question_id']==q['question_id'] and m['policy']==policy)
        policies[policy]=dict(decisions=selection['decisions'],retained_ids=metric['retained_ids'],usage=selection['usage'],
                              metric=metric,input_tokens=inputs[(q['question_id'],policy)]['input_tokens'],source=identity(folder/'selection.json'))
    cases.append(dict(**q,policies=policies))
source=LAB/'results/batch-v2/collection/report.json'
collection=read(source)
state_rows=[]
for row in collection['rows']:
    j=row['job']
    item=dict(job_id=j['job_id'],profile=j['profile'],rank=j['rank'],role=j['role'],repeat=j['repeat'],
              question_id=j['question_id'],family=j['family'],state=row['state'],saved=row['saved'],
              selected_attempt=row['selected_attempt'],semantic_review=row['semantic_review'],assessment=row['assessment'],
              initial_saved_review_state=row.get('initial_saved_review_state'),attempts=[])
    for a in row['attempts']:
        item['attempts'].append(dict(number=a['number'],attempt_id=a['attempt_id'],decision=a['decision'],
                                     registered_model_run=a['registered_model_run'],actual_launch_recorded=a['actual_launch_recorded'],
                                     elapsed_seconds=a['process'].get('elapsed_seconds'),exit_code=a['process'].get('exit_code')))
    if row['selected_attempt'] is not None:
        aid=row['attempts'][row['selected_attempt']-1]['attempt_id']
        db=LAB/'results/batch-v2/batch/jobs'/j['job_id']/'workspace/app.sqlite3'
        before=sha(db.read_bytes())
        con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            raw,digest=con.execute("SELECT payload,sha256 FROM mm_records WHERE kind='candidate' AND id=?",(aid,)).fetchone()
            require(sha(raw)==digest,'candidate record hash')
            candidate=json.loads(raw)
            body=con.execute('SELECT body FROM mm_blobs WHERE sha256=?',(candidate['raw_sha256'],)).fetchone()[0]
            require(sha(body)==candidate['raw_sha256'] and candidate['origin']=='authored_control','candidate origin')
            item['answer']=json.loads(body)
            item['candidate_sha256']=candidate['raw_sha256']
        finally:con.close()
        require(sha(db.read_bytes())==before,'UI extraction changed DB')
    state_rows.append(item)
require(len(state_rows)==936 and sum(bool(r['attempts']) for r in state_rows)==4,'state denominator')
payload=dict(schema='lab123-reader-view-v1',scope='saved evidence replay, not live model execution or new scoring',
             paragraphs=paragraphs,questions=cases,states=state_rows,state_summary=collection['summary']['states'],
             sources=[identity(LAB/'results/evidence-measurement-v1/summary.json'),identity(LAB/'results/processor-v1/report.json'),identity(source)])
write(ROOT/'docs/.vitepress/theme/data/assistant-research-examples.json',payload)
print(canonical(dict(questions=len(cases),policies=48,paragraphs=len(paragraphs),states=len(state_rows),bytes=len(canonical(payload)))).decode())
