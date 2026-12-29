from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/retrieval-grounded-answers.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='184a5fddfa05e83185214f1c017cc55a3268e56d'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/91-grounded-answers/',NAME+'/labs/92-rag-evaluation/'))}
sources={k:sha(b) for k,b in files.items()}

cpu_path=HERE/'part15-evidence-replay-20261230.json'
cpu=read(cpu_path)
assert cpu['driver']==digest(cpu_path.with_suffix('.py')) and cpu['archive']==archive
assert cpu['temporary_released'] and cpu['pin']==PIN
def content(path):return files[path].decode('utf8')
def get(k):return json.loads(content(r+k+'.json'))
reviews=json.loads(content('labs/92-rag-evaluation/manual-reviews.json'))['reviews']
r='labs/91-grounded-answers/results/reference-v1/'
report=get('report')
assert cpu['assembly']['reference']==sources[r+'report.json']
def project(get,reviews):
    items={}
    for n in (1,2,3,4,5,6,17,18,19,20,21,24,28,29,42,51):
        fid=f'F{n:02}'
        check=get('checks/'+fid)
        rid=check['request_id']
        packet=get('packets/'+rid)
        assert packet['packet_id']==check['packet_id']
        # Display the authored JSON even for rejected envelopes. This does not authorize delivery.
        response=json.loads(content(r+'raw-responses/'+fid+'.utf8'))
        if check.get('parsed'):assert check['parsed']==response
        rev=next((v for v in reviews if v['response_id']==fid and v['review_status']=='reviewed'),None)
        review=None
        if rev:
            assert rev['raw_sha256']==check['raw_sha256'] and rev['packet_id']==check['packet_id']
            assert [a['text'] for a in response['claims']]==[a['text'] for a in rev['claims']]
            review=dict(task=rev['task'],claims=[{k:a[k] for k in ('provided_context_support','cited_evidence_support','reason')} for a in rev['claims']])
        items[fid]=dict(request=rid,query=packet['request']['query'],limit=packet['request']['input_token_limit'],
            tokens=packet['encoding']['input_tokens'],event=check['event'],status=check['status'],
            evidence=[{k:a[k] for k in ('id','record_id','text')} for a in packet['registry']],
            citations=[{k:a[k] for k in ('claim_index','evidence_id','quote','occurrence','matches_found','codepoints','utf8_text_bytes')} for a in check['citations']],
            response=response,review=review)
    return items

data=project(get,reviews)
assert data==read(ROOT/'docs/.vitepress/theme/data/grounded-trace.json')
import math
cases={}
for tenth in (2,4,5,6,8):
    x=F(tenth,10)
    for same in (0,1):
        y=1-x
        a,b,c,d=F(8,10),F(2,10),F(1,10),F(1 if same else 9,10)
        u=x*a+y*b
        post=x*a/u
        conditional=post*c+(1-post)*d
        seq=u*conditional
        token=u*(x*c+y*d)
        weight=x*a*c/seq
        assert seq==x*a*c+y*b*d and (seq==token)==bool(same)
        assert seq-token==x*y*(a-b)*(c-d)
        def loss(delta):
            ratio=float(x/y)*math.exp(delta)
            return -math.log(float((ratio*a*c+b*d)/(ratio+1)))
        assert abs((loss(1e-5)-loss(-1e-5))/2e-5-float(x-weight))<1e-9
        cases[f'{tenth}/{same}']={k:round(float(v),6) for k,v in dict(prior=x,posterior=post,
            conditional=conditional,seq=seq,token=token,responsibility=weight,gradient=x-weight).items()}
