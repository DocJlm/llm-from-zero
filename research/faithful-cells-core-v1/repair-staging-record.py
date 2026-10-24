from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
before=D/'before/staging-recovery';before.mkdir(exist_ok=False)
reader=R/'research/reading/faithful-cells-core-v1.md';review=D/'review-notes.md';lock=D/'final-draft-source-lock.json'
for p in [reader,review,lock]:(before/p.name).write_bytes(p.read_bytes())
s=reader.read_text(encoding='utf8');old='此后校验与包外流程均等实际终态，不把观测超时当失败重跑。';assert old in s
reader.write_text(s.replace(old,'包外流程已按子进程终态顺序执行；首轮暂存检查staged-v1又在git add session68210完成前误启动，检测到未暂存变化而退出。该日志保留，等待原git add终态exit0后更新台账并使用staged-v2重新校验，不重启原暂存进程。'),encoding='utf8')
s=review.read_text(encoding='utf8');old='后续所有依赖操作等原handle终态。';assert old in s
review.write_text(s.replace(old,'后续首轮staged-v1也在git add session68210终态前误启动，因仍有未暂存变化失败。两次时序错误均保留日志；原git add继续等待到exit0，随后重新暂存并运行staged-v2。包外脚本内部subprocess.run已串行等待各命令结束。'),encoding='utf8')
rows=json.loads(lock.read_bytes())
for row in rows:
    p=R/row['path'];row['bytes']=p.stat().st_size;row['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
lock.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
s=(D/'check-staged.py').read_text(encoding='utf8').replace("'staged-proof.json'","'staged-proof-v2.json'").replace("'staged-v1.log'","'staged-v2.log'").replace("'staged-v1.status.json'","'staged-v2.status.json'")
with (D/'check-staged-v2.py').open('x',encoding='utf8') as f:f.write(s)
with (D/'staging-recovery-v1.json').open('x',encoding='utf8') as f:json.dump({'first_stage_check_exit':1,'reason':'Started before original git add completed; unstaged-change assertion','original_git_add_session':68210,'original_git_add_terminal_exit':0,'original_git_add_restarted':False,'prior_reader_review_lock_preserved_under':'before/staging-recovery','current_research_lock_refreshed':True,'Lab_source_data_package_unchanged':True,'next':'Restage and run staged-v2, terminal result required before commit'},f,ensure_ascii=False,indent=2);f.write('\n')
print({'repaired_records':2,'lock_files':len(rows),'old_failures_preserved':True})
