from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
def raw(path):return (ROOT/path).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(path):return json.loads(raw(path))
def new(path,data):
    with (ROOT/path).open('xb') as f:f.write(data.encode('utf-8') if isinstance(data,str) else data)
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='f48f7faf6db0d6de69a7f45f3ea2b923acd7a1ff'
static=obj('research/research-records-candidate-static-v2.json')
assert static['passed'] and static['formal_content']==256 and static['headings']==[1,8,34]
assert sha(raw(static['file']))==static['sha256']
current=obj('labs/120-research-records/results/reference-v2/report.json')
assert current['passed'] and current['tests']==10 and len(current['commands'])==5
assert [x['exit_code'] for x in current['commands']]==[0,0,0,1,1]
assert b'Ran 10 tests' in raw('labs/120-research-records/results/reference-v2/tests.stderr')
for item in obj('labs/120-research-records/results/reference-v2/before-execution-sources.json'):
    assert sha(raw(item['path']))==item['sha256']
for item in obj('labs/120-research-records/results/reference-v1/before-execution-sources.json'):
    rel=Path(item['path']).relative_to('labs/120-research-records')
    assert sha(raw('research/research-records-intake-v1/first-execution-sources/'+rel.as_posix()))==item['sha256']
for item in obj('research/research-records-intake-v1/archive-bindings.json'):
    assert sha(raw(item['original_project_path']))==item['sha256']
    assert raw(item['original_project_path'])==raw('labs/120-research-records/'+item['path'])
variants=obj('labs/120-research-records/results/explanatory-variants-v1/report.json')
assert variants['passed'] and variants['source_packet_unchanged']
assert [[o['accepted'] for o in c['outcomes']] for c in variants['integrity_cases']]==[[True,True],[False,False],[True,False]]
assert [x['summary']['per_device_class']['GPU-A']['known_device_seconds'] for x in variants['resource_states']]==[480,520]
regression=obj('research/research-records-intake-v1/before-after-regressions.json')['results']
assert not regression[0]['confirmed_end']['accepted'] and regression[1]['confirmed_end']['accepted']
assert regression[0]['overflow_number']['accepted'] and not regression[1]['overflow_number']['accepted']
assert regression[1]['source_sha256']==sha(raw('labs/120-research-records/record_packet_v1.py'))
acquired=obj('research/manifests/research-records-sources-v1.json')
adopted=[]
for item,ranges,observation in [
    (acquired[0],[[103,120],[131,134]],'Commands/environment/settings and per-run versus whole-research compute; selected items 4-6 and 8, not full checklist or all venue policy'),
    (acquired[1],[[23,28],[78,94]],'Objects, activities, responsibility and derivation in non-normative overview text; figure and downstream PROV standards not read')]:
    assert sha(raw(item['text']['path']))==item['text']['sha256']
    assert sha(raw(item['html']['path']))==item['html']['sha256']
    adopted.append({'source':item['name'],'url':item['url'],'html':item['html'],'text':item['text'],'read_line_ranges':ranges,'read_tool_chunk':'4a059f','status':'partial_selected_text_read','observation':observation})
