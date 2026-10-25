from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
p=R/'research/manifests/doorway-world-run-v1.json';m=json.loads(p.read_text('utf8'))
shutil.copyfile(p,D/'manifest-before-readme-correction.json')
old=m['changed_lab_files'];q=R/'labs/155-doorway-world/README.md'
row={'path':q.relative_to(R).as_posix(),'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()}
assert len(old)==1 and old[0]['path']==row['path'] and old[0]['sha256']!=row['sha256']
m['changed_lab_files']=[row];p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'README-correction.json').write_text(json.dumps({'before_lock':old,'after_lock':[row],
    'scope':'Update two older README sentences that still described the now-implemented queue as pending. No executable source or test artifact changed.'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('README route/status corrected and current lock updated')
