"""Record the bounded 1710 authoring batch and preserve all historical bytes."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/research-reporting-intake-v1'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


assert not (OUT/'maintenance-invariants.json').exists(), 'already finalized'
head = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
assert head == '351a23d41921026112f3161ebc44a020214489d8'
checks = json.loads((ROOT/'research/research-reporting-check-v1/report.json').read_text('utf-8'))
static = json.loads((ROOT/'research/research-reporting-draft-static-v1/report.json').read_text('utf-8'))
assert checks['passed'] and static['passed'] and checks['model_calls']==0
for row in static['reports']:
    assert sha((ROOT/row['file']).read_bytes()) == row['sha256']
primary = ROOT/'research/manifests/research-reporting-primary-v1.json'
(OUT/'primary-manifest-before-reading.json').write_bytes(primary.read_bytes())
manifest = json.loads(primary.read_text('utf-8'))
for row in manifest['files']:
    data = (ROOT/row['path']).read_bytes()
    assert sha(data) == row['sha256'] and len(data) == row['bytes']
manifest['reading_note'] = 'research/reading/research-reporting-intake-v1.md'
manifest['actual_reading'] = [
    {'source':'model-cards-v2.pdf','physical_pages':[3,4,5,6],'sections':'4.1-4.9 and Figure1','page_count':10,'full_read':False,'visually_viewed_pages':[3]},
    {'source':'datasheets-v8.pdf','physical_pages':list(range(2,11)),'sections':'1.1, 2, 3.1-3.7; not appendix','page_count':18,'full_read':False,'visually_viewed_pages':[9]},
    {'source':'neurips-checklist.html','sections':'introduction, items1-8 and12-13 adopted; other returned sections not adopted for compliance','full_read':False}
]
manifest['local_derivatives'] = []
for path in sorted((ROOT/'.references/research-reporting-primary-v1').iterdir()):
    if path.suffix in {'.txt','.png'}:
        data = path.read_bytes()
        manifest['local_derivatives'].append({'path':path.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':sha(data),
                                             'committed':False,'default_encoding_failure_preserved':path.suffix=='.txt' and '-utf8' not in path.stem})
manifest['extraction_note'] = 'Default text decoding failed; preserved original text, extracted new files with actual Git pdftotext -enc UTF-8 -layout. Two native page PNGs viewed separately.'
write(primary, manifest)

selected = {'formulating-research-questions.md':[3,4],'reading-research-evidence.md':[7],
            'reproducing-a-specific-claim.md':[6],'designing-controlled-comparisons.md':[6],
            'learning-from-failed-experiments.md':[6],'linking-results-runs-and-resources.md':[5],
            'small-language-model-project.md':[6],'capability-improvement-project.md':[6],
            'assistant-research-project.md':[8]}
write(OUT/'part17-reading-scope.json', {'scope':'metadata/headings and specified body sections actually read; not full part review',
      'files':[{'path':'docs/zh-cn/course/17-independent-research/'+name,'sha256':sha((ROOT/'docs/zh-cn/course/17-independent-research'/name).read_bytes()),
                'body_sections_read':nums,'full_body_reread':False} for name,nums in selected.items()]})

paths = [ROOT/'HANDOFF.md',ROOT/'research/curriculum-independent-research.md',ROOT/'research/implementation-log.md']
before = {p:p.read_bytes() for p in paths}
for p in paths:
    assert before[p] == (OUT/('before-'+p.name)).read_bytes(), 'maintenance changed since intake'
marker = '下方保留历史迁移记录。'.encode()
history = before[paths[0]].split(marker,1)[1]
assert len(history)==12558 and sha(history)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
handoff = '''

> **最新续作定位（1710研究报告制作稿与Lab124）**：2026-10-21，Goal active，父351a23d。八节六答案制作稿在research/research-reporting-intake-v1/candidate-first-draft.md；Lab124完整报告示例、数据/模型/系统说明、13句辨错题/作者讲评和固定来源数值检查已落盘。见reading/research-reporting-intake-v1.md及research-reporting-intake-acceptance-v1.json。尚未正式接站，仍264内容+7导航。
>
> **实际证据**：9份前序原字节510939B与当前原件/父Git逐一相同；48逐题记录集合复算6行覆盖，已存1120尝试/35组NLL/保持四格复核。1初始+7仓库外CLI，数值10相符/2不符/1未查，全部语义未评；拒绝覆盖/篡源/NaN/重复键，区分bool1与null0，中文夸大机械不可见符合教学目的。临时目录清理。5份新Markdown/KaTeX/本地链接/先修ID静态通过，稿6公式；无build/browser验收。
>
> **阅读与整编边界**：Model Cards v2物理页3–6§4、Datasheets v8页2–10§1.1/2/3、NeurIPS导言及1–8/12–13指定条目已读；两页PDF原图实看。PDF/HTML/txt/PNG全在ignored.references，manifest记录SHA，均不计全文；默认编码失败与ACM403保留，未采用不可得徽章定义。三项目报告全读，9课程仅metadata/标题与指定段复读，范围见part17-reporting-synthesis-v1.md，不能称全编终审完成。
>
> **直接下一步**：1710正式课程/Lab124页、真实声明/证据对照互动、可迁移读者包与站点/仓库外/浏览器验收；随后第17编剩余全正文和跨编一致性总审，再家族/原文/Datawhale/全书事实许可与公开验收。正式首版前保持私有备份，不建公开半成品站。旧报告快照保原相对引用，Lab124九文件并非原三Lab完整复现包，正式包需明确取证边界和链接。
>
> **本批无新模型**：0模型/分词/处理器/ASR/训练/GPU，未重跑旧矩阵，未下载权重/安装依赖/启动代理/产生云费。作者讲评不是外部审阅；旧1503–1514授权不扩用。B音频沿用用户已听核，不重问。无preview/browser/待poll；Inter大chunk/TTS词窗等既有总审项保留。首LF/历史12558B与课程前置/日志append保持，持续私有同步。
>

'''.encode()
first, rest = before[paths[0]].split(b'\n',1)
paths[0].write_bytes(first+b'\n'+handoff+rest)
curriculum = '''

> **1710制作稿与有限检查**：2026-10-21，父351a23d。八节六答案稿、Lab124九份旧证据510939B/13句辨错/完整报告及数据模型系统说明完成；48行集合复算、1120已存分母/NLL/保持计数、8报告CLI（含7仓库外）与5Markdown/KaTeX静态通过。数值匹配不判语义，0新模型。Model Cards/Datasheets/NeurIPS指定范围实读，两PDF页实看；第17编9课只指定段复核，非全篇终审。见reading/research-reporting-intake-v1.md。正式仍264+7；直接1710正式页/互动/包/站点验收，再全编其余审查与总Goal，持续私有push。

'''.encode()
first, rest = before[paths[1]].split(b'\n',1)
paths[1].write_bytes(first+b'\n'+curriculum+rest)
log = '''

## 2026-10-21 — 1710研究报告八节制作稿、Lab124与指定段接续审查

父351a23d，Goal active。完整读三项目报告，Model Cards v2物理页3–6§4、Datasheets v8页2–10§1.1/2/3、NeurIPS导言与1–8/12–13采用范围；两页PNG单独实看。源manifest保存URL/状态/字节SHA，原PDF/HTML/提取文本/PNG在ignored.references。Git pdftotext默认编码读取失败、误猜bundled路径不存在、长返回截断均不计阅读成功；改实际Git工具-enc UTF-8后另文件读指定页。ACM两URL403不采用其徽章定义。未计论文或Datawhale全文。

Lab124九份原字节副本510939B从旧Lab121/122/123冻结，原路径/父Git/当前原件一致。新增13句作者辨错题、数值/类型/来源核查CLI、分离作者讲评、完成报告示例及三对象文档说明。1次原CLI产生10数值匹配/2不符/1未检查，语义全部not_evaluated。a162e8独立集合重算48逐题/6汇总，已存1120生成尝试计数与35组内容NLL/保持四格核回；仓库外7实际CLI验证覆盖拒绝、源损坏、NaN、重复JSON键、bool/1与null/0以及中文夸大不被机械理解，临时目录清理。没有重做1120模型生成或原评分。

1710制作稿八节/六完整题解在research/research-reporting-intake-v1/candidate-first-draft.md，涵盖主张/摘要/分母/方法/数据模型系统/失败局限/包/迁移。643dac同站Markdown/KaTeX静态5文件通过，稿6公式，local链接/先修relatedID一致；正式目录271（264+7）不变。9课metadata/标题及1701§3–4、1702§7、1703§6、1704§6、1705§6、1706§5、1707§6、1708§6、1709§8实际复读，part17-reporting-synthesis-v1明确未完成全编技术审查。

本批0模型/处理器/分词/ASR/训练/GPU/权重/依赖安装/代理/云费，未改旧原矩阵，无production build/browser/公开部署；B听核沿用不重问。下一步1710正式课Lab/互动/迁移包/有限站点仓库外浏览器验收，再第17编剩余正文互链与其余全目标。维护首LF/历史12558B固定SHA/课程前置/日志追加核回后私有commit/push，Goal active。
'''.encode()
paths[2].write_bytes(before[paths[2]]+log)
assert paths[0].read_bytes().split(marker,1)[1] == history
assert paths[1].read_bytes().endswith(before[paths[1]].split(b'\n',1)[1])
assert paths[2].read_bytes().startswith(before[paths[2]])
write(OUT/'maintenance-invariants.json', {'history_bytes':len(history),'history_sha256':sha(history),
     'first_LF_prepend':True,'curriculum_prepend':True,'log_append':True,
     'before':[{'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':sha(b)} for p,b in before.items()]})

write(ROOT/'research/research-reporting-intake-acceptance-v1.json', {
    'schema':'research-reporting-intake-acceptance-v1','parent':head,'goal_status':'active',
    'accepted_scope':'1710 draft and Lab124 bounded reporting exercise, not formal site or full part acceptance',
    'source_files':9,'source_bytes':510939,'chapter_sections':8,'full_answers':6,
    'mechanical_claims':{'total':13,'matched':10,'mismatch':2,'not_checked':1,'semantic':'not_evaluated'},
    'independent_stored_aggregation':{'policy_rows':48,'metric_rows':6,'attempts':1120,'nll_groups':35},
    'actual_report_cli_processes':8,'outside_repository_cli_processes':7,'new_model_calls':0,
    'markdown_static':static,'primary_reading':'research/reading/research-reporting-intake-v1.md',
    'part17_review':'specified sections only; research/part17-reporting-synthesis-v1.md',
    'formal_content':264,'formal_navigation':7,'production_build':False,'browser_review':False,
    'public_release':False,'next':'formal1710/Lab124, interaction, reader package, site checks; remaining part17/full-goal work'})
changed = subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode().split('\0')
fresh = subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
files = sorted(set(filter(None, changed+fresh)))
allowed_files = {'HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md',
   'research/prepare-research-reporting-v1.py','research/check-research-reporting-v1.py','research/check-research-reporting-draft-v1.mjs',
   'research/finalize-research-reporting-intake-v1.py','research/manifests/research-reporting-primary-v1.json',
   'research/reading/research-reporting-intake-v1.md','research/part17-reporting-synthesis-v1.md'}
assert all(p in allowed_files or p.startswith(('labs/124-research-reporting/','research/research-reporting-')) for p in files), 'unexpected modified file'
write(ROOT/'research/research-reporting-intake-index-v1.json', {'scope':'batch files before index creation; index intentionally excludes itself',
    'files':[{'path':p,'bytes':len((ROOT/p).read_bytes()),'sha256':sha((ROOT/p).read_bytes())} for p in files]})
print(json.dumps({'batch_files_without_index':len(files),'history_bytes':len(history),'goal':'active','formal_pages':271}))
