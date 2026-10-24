from pathlib import Path
import json,hashlib,sys,importlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits'
assert json.loads((D/'package-v1.status.json').read_bytes())['exit_code']==0
assert json.loads((D/'package-check.json').read_bytes())['passed']
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
names=['protocol.py','check-protocol.py','README.md','training-design.md'];before=[]
for name in names:
    p=L/name;q=D/'before-corrections'/name;q.parent.mkdir(parents=True,exist_ok=True);assert not q.exists();q.write_bytes(p.read_bytes());before.append({'current':p.relative_to(R).as_posix(),'before':rec(q)})
sys.path.insert(0,str(L));import protocol
values=['','AB',7,None];observed=[]
for value in values:
    try:protocol.validate({'op':'label','slot':0,'value':value});status='accepted'
    except Exception as e:status=type(e).__name__
    observed.append({'value':value,'before':status})
assert [x['before'] for x in observed]==['accepted','accepted','TypeError','TypeError']
p=L/'protocol.py';s=p.read_text(encoding='utf8');old="    if op=='label' and command['value'] not in ('ABCD' if command['slot']==0 else '0123'):raise ValueError('character slot alphabet')";assert old in s
s=s.replace(old,"    if op=='label' and (not isinstance(command['value'],str) or len(command['value'])!=1 or command['value'] not in ('ABCD' if command['slot']==0 else '0123')):raise ValueError('one character in slot alphabet')");p.write_text(s,encoding='utf8',newline='\n')
p=L/'check-protocol.py';s=p.read_text(encoding='utf8');old="{'op':'unknown'}]";assert old in s;s=s.replace(old,"{'op':'unknown'},*({'op':'label','slot':0,'value':v} for v in ['', 'AB', 7, None])]");p.write_text(s,encoding='utf8',newline='\n')
p=L/'README.md';s=p.read_text(encoding='utf8');assert '协议18项检查' in s;s=s.replace('协议18项检查','协议22项检查');p.write_text(s,encoding='utf8',newline='\n')
p=L/'training-design.md';s=p.read_text(encoding='utf8');old='形状的离散几何在spec.py定义，不用抗锯齿或系统字体。';assert old in s
s=s.replace(old,'公共颜色、坐标和字形在spec.py；render.py用整数像素定义圆x²+y²≤36、13×13方形，以及−6≤y≤6且2|x|≤y+6的三角形，oracle独立实现。这里x/y相对各对象中心，不用抗锯齿或系统字体。');p.write_text(s,encoding='utf8',newline='\n')
p=R/'research/reading/preserve-edits-core-v1.md';s=p.read_text(encoding='utf8').replace('18项协议检查','22项协议检查');p.write_text(s,encoding='utf8',newline='\n')
p=D/'self-review.md';s=p.read_text(encoding='utf8').replace('## 包外运行结束后待修正的两个局部项','## 初次包外运行结束后已落盘的两个局部修正');s+='\n初次完整包外流程已终态成功后才进行修改。直接驱动确认空串/AB此前被接受、整数/None给TypeError；四种现在均给明确ValueError。全部请求与新增边界的检查状态看protocol-v2，最终包差异与文件检查看package-final-check.json。\n';p.write_text(s,encoding='utf8',newline='\n')
importlib.reload(protocol)
for row in observed:
    try:protocol.validate({'op':'label','slot':0,'value':row['value']})
    except ValueError:row['after']='ValueError'
    else:raise AssertionError(row)
record={'applied':True,'waited_initial_package_terminal_success':True,'source_before':before,'source_after':[rec(L/n) for n in names],'label_boundary_driver':observed,'model_renderer_oracle_score_data_unchanged':True,'next':'Run protocol-v2, then bounded final repack with unchanged source identities; no repeated neural tests needed for this correction.'}
with (D/'core-corrections.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'corrected_files':names,'label_boundaries':observed},ensure_ascii=False))
