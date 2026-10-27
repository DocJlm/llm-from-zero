from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='2b2fede6cbcd333c2988b063dfc9a90115abb5c4'
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','HEAD','--name-only').strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/154-star-surface/README.md','labs/155-doorway-world/README.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
indexes=[]
for label,root in [('docs','docs/zh-cn'),('lab154','labs/154-star-surface'),('lab155','labs/155-doorway-world')]:
    b=git('ls-files','-s','-z','--',root);(D/(label+'-index.bin')).write_bytes(b);indexes.append({'root':root,'records':len(b.split(b'\0'))-1,'sha256':hashlib.sha256(b).hexdigest()})
(D/'start.json').write_text(json.dumps({'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active','date':'2026-10-27','formal_content':405,'navigation':7,'scope':'Seed3D 1.0/2.0 and Depth Anything 3 primary reports and adopted-mechanism verification; reconcile existing Lab154/155 rather than repeat them','before_files':paths,'protected_indexes':indexes,'new_agents':0,'model_calls':0,'reading_credit_at_setup':0,'public_release':False},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
source=(R/'research/seed-video-primary-v1/prepare.py').read_text('utf8')
source=source.replace("BASE = 'e7c09e5ab952fc151e576fbaa81792a483067097'",'BASE = '+repr(BASE)).replace("'formal_content': 394","'formal_content': 405")
source=source.replace("[('seedance1-v2','2506.09113v2'),\n                     ('seedance15-v3','2512.13507v3'), ('seedance2-v1','2604.14148v1')]","[('seed3d1-v1','2510.19944v1'),('seed3d2-v1','2605.13862v1'),('depth-anything3-v1','2511.10647v1')]")
assert 'seedance1-v2' not in source
(D/'prepare.py').write_text(source,encoding='utf8',newline='\n')
for name in ['run-command.py','read-pages.py']:(D/name).write_bytes((R/'research/seed-audio-primary-v1'/name).read_bytes())
source=(R/'research/seed-video-primary-v1/acquire-pages.py').read_text('utf8');begin=source.index('items=[');end=source.index('\ndef fetch(',begin)
items=[('seed3d1-blog','https://seed.bytedance.com/en/blog/seed3d-1-0-%E5%8F%91%E5%B8%83-%E4%B8%80%E5%BC%A0%E5%9B%BE%E7%94%9F%E6%88%90%E9%AB%98%E7%B2%BE%E5%BA%A6-3d-%E6%A8%A1%E5%9E%8B-%E7%BA%B9%E7%90%86%E7%94%9F%E6%88%90%E8%83%BD%E5%8A%9B-sota'),
('seed3d2-blog','https://seed.bytedance.com/en/blog/seed3d-2-0-released-higher-precision-and-greater-usability'),
('da3-blog','https://seed.bytedance.com/en/blog/seed-research-depth-anything-3-%E5%8D%95%E4%B8%80transformer%E6%9E%B6%E6%9E%84%E5%AE%9E%E7%8E%B0%E4%BB%BB%E6%84%8F%E8%A7%86%E8%A7%92%E7%A9%BA%E9%97%B4%E9%87%8D%E5%BB%BA'),
('da3-project','https://depth-anything-3.github.io/'),('seed3d1-project','https://seed3d.github.io/Seed3D/'),
('seed3d2-product','https://seed.bytedance.com/en/seed3d_2_0'),
('seed3d2-publication','https://seed.bytedance.com/en/public_papers/seed3d-2-0-advancing-high-fidelity-simulation-ready-3d-content-generation')]
source=source[:begin]+'items='+repr(items)+source[end:];(D/'acquire-pages.py').write_text(source,encoding='utf8',newline='\n')
print(json.dumps({'prepared':True,'indexes':indexes,'reading_credit':0},ensure_ascii=False))
