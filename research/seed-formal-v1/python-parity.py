from pathlib import Path
import hashlib,itertools,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from test_routes import fixture
from independent_score import grade
from finite_routes import flawed_reward
from route_io import write_json
t=fixture();t['max_actions']=5;h=hashlib.sha256();count=0
for length in range(6):
    for actions in itertools.product(t['nodes']+['STOP'],repeat=length):
        actions=list(actions);r=grade(t,actions);item=[actions,r['reason'],int(r['success']),flawed_reward(t,actions)]
        h.update((json.dumps(item,separators=(',',':'))+'\n').encode());count+=1
write_json(D/'python-parity.json',{'cases':count,'sha256':h.hexdigest(),'scope':'original independent Python grader versus newly ported browser fixed-map logic','model_calls':0})
print({'cases':count,'sha256':h.hexdigest()})