assert cases['6/0']==dict(prior=.6,posterior=.857143,conditional=.214286,seq=.12,token=.2352,responsibility=.4,gradient=.2)
import io,contextlib,collections
blocks=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.S|re.M)
expr,clock=blocks
assert len(expr.splitlines())==2
buf=io.StringIO()
with contextlib.redirect_stdout(buf):exec(clock,{})
assert buf.getvalue().splitlines()==['E02 任务或尝试不同','E03 8 分钟','删掉偏移 缺少时间偏移']
examples=[json.loads(s) for s in re.findall(r'^\x60{3}json\n(.+?)\n\x60{3}',page,re.S|re.M)]
assert examples==[data['F%02d'%i]['response'] for i in (1,2,6,5,18,17)]
def verify(e):
    assert sha(e['rendered'].encode())==e['rendered_sha256'] and e['direct_template_ids_equal']
    assert len(e['input_ids'])==e['input_tokens'] and e['attention_mask']==[1]*e['input_tokens']
counts=report['counts']
calls=0
budgets={}
for item in report['requests']:
    rid=item['request_id']
    packet=get('packets/'+rid)
    assert packet['packet_id']==item['packet_id'] and packet['status']==item['status']
    assert not packet['generation_executed']
    limit=packet['request']['input_token_limit']
    ids=[]
    steps=[]
    if packet['base_encoding']:
        verify(packet['base_encoding'])
        calls+=1
        steps.append(packet['base_encoding']['input_tokens'])
    for trial in packet['packing_trials']:
        verify(trial['encoding'])
        calls+=1
        steps.append(trial['encoding']['input_tokens'])
        assert trial['previous_ids']==ids
        if steps[-1]<=limit:
            assert trial['decision']=='include'
            ids.append(trial['candidate_id'])
        else:assert trial['decision']=='exclude_over_budget'
    assert ids==[i['id'] for i in packet['registry']]==item['included_ids']
    if ids:
        enc=packet['encoding']
        verify(enc)
        calls+=1
        assert enc['input_tokens']==item['input_tokens']<=limit and item['status']=='ready'
    else:assert item['input_tokens'] is None and packet['encoding'] is None
    budgets[rid]=[limit,steps,ids,item['input_tokens']]
assert budgets['R01']==[1536,[193,252,302,360],['E01','E02','E03'],360]
assert budgets['R21']==[360,*budgets['R01'][1:]]
assert budgets['R22']==[359,[193,252,302,360],['E01','E02'],302]
assert budgets['R14'][1:]==[[190,4233,242],['E02'],242]
assert calls==counts['encoding_calls']==63
statuses=collections.Counter()
spans=0
for obj in report['responses']:
    fid=obj['fixture_id']
    check=get('checks/'+fid)
    assert check['raw_sha256']==obj['raw_sha256']==sources[r+'raw-responses/'+fid+'.utf8']
    assert check['status']==obj['status'] and not check['deliverable'] and check['semantic_support']=='not_reviewed'
    statuses[check['status']]+=1
    packet=get('packets/'+check['request_id'])
    assert packet['packet_id']==check['packet_id']
    for hit in check['citations']:
        spans+=1
        row=next(a for a in packet['registry'] if a['id']==hit['evidence_id'])
        assert row['record_id']==hit['record_id']
        text=row['text']
        quote=hit['quote']
        start,end=hit['codepoints']
        byte_start,byte_end=hit['utf8_text_bytes']
        locs=[i for i in range(len(text)) if text.startswith(quote,i)]
        assert len(locs)==hit['matches_found'] and locs[hit['occurrence']-1]==start
        assert len(text[:start].encode())==byte_start
        assert ''.join(a['text'] for a in hit['parts'])==quote
        for line in expr.splitlines():assert eval(line)
assert spans==16 and statuses==counts['response_statuses'] and counts==cpu['counts']
assert [x['kind'] for x in get('checks/F51')['citations'][0]['parts']]==['raw_file','synthetic_separator','raw_file']
assert len(get('invalid-checks'))==16 and all(i['matches_expected'] and i['state_unchanged'] for i in get('invalid-checks'))
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(cpu_path),budgets=budgets,counts=counts,
            spans=spans,clock=buf.getvalue(),examples=len(examples),scores=data)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
