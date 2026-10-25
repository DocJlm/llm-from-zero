from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
p=R/'output/playwright/hunyuan-audio-formal/downloaded-lab153.zip';manifest=json.loads((R/'research/beat-preservation-recovery-v1/package-manifest.json').read_text(encoding='utf8'));raw=p.read_bytes();assert len(raw)==manifest['zip_bytes'] and sha(raw)==manifest['zip_sha256']
with zipfile.ZipFile(p) as z:
    assert len(z.namelist())==len(set(z.namelist()))==manifest['file_count']
    for m in manifest['members']:
        value=z.read('153-beat-preservation/'+m['path']);assert len(value)==m['bytes'] and sha(value)==m['sha256'],m['path']
result={'passed':True,'browser_click_download':True,'url':'http://127.0.0.1:4213/llm-from-zero/labs/153-beat-preservation/beat-preservation-workflow-v1.zip','bytes':len(raw),'sha256':sha(raw),'members_verified':manifest['file_count'],'matches_original_package':True,'new_neural_calls':0}
(D/'download-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(result))
