from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
locks={};blobs=0
for name in ['hunyuan-3d-primary-v1','hunyuan-3d-code-v1','hunyuan-3d-paint-v1','hunyuan-3d-pbr-v1','hunyuan-3d25-adoption-v1']:
    data=json.loads((R/'research/manifests'/(name+'.json')).read_text('utf8'))
    for item in data['files']:
        p=(R/item['path']).resolve();assert p.is_relative_to(R.resolve());raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==item['sha256'],p
        identity=item.get('git_identity',{})
        if identity.get('git_blob'):
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==identity['git_blob'];blobs+=1
        locks[item['path']]={'path':item['path'],'sha256':item['sha256'],'bytes':len(raw),'scope':'existing identity only; prior full/partial/unread status not upgraded'}
candidate=[]
for p in sorted((R/'research/hunyuan-3d25-adoption-v1/candidates').glob('*.md')):candidate.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
result={'passed':True,'fixed_files':len(locks),'git_blob_verifications':blobs,'source_locks':list(locks.values()),'candidates':candidate,
 'full_reports_reused':4,'full_report_text_pages_previously_read':67,'full_report_visual_pages_previously_read':34,
 'dependency_reports_still_partial':['RomanTex v1','MaterialMVP v2','FlashVDM v2'],'new_full_reading_credit':0,'new_Datawhale_credit':0,
 'World2_body_read':False,'latest_versions_claimed':False,'public_release_freshness_audit_still_required':True}
with (D/'source-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['source_locks','candidates']}))
