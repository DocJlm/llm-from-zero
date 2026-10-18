from pathlib import Path
import copy,json,sys
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/114-multimodal-evidence';sys.path.insert(0,str(LAB))
import packet_v1 as old
import packet_v2 as new
from evidence_v1 import canonical,sha
out=LAB/'results/packet-stage-v2';out.mkdir(parents=True,exist_ok=False)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
packet=read(LAB/'results/packet-first-v1/packet.json');answer=read(LAB/'results/packet-first-v1/candidate-authored.json')
state=read(LAB/'examples/operator-state.json');bundle=new.make_bundle(LAB/'results/bundle-v1',packet['catalog_sha256'],state)
bad=copy.deepcopy(answer);bad['claims'][1]['citations']=[]
before=old.check_candidate(bundle,packet,packet['packet_sha256'],canonical(bad));after=new.check_candidate(bundle,packet,packet['packet_sha256'],canonical(bad))
checks=[{'id':'reproduce-and-repair-second-claim-stage','passed':before['code']==after['code']=='invalid_citations' and before['stage']=='citation' and after['stage']=='claim_shape','before':before,'after':after,'candidate':bad}]
first=copy.deepcopy(answer);first['claims'][0]['text']=''
result=new.check_candidate(bundle,packet,packet['packet_sha256'],canonical(first));checks.append({'id':'first-claim-stage','passed':result['stage']=='claim_shape' and result['code']=='invalid_claim_text','actual':result})
bad_cite=copy.deepcopy(answer);bad_cite['claims'][1]['citations'][0]['quote']='not present'
result=new.check_candidate(bundle,packet,packet['packet_sha256'],canonical(bad_cite));checks.append({'id':'citation-stage-retained','passed':result['stage']=='citation' and result['code']=='quote_not_found','actual':result})
before=old.check_candidate(bundle,packet,packet['packet_sha256'],canonical(answer));after=new.check_candidate(bundle,packet,packet['packet_sha256'],canonical(answer))
checks.append({'id':'valid-output-identical','passed':before==after and after['mechanical_status']=='passed','actual':after})
report={'passed':all(x['passed'] for x in checks),'count':len(checks),'checks':checks,'model_runs':0,'scope':'targeted diagnostic-stage repair only',
        'sources':[{'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':sha(p.read_bytes())} for p in [LAB/'packet_v1.py',LAB/'packet_v2.py',LAB/'packet_cli_v2.py']]}
(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':report['count']}));raise SystemExit(0 if report['passed'] else 1)
