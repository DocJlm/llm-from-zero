from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-primary-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='fcf60ac48031a9ecdf52ba56dfd49ca902781d09'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/name).read_bytes())
mapping=[]
for family in ['foley','auk']:
    for name in ['README.md','tree.json']:
        source=R/'.references/hunyuan-video-primary-v1'/family/name;dest=C/family/name;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(source.read_bytes())
        mapping.append({'source':source.relative_to(R).as_posix(),'path':dest.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'prior_reading':'downloaded_unread for README; identity/tree fields only for tree'})
(D/'prior-cache-mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'run-command.py').write_bytes((R/'research/hunyuan-video-formal-v1/run-command.py').read_bytes())
s=(R/'research/hunyuan-video-primary-v1/fetch_primary.py').read_text(encoding='utf8').replace('hunyuan-video-primary-v1','hunyuan-audio-primary-v1');(D/'fetch_primary.py').write_text(s,encoding='utf8',newline='\n')
start={'date':'2026-10-25','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','formal_content':345,'navigation':7,'scope':'Foley video-conditioned audio and AuK speech generation/editing: primary sources, complete report reading, critical arithmetic, original teaching candidates and adoption contract','new_agents':0,'new_model_weights':0,'inference_API':0,'GPU':0,'fees':0,'old_audio_listening_or_review_authorization_reused':False,'new_media_heard_or_played':False}
(D/'start.json').write_text(json.dumps(start,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(start)
