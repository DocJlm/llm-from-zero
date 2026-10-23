from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'research/implementation-log.md';raw=p.read_bytes();before=(D/'before/research/implementation-log.md').read_bytes();assert raw.startswith(before);fixed=raw.rstrip(b'\r\n')+b'\r\n';assert fixed.startswith(before);p.write_bytes(fixed)
p=R/'research/minimax-music3-formal-acceptance-v1.json';a=json.loads(p.read_bytes());a['failures_preserved'].append({'evidence':'minimax-music3-formal-v1/index-v1.log','reason':'Whitespace check rejected one newly appended blank line at implementation-log EOF','repair':'Removed only excess trailing newline from this batch append;historical prefix remains byte-identical'});p.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=R/'research/reading/minimax-music3-formal-v1.md';s=p.read_text(encoding='utf8');s+='\n提交前空白检查首次发现本批implementation-log追加内容末尾多余空行；仅修剪新后缀，历史前缀逐字节保持。index-v1失败日志保留，随后v2重新建立暂存字节证明；不涉及正文、组件或实验修改。\n';p.write_text(s,encoding='utf8')
s=(D/'stage-proof.py').read_text(encoding='utf8');s=s.replace("assert not git('diff','--cached','--name-only').strip(),'Unexpected preexisting staged changes'","# v1 staged this same bounded batch; verify its existing index paths below.")
s=s.replace("'research/minimax-music3-formal-v1/index-v1.log','research/minimax-music3-formal-v1/index-v1.status.json'","'research/minimax-music3-formal-v1/index-v2.log','research/minimax-music3-formal-v1/index-v2.status.json'")
s=s.replace("assert len(files)==len(set(files))","assert len(files)==len(set(files))\nassert {x.decode('utf8') for x in git('diff','--cached','--name-only','-z').split(b'\\0') if x}<=set(files),'Unrelated staged path'")
p=D/'stage-proof-v2.py';assert not p.exists();p.write_text(s,encoding='utf8')
print(json.dumps({'historical_log_prefix_preserved':True,'new_trailing_bytes_removed':len(raw)-len(fixed),'index_v1_failure_retained':True}))
