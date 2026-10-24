"""Execute only from unpacked Lab code and freshly rebuilt data."""
from pathlib import Path
import argparse,sys,json
p=argparse.ArgumentParser();p.add_argument('--lab',required=True);p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args()
lab=Path(a.lab).resolve();sys.path.insert(0,str(lab))
import torch,model,views,protocol,scoring
from model import BeatFlow,stack_conditions
from views import View,make_view
from protocol import new_dir,write_json,parse_json
out=new_dir(a.output);assert all(Path(m.__file__).resolve().is_relative_to(lab) for m in (model,views,protocol,scoring))
ids={};view_reports={}
for family in ('G','E'):
    view_reports[family]=make_view(a.data,out/family,family,'test',smoke=True)
g=View(out/'G');e=View(out/'E');gids=sorted(g.cases);eids=sorted(e.cases)
conditions=stack_conditions([g.load(rid) for rid in gids]+[e.load(rid) for rid in eids[:4]])
torch.set_num_threads(2);torch.manual_seed(153);torch.use_deterministic_algorithms(True);net=BeatFlow('timed').eval()
with torch.no_grad():prediction=net(torch.zeros(8,200,4),torch.full((8,),.5),conditions)
assert prediction.shape==(8,200,4) and torch.isfinite(prediction).all() and not prediction.any()
score=scoring.Scorer(a.data);fixture=lab/'results/reference-v1/oracle-0';entry=parse_json((fixture/'entry.json').read_bytes());r=score.score(entry['request_id'],fixture,entry);assert r['strict']
report={'passed':True,'imports_from_extracted_lab':True,'view_reports':view_reports,'parameters':sum(p.numel() for p in net.parameters()),'batch':8,'G':4,'E':4,'shape':list(prediction.shape),'forward_entries':1,'forward_completed':1,'autograd':0,'optimizer_updates':0,'oracle_from_package_passed':True,'neural_quality_claim':False,'torch':torch.__version__,'python':sys.version.split()[0]}
write_json(out/'results.json',report);write_json(out/'read-audit-G.json',g.store.audit);write_json(out/'read-audit-E.json',e.store.audit);print(json.dumps(report))