new('research/manifests/research-records-adopted-v1.json',json.dumps({'adopted':adopted,'not_adopted':acquired[2],'full_reading_credit_added':False},ensure_ascii=False,indent=2)+'\n')
with (ROOT/'research/reading/research-records-primary-v1.md').open('ab') as f:
    f.write('''\n## 作者复读后的修正与保留结果

7cca7e、c16251、ea83b1按顺序完整读回候选正文、六答案及Lab README；这是作者复读，不是独立审阅。初稿35424B/SHA d2f3c9c501cd69c1e10c0325a96d821938c285182d45b125880f4d3bf542f6fe与静态v1保留。

发现README“补到C的释放时刻”练习与旧程序仅接受interrupted恢复父关系不一致；另核JSON解析发现1e999会成为inf。e7cb2a冻结首次九源后修正：允许failed或interrupted父关系并按实际已知结束/最后观察核顺序；parse_float拒绝非有限值。新增已知结束练习检查，原整数表不变。8d94b8实际执行冻结旧/新函数：旧版拒绝已知结束且接受inf，新版得到GPU-A520并拒绝非有限值；before-after-regressions.json保留，不把首次通过九检查说成已覆盖该缺口。

ef9ac8执行reference-v2十检查、一建包、一-I新目录读回、一次已有目录拒绝与一次故意改字节拒绝；首轮reference-v1不覆盖。当前八文件清单SHA ac85edb539ea796c1bcc3bc83635a6019a7ed46cd6397a1d6f86507be0c22cb9，包连同清单共九文件。d9d968另保存三包状态的六次真实校验结果：原包双通过，只改文件双拒绝，同时改清单则内部通过/旧锚点拒绝；另保存两作者资源情形480与520，非新硬件观察。原包与Lab119三原件保持。

修正后候选35448B/SHA 870298529bacddb02fae50130425662494a742c7f947412206af563ad142d813，八节34小节/35公式7显示/六答案三来源；静态v2通过，d9d968读回两处正文、README更正和代码前段，8d94b8读后段。正式仍256+7，下一轮再接互动、Lab页与下载/生产站验收。无旧模型重跑、新恢复、权重、GPU或费用。
'''.encode('utf-8'))
note=f'''# 1706候选与Lab120交接

2026-10-20，父{parent}，Goal active；上一轮progress，本轮progress。未将当前候选当正式页或整书验收。

## 完成范围

`research/reading/research-records-course-candidate.md`为完整候选，{static['bytes']}B，SHA `{static['sha256']}`。八节34小节、35公式（7显示）、六题完整答案、三来源。从一行结果找不到来历进入，讲对象/活动/责任、最终配置和未提交改动、研究/条件/尝试、恢复证据、按类型资源与未知下界、外部清单锚点和CPU至多GPU的研究边界。

7cca7e、c16251、ea83b1完成全章和Lab README作者复读，d9d968复读修改段；不是独立审阅。旧1215恢复、1311资源和1514交付/并集仅按列明段落排重，不声称重读三章全部。NeurIPS限定第4—6/8项、W3C2013非规范概览的摘要/Introduction文字实际读并绑定快照；ACM入口失败/403未采用，不绕过。没有新PDF整篇或Datawhale信用，见primary-v1与两manifest。

## Lab120实际执行

`labs/120-research-records/`包含三份逐字节Lab119复制件、记录规格、作者资源表、未填写的真实研究模板、标准库建包/验证器、十项检查与README。原件来自旧执行；本次不执行旧解释器、不训练或恢复模型。

reference-v1保留首次九检查/五命令与九文件包。复读发现已知结束C仍要保留恢复关系的练习会被拒绝，以及JSON1e999可变成inf；首次九源冻结于intake-v1/first-execution-sources，before-after-regressions.json保留旧/新定点执行。程序接受有依据的failed或interrupted父关系，并拒绝解析溢出，额外测试已知结束的520/250/10结果。

ef9ac8的reference-v2十检查及五命令全部按预期：tests/build/independent-reader为0，existing-refusal/tamper-refusal为1。原输出未改，当前源与执行前SHA一致；包八文件+manifest，清单SHA `{current['manifest_sha256_retained_before_tamper']}`。实际环境Python{current['python']}，独立复制目录以-I读取包内执行器，只校验字节，不执行归档程序。程序运行时间不当模型指标。

原作者表GPU-A已知下界480设备秒，GPU-B60，CPU-slot80；区间并集240、观察包络260、逐区间历时和350、未覆盖20。结束未知的C不补0，不根据C-next开始推断释放；计划单列，钱/能耗未知。另一作者假设补到C在170释放后，GPU-A520、并集250、未覆盖10，已观察行结束完整，但不是新测量或未来研究全部完成。

d9d968的explanatory-variants-v1保留原包、仅改文件、同时改清单三状态下的六校验输出，接受矩阵为[[true,true],[false,false],[true,false]]；另有已知结束输入/结果。内部一致性与独立预期值是两个条件，预期摘要本身并不自动可信，也不认证作者或科学结论。这个材料可直接供后续互动读取。

## 直接下一步

1. 保存记录互动：三包状态×内部/独立预期值，显示具体文件/清单身份、原错误及证明边界；读取已保存结果，不让浏览器执行未知脚本。
2. 作者资源互动：结束未知/作者补到170两情形，统一时间轴、按类型占用、并集/包络/历时、计划和未知边界；不称硬件实测，不把不同类别加成等效算力。
3. 正式1706（建议slug linking-results-runs-and-resources）、Lab120七节读者页、原创下载包、相关链接、目录与生产站/移动端/阅读/搜索/下载验收。候选正式前保持制作状态；首次草稿/旧结果保留。
4. 之后进入1707小语言模型完整综合项目，继续1708/1709/1710、模型家族、论文/博客带读、Datawhale真实逐篇、最终全书审校与完整公开。范围不缩。

本轮没有主站build/browser、依赖安装、新代理、权重/模型训练/真实恢复/GPU/云费用或公开部署。所有命令终止，无待poll。上一轮1705的8条Inter预加载提示仍留待全站性能审校；B两段完整音频已用户听核不重复问，短窗/词时间与TTS再分发另核。

维护：HANDOFF只在首LF后加最新前缀，历史12558B不改；课程只加前缀，implementation-log只追加；旧1607不改。持续私有commit/push，整书Goal保持active。
'''
new('research/reading/research-records-intake-v1.md',note)
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
def prepend(path,text):
    b=raw(path);i=b.index(b'\n')+1;(ROOT/path).write_bytes(b[:i]+b'\n'+text.encode('utf-8')+b[i:])
