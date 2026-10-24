import argparse
from protocol import *
from scoring import Scorer
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--ids',required=True);p.add_argument('--outputs',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    out=new_dir(a.output);ids=parse_json(Path(a.ids).read_bytes());entries=jsonl_read((Path(a.outputs)/'outputs.jsonl').read_bytes());s=Scorer(a.data);report=s.batch(ids,a.outputs,entries);write_json(out/'results.json',report);write_json(out/'truth-read-audit.json',s.store.audit);print(json.dumps({k:report[k] for k in ['requested','strict_successes','protocol_successes']}))
