from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'docs/zh-cn/labs/workflow-selection.md';old=(D/'before/docs/zh-cn/labs/workflow-selection.md').read_bytes();before=p.read_bytes()
marker=b'\r\n## 8.';assert old.count(marker)==1
note='接着做[Lab140](/zh-cn/labs/sparse-blocks)，把“保留哪些历史消息”推进到“访问哪些KV块”，同时检查索引器梯度与恢复阶段。'.encode()
new=old.replace(marker,b'\r\n'+note+b'\r\n'+marker,1)
assert before.replace(b'\r\n',b'\n')==new.replace(b'\r\n',b'\n')
assert new.replace(b'\r\n'+note+b'\r\n',b'',1)==old
sha=lambda b:hashlib.sha256(b).hexdigest()
record={'path':p.relative_to(R).as_posix(),'reason':'The backlink repair normalized one existing CRLF article to LF; restore its original bytes except the intended insertion.','before_sha256':sha(before),'after_sha256':sha(new),'normalized_text_unchanged':True,'original_bytes_outside_insertion_preserved':True,'build_reused_because_only_line_ending_bytes_changed':True}
p.write_bytes(new)
lock=json.loads((D/'final-source-lock.json').read_bytes());row=next(x for x in lock if x['path']==record['path']);assert row['sha256']==record['before_sha256'];row.update(bytes=len(new),sha256=record['after_sha256'])
(D/'final-source-lock.json').write_text(json.dumps(lock,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'line-ending-repair.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
accept=R/'research/minimax-m3-formal-acceptance-v1.json';obj=json.loads(accept.read_bytes());obj['final_byte_preservation_repair']=record;accept.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
reading=R/'research/reading/minimax-m3-formal-v1.md'
with reading.open('a',encoding='utf8',newline='\n') as f:f.write('\n提交前恢复Lab139回链页原有CRLF，仅保留新增两行；规范化文本与浏览器验收版本完全一致，未重复构建。详`line-ending-repair.json`。\n')
print(json.dumps(record))
