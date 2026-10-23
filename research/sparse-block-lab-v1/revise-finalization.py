"""Reconcile the final v2 package with preserved v1 executions and maintenance bytes."""
from pathlib import Path
import ast,hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks';B=D/'before-package-v2'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
package=read(D/'package.json');external=read(D/'external-check.json');oldpackage=read(B/'package.json')
assert package['bytes']==645414 and package['members']==31 and sha(R/package['path'])==package['sha256']=='6217f93fb9d09224d810173964360acfa84ba5a052999b21e8a13e98770a1e83'
assert external['passed'] and external['package_sha256']==package['sha256'] and len(external['commands'])==6 and all(x['exit_code']==0 for x in external['commands'])
assert len(external['compared_files'])==15 and all(x['equal_bytes'] for x in external['compared_files'])
with zipfile.ZipFile(R/package['path']) as z:
    assert z.testzip() is None
    for row in read(L/'MANIFEST.json')['files']:assert sha(L/row['path'])==row['sha256']==hashlib.sha256(z.read('140-sparse-blocks/'+row['path'])).hexdigest()
counts={'model_forwards':0,'backward_calls':0,'optimizer_steps':0}
for name in ['model-check-v1','model-check-v2','model-check-v3']:
    m=read(L/name/'results.json');assert m['passed']
    for k,v in m['actual_counts'].items():counts[k]+=v
for ext in [read(D/'external-v1/external-check.json'),external]:
    for k,v in ext['new_model_counts'].items():counts[k]+=v
assert counts=={'model_forwards':100,'backward_calls':70,'optimizer_steps':30}
for name,h in read(L/'model-check-v3/results.json')['source_sha256'].items():assert sha(L/name)==h
assert (L/'worlds.py').read_bytes().endswith(b'\n') and not (L/'worlds.py').read_bytes().endswith(b'\n\n')
for p in list(L.glob('*.py'))+list(D.glob('*.py')):ast.parse(p.read_text(encoding='utf8'))
files=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()];assert len(files)==36
(D/'lab-file-index.json').write_bytes(pack(files))
accept=read(R/'research/sparse-block-lab-acceptance-v1.json')
accept['model'].update(runs=5,actual_total_counts=counts)
accept['reference']['runs']=4;accept['program_control']['actual_runs']=3;accept['lab_files']=36;accept['package']=package
accept['external'].update(final_package_version='v2',v1_and_v2_each_six_commands_exit0=True,each_identical_output_files=15,retained_ignored_directories=['.references/lab140-external-run','.references/lab140-external-run-v2'])
accept['corrections'].append('First stagedwhitespace checkfailed oncurrentworlds extraEOFblank andbytepreservedv1snapshot;currentfile fixed,prior snapshotsretained;newv2package andactualrerunverified')
for row in accept['drafts']:row['sha256']=sha(R/row['path'])
(R/'research/sparse-block-lab-acceptance-v1.json').write_bytes(pack(accept))
manifest=read(R/'research/manifests/sparse-block-lab-v1.json');manifest['package']=package;manifest['prior_v1_package']=oldpackage
(R/'research/manifests/sparse-block-lab-v1.json').write_bytes(pack(manifest))
status=read(D/'execution-status.json');status['package_v2_session']={'session_id':8322,'terminal_exit_code':0,'new_model_v3_and_final_external_rerun':True,'six_children_each_exit0':True,'15_outputs_equal_bytes':True}
status['actual_model_totals_all_runs']={'model_forwards':100,'backward_calls':70,'optimizer_steps_including_replay':30,'longest_continuous_updates':3,'complete_training_runs':0,'generated_answers':0}
status['first_index_check']={'exit_code':1,'reason':'extra blank atEOF incurrentworlds andpreservedsource-v1/worlds','raw_log':'index-whitespace-v1.log','current_fixed':True,'historical_snapshot_bytes_preserved':True}
status['additional_retained_ignored_directory']='D:/零基础入门大模型/.references/lab140-external-run-v2'
(D/'execution-status.json').write_bytes(pack(status))
# Only replace this batch's inserted/appended portions; preserve older bytes.
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    assert (R/name).read_bytes()==(B/'maintenance'/name).read_bytes()
def replacements(s):
    return (s.replace('lab140-sparse-blocks-v1.zip','lab140-sparse-blocks-v2.zip').replace('645395B','645414B').replace(oldpackage['sha256'],package['sha256'])
        .replace('v1/v2/包外总60/42/18','v1/v2/v3及两次包外总100/70/30').replace('三次总60/42/18','五次总100/70/30'))
