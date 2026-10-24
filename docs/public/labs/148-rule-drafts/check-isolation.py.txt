"""Real CLI child processes with protected dataset opens denied by audit hook."""
import argparse,json,subprocess,sys
from pathlib import Path
from common import new_dir,write_json,read_json,require

CHILD=r'''import sys,runpy,json,os
from pathlib import Path
lab=Path(sys.argv[1]).resolve();target=sys.argv[2];proof=Path(sys.argv[3]);blocked=set(json.loads(sys.argv[4]));argv=sys.argv[5:];attempts=[];phase='probe'
def audit(event,args):
 if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
  name=Path(os.fsdecode(args[0])).name
  if name in blocked:
   attempts.append({'phase':phase,'name':name});raise PermissionError('Protected dataset access: '+name)
sys.addaudithook(audit);root=Path(argv[argv.index('--data')+1])
for name in sorted(blocked):
 try:open(root/name,'rb')
 except PermissionError:pass
assert len(attempts)==len(blocked)
phase='execution';sys.path.insert(0,str(lab));sys.argv=[str(lab/target)]+argv
try:
 runpy.run_path(sys.argv[0],run_name='__main__');assert len(attempts)==len(blocked)
 proof.write_text(json.dumps({'passed':True,'probe_denials':len(blocked),'execution_denials':0,'blocked_names':sorted(blocked),'scope':'Python audit open hook for these actual CLI runs; not OS sandbox'},indent=2)+'\n',encoding='utf8')
except BaseException:
 proof.write_text(json.dumps({'passed':False,'attempts':attempts},indent=2)+'\n',encoding='utf8');raise
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out).resolve();lab=Path(__file__).resolve().parent;data=str(Path(a.data).resolve());results=[]
 jobs=[('training','train.py',{'answers.jsonl','worlds.jsonl','public-problems.jsonl'},['--data',data,'--out',str(out/'training'),'--updates','1','--batch-questions','1','--validate-every','1','--validation-questions','1']),('generation','generate.py',{'answers.jsonl','worlds.jsonl','train.jsonl','validation.jsonl'},['--data',data,'--checkpoint',str(Path(a.checkpoint).resolve()),'--out',str(out/'generation'),'--limit','1','--max-new','4','--depth','2','--temperature','0.9'])]
 for name,target,blocked,argv in jobs:
  proof=out/(name+'-audit.json')
  with (out/(name+'.log')).open('xb') as f:proc=subprocess.run([sys.executable,'-B','-X','utf8','-c',CHILD,str(lab),target,str(proof),json.dumps(sorted(blocked)),*argv],stdout=f,stderr=subprocess.STDOUT)
  results.append({'name':name,'exit_code':proc.returncode,'audit':read_json(proof) if proof.exists() else None});write_json(out/(name+'-result.json'),{'passed':proc.returncode==0,'child':results[-1]});require(proc.returncode==0 and results[-1]['audit']['passed'],'Isolation child '+name)
 write_json(out/'results.json',{'passed':True,'children':results,'optimizer_updates_in_parent':0,'neural_forwards_in_parent':0,'child_summaries':[read_json(out/name/'summary.json') for name,_,_,_ in jobs]});print({'passed':True,'children':len(results)})
if __name__=='__main__':main()
