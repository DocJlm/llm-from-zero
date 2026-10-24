"""Actual subprocess read audits for controlled training/generation paths."""
from pathlib import Path
import argparse,json,subprocess,sys,os,runpy,time
from common import require,output_dir,write_json
def worker(specfile):
 spec=json.loads(Path(specfile).read_bytes());root=Path(spec['data']).resolve();reads=[];denied=[];allowed={'manifest.json','train.jsonl','validation.jsonl'} if spec['role']=='train' else {'manifest.json','public.jsonl'}
 def audit(event,args):
  if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)):return
  path=Path(os.fsdecode(args[0])).resolve()
  if not path.is_relative_to(root):return
  rel=path.relative_to(root).as_posix();mode=args[1];flags=args[2] if len(args)>2 else 0;reading=(mode is None and flags&os.O_WRONLY==0) or (isinstance(mode,str) and ('r' in mode or '+' in mode))
  if reading:
   if rel not in allowed:denied.append(rel);raise PermissionError('Protected data read: '+rel)
   reads.append(rel)
 sys.addaudithook(audit)
 try:(root/'answers.jsonl').read_bytes()
 except PermissionError:pass
 else:raise AssertionError('Audit probe failed')
 sys.argv=[spec['script']]+spec['args'];runpy.run_path(spec['script'],run_name='__main__');require(denied==['answers.jsonl'],'Unexpected protected read during actual run');require(set(reads)==allowed,'Required role paths did not execute');write_json(Path(spec['audit']),{'passed':True,'role':spec['role'],'allowed':sorted(allowed),'actual_reads':reads,'deliberate_denied_probe':denied,'post_probe_protected_reads':0,'actual_cli_completed':True,'scope':'Observed Python open events for the executed subprocess, not a universal security sandbox'})
def main(data,checkpoint,out):
 root=Path(__file__).resolve().parent;data=Path(data).resolve();checkpoint=Path(checkpoint).resolve();out=output_dir(Path(out).resolve());runs=[]
 plans=[('train','train.py',['--data',str(data),'--out',str(out/'train-run'),'--updates','1','--warmup','0','--batch-questions','1','--validate-every','1','--validation-questions','1']),('generate','generate.py',['--data',str(data),'--checkpoint',str(checkpoint),'--out',str(out/'generate-run'),'--max-tokens','8','--stop-after-tokens','1'])]
 for role,script,args in plans:
  spec={'role':role,'data':str(data),'script':str(root/script),'args':args,'audit':str(out/(role+'-audit.json'))};sp=out/(role+'-spec.json');write_json(sp,spec);start=time.monotonic()
  with (out/(role+'.log')).open('x',encoding='utf8') as f:p=subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'--worker',str(sp)],cwd=root,stdout=f,stderr=subprocess.STDOUT,text=True,encoding='utf8')
  require(p.returncode==0,'Audit subprocess '+role+' failed; see log');audit=json.loads((out/(role+'-audit.json')).read_bytes());require(audit['passed'],'Audit result');runs.append({'role':role,'exit_code':p.returncode,'seconds':time.monotonic()-start,'audit':audit});print({'role':role,'passed':True},flush=True)
 write_json(out/'results.json',{'passed':True,'runs':runs,'real_training_updates':1,'real_generation_committed_tokens':1,'no_neural_calls_in_parent':True,'failure_probe_exercised_before_each_real_CLI':True,'scope':'Train: train+validation+manifest; generation: public+manifest. No answer/world reads by actual paths.'})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--worker');p.add_argument('--data');p.add_argument('--checkpoint');p.add_argument('--out');a=p.parse_args()
 if a.worker:worker(a.worker)
 else:main(a.data,a.checkpoint,a.out)
