from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert read(D/'delivery-v1.status.json')['exit_code']==1
p=R/'research/implementation-log.md';before=p.read_bytes();raw=D/'corrections/implementation-log-before-trim.md';raw.parent.mkdir(exist_ok=True);assert not raw.exists();raw.write_bytes(before)
after=before.rstrip(b'\r\n')+b'\r\n';assert len(after)<len(before);assert after.startswith((D/'before/research/implementation-log.md').read_bytes());p.write_bytes(after)
maintenance=read(D/'maintenance-preservation.json');r=maintenance['changes']['research/implementation-log.md'];r['after_sha256']=rec(p)['sha256'];r['insertion_bytes']-=len(before)-len(after);r['trimmed_only_new_trailing_blank_bytes']=len(before)-len(after);r['pretrim_snapshot']=rec(raw)
put(D/'maintenance-preservation-v2.json',maintenance)
s=(D/'check-delivery.py').read_text(encoding='utf8').replace("D/'maintenance-preservation.json'","D/'maintenance-preservation-v2.json'")
s=s.replace("assert all(v==0 for v in statuses.values())","assert statuses.get('delivery-v1.status.json')==1;assert all(v==0 for k,v in statuses.items() if k!='delivery-v1.status.json')")
s=s.replace("'statuses_terminal_success':statuses","'statuses_terminal_with_preserved_initial_EOF_failure':statuses")
with (D/'check-delivery-v2.py').open('x',encoding='utf8') as f:f.write(s)
s=(D/'audit-staged.py').read_text(encoding='utf8').replace("D/'delivery-v1.status.json'","D/'delivery-v2.status.json'").replace("':(exclude)research/hunyuan-video-primary-v1/*.log'","':(exclude)research/hunyuan-video-primary-v1/*.log',':(exclude)research/hunyuan-video-primary-v1/corrections/**'")
with (D/'audit-staged-v2.py').open('x',encoding='utf8') as f:f.write(s)
note='''# 本批检查中的修正

首次delivery-v1在git diff --check处失败：工程日志新追加段留下文件末尾空行。尚未到后续交付检查，因此不将该次登记为通过。只修剪本次新增段末尾换行，旧工程日志全部字节仍为前缀；原追加版本保存在corrections/implementation-log-before-trim.md，首次退出1与输出保留。

后续check-delivery-v2采用更新后的维护文件校验值，并只将已知delivery-v1退出1列为历史失败，其他阶段仍必须退出0。旧脚本及初版锁不改，追加v2锁与最终检查；不重跑论文下载、数学检查或旧实验。

此前许可差异输出截断后已完整重读1.5 NOTICE；一次尝试读取不带日期的remaining文件发现不存在，实际维护目标为first-edition-remaining-20261021.md，未改错文件。两份上游展示config尾逗号按原样保留，不当成本项目解析器故障。
'''
with (D/'repairs.md').open('x',encoding='utf8') as f:f.write(note)
sources=[R/r['path'] for r in read(D/'final-draft-source-lock.json')]+[D/n for n in ['repair-final-blank.py','check-delivery-v2.py','audit-staged-v2.py','repairs.md']]
put(D/'final-draft-source-lock-v2.json',[rec(p) for p in sources])
accept_path=R/'research/hunyuan-video-primary-acceptance-v1.json';accept=read(accept_path);accept['maintenance']=rec(D/'maintenance-preservation-v2.json');accept['evidence']['final_supplement_source_lock']=rec(D/'final-draft-source-lock-v2.json');accept['preserved_initial_failure']='delivery-v1: appended implementation-log final blank line; repaired only newly appended bytes, recheck v2 required'
accept_path.write_text(json.dumps(accept,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
manifest_path=R/'research/manifests/hunyuan-video-primary-v1.json';manifest=read(manifest_path);manifest['final_supplement_source_lock']=rec(D/'final-draft-source-lock-v2.json');manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print({'repaired':True,'removed_new_blank_bytes':len(before)-len(after),'source_files_v2':len(sources),'original_log_bytes_preserved':True})