p=R/'HANDOFF.md';old=(D/'before/HANDOFF.md').read_bytes();current=p.read_bytes();i=old.index(b'\n')+1;assert current[:i]==old[:i] and current.endswith(old[i:])
insert=current[i:len(current)-len(old[i:])].decode();insert=replacements(insert)
insert=insert.replace('中文空格包外六命令各0，15输出逐字节同参考','最终v2中文空格包外六命令各0，15输出逐字节同参考；旧v1及运行证据保留')
p.write_bytes(old[:i]+insert.encode()+old[i:])
assert hashlib.sha256(p.read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=(D/'before/research/implementation-log.md').read_bytes();current=p.read_bytes();assert current.startswith(old)
tail=replacements(current[len(old):].decode())+'\r\n暂存检查发现当前worlds末尾多空行与历史快照空行，原失败日志保留；仅修当前源码，历史快照字节不改。最终v2包645414B/31成员已另实际包外六命令通过，15输出同字节；新增model-v3及第二次包外诊断，累计100前向70反向30更新含重放，最长3步。新v2临时忽略目录也保留，未再次删除。\r\n'
p.write_bytes(old+tail.encode())
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
for e in o['entries']:
    if e['name'] in ['MiniMax-M3','MiniMax-M3.1 Flash']:
        e['Lab140'].update(package=package['path'],sha256=package['sha256'],actual_model_counts=counts,package_version='v2',final_external_six_commands_exit0=True)
ls=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);p.write_bytes(new.encode())
p=R/'research/reading/sparse-block-lab-v1.md';s=p.read_text(encoding='utf8');s=replacements(s)
s=s.replace('三次运行分别为v1/v2/包外','四次运行分别为v1/v2/两次包外').replace('3456次总调用当成3456个不同场景','4608次总调用当成4608个不同场景')
s=s.replace('两次实际程序运行总55,296控制行','三次实际程序运行总82,944控制行')
s=s.replace('v1/v2/包外三次共60/42/18','v1/v2/v3及两次包外共100/70/30')
s=s.replace('model-check-v2保留真实执行','model-check-v2及最终model-check-v3保留真实执行')
s=s.replace('旧结果未覆盖。','旧结果未覆盖。首次暂存空白检查失败后，当前worlds文件只移除末尾多余空行；旧源码快照字节保留，v2包及model-v3/第二次包外执行另有记录。')
s=s.replace('**645395B、31成员','**645414B、31成员')
s=s.replace('证据与stdout/stderr保留。','最终v2及旧v1的证据与stdout/stderr都保留；两个版本各六命令/15文件同字节。')
s=s.replace('该忽略目录保持原位；','该忽略目录保持原位，第二次运行的`.references/lab140-external-run-v2`也保留且未请求删除；')
p.write_text(s,encoding='utf8')
(D/'package-v2-finalization.json').write_bytes(pack({'passed':True,'package':package,'actual_model_counts':counts,'lab_files':36,'prior_failure_log_retained':True,'prior_source_snapshots_byte_preserved':True,'old_maintenance_prefix_and_non_MiniMax_bytes_preserved':True}))
print(json.dumps({'passed':True,'package_bytes':645414,'members':31,'model_counts':counts,'lab_files':36}))
