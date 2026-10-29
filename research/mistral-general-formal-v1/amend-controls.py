from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
paths=['docs/.vitepress/theme/components/RevisionLedgerLab.vue','docs/.vitepress/theme/components/mistral-general-lab.css'];changes=[]
for rel in paths:
 p=R/rel;old=p.read_bytes();backup=D/'before-controls'/rel;backup.parent.mkdir(parents=True,exist_ok=True)
 with backup.open('xb') as f:f.write(old)
 if rel.endswith('.vue'):
  a=b'<input :id="uid+\'-step\'" v-model.number="count"';b=b'<input :key="full.events.length" :id="uid+\'-step\'" v-model.number="count"'
  assert old.count(a)==1;new=old.replace(a,b)
  a=b'<td>{{value(r.value)}} / {{reference(r.revision)}}</td>';b=b'<td class="mg-answer-tokens">{{value(r.value)}} / {{reference(r.revision)}}</td>'
  assert new.count(a)==1;new=new.replace(a,b)
 else:new=old+b'\n.mg-lab .mg-answer-tokens{white-space:nowrap;word-break:normal;overflow-wrap:normal}\n'
 p.write_bytes(new);changes.append({'path':rel,'before_sha256':hashlib.sha256(old).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest(),'saved_before':backup.relative_to(R).as_posix()})
with (D/'control-amendment.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'reason':'Native range value was clamped to old max when the event count grew, while reactive label/answer used new count. Remount only when max changes. Keep answer value/reference pair atomic in the horizontally scrollable table.','changes':changes},f,ensure_ascii=False,indent=2);f.write('\n')
print('Adjusted range remount and atomic answer cells; prior source bytes retained.')