prepend('HANDOFF.md',f'''> **最新续作定位（1706完整候选与Lab120）**：2026-10-20，Goal active，父f48f7faf。1706“让结果、运行和资源重新对应”八节34小节/35公式7显示/六题三来源，完整作者复读后35448B/SHA {static['sha256']}，ef9ac8严格静态v2通过；初稿/静态v1保留。正式仍256内容+7导航，未挂候选占位页。
>
> **实际执行与修正**：Lab120只校验/复制三份旧Lab119原件及声明的依赖，资源表为作者假设。首次reference-v1九检查/五命令保留；发现已知结束恢复父关系和JSON溢出问题后冻结九源，8d94b8旧新函数实际回归，reference-v2十检查/五命令按预期通过。八文件+清单包，清单ac85edb539ea796c1bcc3bc83635a6019a7ed46cd6397a1d6f86507be0c22cb9，原输出不改，无旧模型重跑或真实恢复。
>
> **互动证据已齐**：explanatory-variants-v1存三包状态六校验[[真,真],[假,假],[真,假]]，以及作者未知结束/补到170两资源情形：GPU-A480下界→520，原并集240/包络260/历时350；类别不混算，钱/能耗未知。d9d968核结果与改段。NeurIPS第4—6/8项、W3C概览选段实际读；ACM403未取/未采用，无新全文或Datawhale信用。
>
> **直接下一步**：三包完整性/外部锚点互动、两作者时间/资源互动，正式1706/Lab120七节页/原创包/关联/目录与生产站验收，再1707完整小语言模型项目。见reading/research-records-intake-v1.md；不重跑旧模型或矩阵，1707—1710/三项目/家族/原文/Datawhale/全书最终验收与完整公开保持。
>
> **边界与运行**：本轮无主站build/browser、新依赖/代理/权重/训练/恢复/GPU/费用/公开站，所有命令终止无待poll。旧Inter预加载8条待全站性能审校；B完整两段已用户听核不重复问，短窗/词时间/TTS另核。上一轮本轮progress，持续私有同步；首LF前缀/历史12558B、课程前缀、日志追加，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md','''> **1706候选与Lab120进展**：2026-10-20，父f48f7faf。完整八节/六题候选已作者复读，35公式严格检查；Lab120三旧原件/活动身份与作者资源表，修正后十检查/五命令和独立副本读回通过。三包六完整性结果与两作者资源情形已保存，正式256+7。按reading/research-records-intake-v1.md接两互动/正式页/下载/站点验收，再1707；其余整书范围保持。

''')
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write('''\n## 2026-10-20 — 1706完整候选与Lab120记录包/资源算术

父f48f7faf，上一轮progress、本轮progress。5ff1b9核干净树/HEAD/最新断点；7deed1、3d9434定点读旧1215/1311/1514，宽搜索截断不当全读。9fb863保存NeurIPS及固定W3C2013HTML/规范文字，ACM403保留不采用，4a059f实际读限定行。无新全文/Datawhale信用。

505431执行首次Lab120九检查、建包、隔离副本读回、已有目录与改坏副本拒绝；三份旧Lab119原件仅复制，资源数明确作者假设。完整1706八节34小节/六答案三来源，7cca7e/c16251/ea83b1完整作者复读，初静态v1通过35公式7显示。复读发现已知结束C的恢复关系过严、1e999解析溢出，e7cb2a冻结九源与初稿；修正后ef9ac8十检查/五命令通过，reference-v1与v2分开保存，严格静态v2候选35448B/SHA870298529bacddb02fae50130425662494a742c7f947412206af563ad142d813。8d94b8实际旧新定点回归，保留拒绝/接受变化；d9d968复核改段与三包六校验、480/520两作者资源结果，原包和旧原件不改。

正式仍256+7。下一步三包身份/独立锚点与两资源时间互动、正式1706/Lab120七节/原创包/目录/生产站验收，再1707小模型完整项目。没有新主站build/browser、新依赖/代理/权重/模型训练/真实恢复/GPU/云费/公开站，全部命令终止无待poll；原Inter8条提示和B短窗/词时间/TTS再分发待整体审校，完整两段用户已听核不重复问。全书范围不缩，Goal active，持续私有commit/push。HANDOFF历史12558B、课程前缀、日志追加，旧1607不改。\n'''.encode('utf-8'))
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for path in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+path],cwd=ROOT)
    assert raw(path).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv','docs/')) and '1607' not in p for p in files)
receipt={'parent':parent,'previous_turn':'progress','current_turn':'progress','goal_status':'active','scope':'1706 full candidate and Lab120 finite execution; not formal site or whole-book acceptance',
    'candidate':static,'formal_content':256,'navigation':7,'tests_current':10,'commands_current':5,
    'runtime':{'pending_handles':[],'main_site_build':False,'browser':False,'model_execution':False,'real_recovery':False,'gpu':False},
    'reading':'research/reading/research-records-primary-v1.md','handoff':'research/reading/research-records-intake-v1.md',
    'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'next':['two retained-evidence interactions','formal1706/Lab120 and reader package/site QA','1707 onward and full remaining approved scope'],
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
new('research/research-records-intake-acceptance-v1.json',json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'files_before_receipt':len(files),'candidate_bytes':static['bytes'],'tests':10,'formal':256,'goal':'active'}))
