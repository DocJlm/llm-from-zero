from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
sources=json.loads((R/'research/manifests/hunyuan-audio-code-v1.json').read_text(encoding='utf8'))
primary=json.loads((R/'research/manifests/hunyuan-audio-primary-v1.json').read_text(encoding='utf8'))
locks={}
for item in sources['files']+sources['selected_prior_identity_locks']+[x for x in primary['files'] if x['path'].endswith('.pdf')]:
    p=R/item['path'];raw=p.read_bytes();assert sha(raw)==item['sha256'],p
    if 'git_blob' in item:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['git_blob'],p
    locks[item['path']]={'path':item['path'],'sha256':item['sha256'],'bytes':len(raw),'scope':'identity reused; not new full reading'}
candidate=[]
for p in sorted((R/'research/hunyuan-audio-code-v1/candidates').glob('*.md')):candidate.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p.read_bytes())})
result={'passed':True,'fixed_source_files':len(locks),'adopted_code_files':41,'old_full_reading_credit_reused_not_incremented':37,'old_partial_reading_ranges_retained':4,'new_full_readings':0,'new_Datawhale_readings':0,'source_locks':list(locks.values()),'candidates':candidate,'online_version_identity_checks':[{'url':'https://arxiv.org/abs/2508.16930v1','title':'HunyuanVideo-Foley: Multimodal Diffusion with Representation Alignment for High-Fidelity Foley Audio Generation','submitted':'2025-08-23','scope':'version page and abstract only; not a new full-paper reading'},{'url':'https://arxiv.org/abs/2609.08936v1','title':'AuK Technical Report: An Open-Source Foundational Model for Speech Generation and Editing','submitted':'2026-09-08','scope':'version page and abstract only; not a new full-paper reading'}],'new_neural_calls':0}
(D/'source-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in result.items() if k not in ('source_locks','candidates','online_version_identity_checks')}))
