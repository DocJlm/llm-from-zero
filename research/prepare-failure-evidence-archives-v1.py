from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/failure-evidence-intake-v1';OUT.mkdir(exist_ok=False)
def raw(p):return (ROOT/p).read_bytes()
def ident(p,location):
    b=raw(p);return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'location':location}
ppo='research/reading/ppo-course-saved-verification-path-failure.md'
dpo='research/dpo-lab-identity-regression.json'
dpo_note='research/reading/dpo-lab-failures.md'
old_code='research/dpo-lab-before-identity-fix.py';fixed_code='labs/55-dpo/dpo.py'
assert b'ValueError' in raw(ppo) and '外层PowerShell返回0'.encode() in raw(ppo)
assert json.loads(raw(dpo))['before_fix_identity_equal_despite_changed_label'] is True
assert b'configuration_sha256' not in raw(old_code) and b'configuration_sha256' in raw(fixed_code)
source='labs/117-replication-target/results/reference-v1/execution/report.json'
report=json.loads(raw(source));observations=[]
for i,c in enumerate(report['cases']):
    if c['dtype']=='float64' and not c['fan_in_fan_out'] and c['merge_weights']:
        for j,control in enumerate(c['sensitivity_controls']):
            observations.append({'pointer':f'/cases/{i}/sensitivity_controls/{j}','zero_b':c['zero_b_control'],
                'reference_variant':control['reference_variant'],'passed':control['comparison']['passed'],
                'max_abs_error':control['comparison']['max_abs_error']})
assert len(observations)==4
assert all(x['passed']==x['zero_b'] for x in observations)
cases=[
    {'id':'saved_check_path','origin':'archived_project_observation','evidence':[ident(ppo,'complete archival note; traceback excerpt and outer shell status')],
     'observed':{'python_exception':'ValueError','failure_stage':'storage path identity after numerical verification','outer_shell_exit_zero_reported':True},
     'author_interpretation':'保存验证入口的相对/绝对路径不一致，不能据此否定已经完成的clip数值检查，也不能把外层0当Python成功。',
     'next_discriminating_check':'先用绝对路径核同一份原字节；读回入口另修，不重跑训练制造新结果。',
     'not_proved':['PPO mathematics failed','the original report is invalid','a model training result improved']},
    {'id':'fixture_identity_blind','origin':'archived_project_observation','evidence':[ident(dpo,'entire two-field regression report'),ident(dpo_note,'memory-fixture identity failure and repair paragraphs'),ident(old_code,'identity function'),ident(fixed_code,'identity function')],
     'observed':json.loads(raw(dpo)),
     'author_interpretation':'原身份绑定磁盘fixture和部分字段，漏掉传入内存fixture的完整身份；身份相同不等于标签没有改变。',
     'next_discriminating_check':'让只改一个标签的副本进入身份函数，要求身份不同，并检查保存身份不会随外部字典继续变动。',
     'not_proved':['a changed-label training run occurred','DPO has no benefit','adding a hash proves data are scientifically appropriate']},
    {'id':'zero_increment_control','origin':'archived_real_cpu_linear_observation_with_authored_wrong_references','evidence':[ident(source,'four specified sensitivity-control pointers')],
     'observed':observations,
     'author_interpretation':'零B使增量消失，两种故意错误参考仍通过；非零B区分了它们。这说明零增量检查辨别力不足，不是上游源码被改坏。',
     'next_discriminating_check':'先确认输入确实触发待检分支，再决定是否需要扩大运行；旧非零检查已经完成，不要求重跑。',
     'not_proved':['upstream implementation is incorrect','all LoRA inputs were verified','model training quality improved']}
]
target=ROOT/'labs/119-failure-evidence/archived-cases-v1.json';assert not target.exists()
target.write_text(json.dumps({'schema':'failure-evidence-archived-cases-v1','scope':'selected prior records with explicit author interpretation; no rerun or automated scientific verdict','cases':cases},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
all_sources={x['path']:x for case in cases for x in case['evidence']}
(OUT/'archive-source-bindings.json').write_text(json.dumps(list(all_sources.values()),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Retain only the documentation adopted by the new numerical helper.
url='https://docs.python.org/3.13/library/statistics.html'
request=urllib.request.Request(url,headers={'User-Agent':'LLM-from-zero educational source archive'})
with urllib.request.urlopen(request,timeout=45) as response:doc=response.read()
p=ROOT/'.references/research-methods/failure-evidence-v1/python-statistics.html';assert not p.exists();p.write_bytes(doc)
adopted={'documentation':{'url':url,**ident(p.relative_to(ROOT).as_posix(),'NormalDist constructor and cdf/inv_cdf definitions only')},
    'pdf_manifest':'research/manifests/failure-evidence-sources-v1.json','reading_text':[],'reused_pineau':[]}
for page in [2,3,4,6,7]:
    p=f'.references/research-methods/failure-evidence-v1/page-{page:02d}-reading.txt'
    adopted['reading_text'].append(ident(p,'whole physical page text; article remains partial'))
for page in [7,10]:
    p=f'.references/research-methods/pineau-2021/page-{page:02d}.txt'
    adopted['reused_pineau'].append(ident(p,'whole page text reread; no new full-paper credit'))
(ROOT/'research/manifests/failure-evidence-adopted-v1.json').write_text(json.dumps(adopted,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'archived_cases':len(cases),'original_sources':len(all_sources),'sensitivity_observations':len(observations),'old_experiments_rerun':False}))
