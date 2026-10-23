from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-integration-v1'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='9b22f0ee228f4edae9f57e93523a895a0d442840'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
C.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['run-command.py','model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']:
 shutil.copyfile(R/'research/hunyuan-hy3-code-v1'/name,D/name)
src=(R/'research/hunyuan-hy3-code-v1/acquire.py').read_text(encoding='utf8');src=src[:src.index("if __name__=='__main__':")];src=src.replace('hunyuan-hy3-code-v1','hunyuan-hy3-integration-v1');(D/'acquire.py').write_text(src,encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Remaining adopted Hy3 training guides/patches, RL batch/loss units and tool roundtrip; original Lab148 implementation after source contract','formal_content':327,'navigation':7,'new_agents':0},indent=2)+'\n',encoding='utf8');print(head)
