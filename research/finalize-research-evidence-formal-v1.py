from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/research-evidence-formal-acceptance-v1.json'
assert not DEST.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='d97355e97007c53249ac9c3a9ad7605f24b85ad7'
static=obj('research/research-evidence-formal-static-v2.json')
assert static['passed'] and static['site_content']==250
for item in static['checked']+[static['candidate']]:assert sha(raw(item['path']))==item['sha256']
build=obj('research/research-evidence-build-v2/report.json');assert len(build)==1 and build[0]['exit_code']==0
assert b'# pass 181' in raw('research/research-evidence-build-v1/tests.stdout')
for item in obj('research/research-evidence-build-v2/inputs.json'):assert sha(raw(item['path']))==item['sha256']
reports=['init','widgets','reading','search','navigation','downloads','surface','finish-v2']
for name in reports:assert obj(f'output/playwright/research1702-formal/{name}.json')['passed']
assert obj('output/playwright/research1702-formal/finish.json')['passed'] is False
assert obj('research/research-evidence-package-v1/validation.json')['passed']
assets=obj('research/research-evidence-formal-v1/downloads.json')
for item in assets:assert sha(raw('docs/public'+item['site']))==item['sha256']
review=obj('labs/114-multimodal-evidence/material-b-v1/material-review-v2.json')
assert review['user_reply_verbatim']=='已完整试听，与脚本一致且清楚' and review['assistant_listened'] is False
for item in review['files']+[review['scripts'],review['previous_review']]:assert sha(raw(item['path']))==item['sha256']
shots=sorted((ROOT/'output/playwright/research1702-formal').glob('*.png'));assert len(shots)==15
for path in ['docs/.vitepress/theme/components/ResearchEvidenceLab.vue','docs/.vitepress/theme/utils/research-evidence.mjs','docs/.vitepress/theme/data/research-evidence-examples.json','tests/research-evidence.test.mjs']:
    out=ROOT/'research/research-evidence-formal-v1/final-source'/Path(path).name
    out.parent.mkdir(exist_ok=True)
    with out.open('xb') as f:f.write(raw(path))
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
prefix='''> **最新续作定位（1702与Lab116正式接入；两段音频听核已收到）**：2026-10-20，Goal active，父d97355e9。1702正式25981B/SHA c4359abf268eedb47eab68c4701108971be8c39569a71a324c56abc90f0742bf，八节34正文小节/37公式7显示/六题三来源/两互动；Lab116七节和原创11成员ZIP已接入。正式目录250内容+7导航，1701/1004关联及目录同步。正文除互动/related/状态保持上轮审读稿；2ce31d严格静态v2通过。
>
> **真实检查**：7372bf四状态Python纯函数对照、e4e66f九Node检查，全站181测试通过。8ba3f8仓库外新目录一次隔离CLI与11包成员字节通过。d2343d生产build-v2成功约440秒，保留大chunk提示。浏览器e0c50e/29f029/d92df8/5b26e8/d61102/13520e/d29e01/c265dd/483815核公式/答案/两互动、阅读状态、搜索锚点、导航/目录、390与320暗色、键盘/长内容滚动和四下载，15截图实际查看，最终0错误/警告/失败请求/坏响应。
>
> **原失败不抹去**：build-v1把公开md模板当页面而死链；冻结原页/资产，单独入口改txt，ZIP内md不变，再构建通过。准备复查的内联PowerShell引号解析失败改用保存脚本。finish首次校验文本假设LF失败；源和下载实际三个CRLF，按270B/SHA逐字节核通过，无产品改写。详见research/reading/research-evidence-formal-v1.md及formal-acceptance-v1.json。
>
> **音频状态已更新**：用户回复原问题“已完整试听，与脚本一致且清楚”。dc59d2绑定原两WAV与脚本SHA，新material-review-v2/questions-reference-v2保留用户身份；旧v1/原件/历史pending不改。B05整段参考可用，B06整段更正内容已核；首秒短窗与词时间没有新对齐证据。完整两段听核已关闭，不再写pending_user_reply或重复问。TTS公开再分发审计仍待，不将听核当模型成绩或公开许可。
>
> **直接继续1703**：按research/curriculum-independent-research.md选择复现目标、环境/数据/实现差异和必要证据。1702正式化/旧Lab矩阵不再列为待首次做；1703—1710/三项目、家族、原文正式带读、Datawhale逐篇、全书验收和完整公开范围不缩。无新代理、上游通读、模型/权重/GPU/云费用/公开站。
>
> **运行与同步**：f2ef7e关专用浏览器，预览58665经Ctrl+C和y在c5677f退出，bf38c8核4191关；两构建及检查命令终止，无本批待poll。上一轮本轮progress，持续私有同步。HANDOFF首LF前缀/历史12558B固定，课程前缀、日志追加；旧1607文件不改。
>

'''
def prepend(p,s):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md',prefix)
prepend('research/curriculum-independent-research.md','''> **1702正式接入进展**：2026-10-20，父d97355e9。1702八节/六题/两互动及Lab116七节与原创下载包已接入，181测试、生产build-v2与本批浏览器检查通过，正式250+7。直接继续1703，有限验收见reading/research-evidence-formal-v1.md。B两段完整听核已获用户确认，旧pending仅为历史；首秒/词时间与TTS公开再分发仍分别核查。其余单元和全书范围不变。

''')
prepend('research/curriculum-multimodal.md','''> **B完整音频听核状态更新**：2026-10-20，用户确认两段均完整试听、与脚本一致且清楚；新material-review-v2/questions-reference-v2绑定原WAV和脚本身份，见reading/evidence-assistant-audio-user-review-v1.md。下方pending为历史，完整两段听核不再待回复、不重复问。短窗/词时间和TTS公开再分发审计未由此通过；第17编已正式到1702，整书仍制作中。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
log='''\n## 2026-10-20 — 1702/Lab116正式化与B音频用户听核\n\n父d97355e9，上一轮progress、本轮progress。fce4f7核干净工作树与原HEAD，续作1702。dc59d2绑定用户原问题的完整试听确认与两原WAV/脚本SHA，新增material-review-v2/questions-reference-v2；B05整段参考开放、B06整段更正已核，首秒和词时间不冒充通过。两README更新，旧原件/生成/格式/v1与历史pending不改；TTS再分发仍待。见audio-user-review-v1.md，不重复原完整听核问题。\n\n7372bf四状态既有Python纯函数对照，新增两模式ResearchEvidenceLab和九Node检查e4e66f；全站181测试成功。decc91接正式1702/Lab116与11成员16120B ZIP，8ba3f8仓库外新目录一次隔离CLI报告与原值一致。正式25981B/c4359abf、八节34小节37公式7显示六题三来源，正文仅加互动/related并去制作状态；Lab七节102ac6完整读回。正式目录250+7，旧1701/1004各仅加related。无模型实验或新上游通读信用。\n\nea5b7a保留首次build-v1死链：公开md模板被当页面路由；ad2132冻原页/清单/模板后单独入口改txt，ZIP不动。一次内联PowerShell引号解析失败没有执行生成动作，14a0cd改用保存脚本。2ce31d静态v2通过，d2343d build-v2成功439.60秒，原大chunk提示保留，未禁用死链检查；无需重跑未改181测试。\n\n专用浏览器e0c50e/29f029/d92df8/5b26e8/d61102/13520e/d29e01依次核SSR/公式/答案、六交互选择状态/独立复位/键盘、收藏与6000重开书签/阅读设置/1701往返、标题正文锚点/目录、Lab命令和手机菜单、三实际资产SHA、390px和320暗色/公式JSON滚动，对比度9.80/10.26。c265dd表格键盘右端通过，随后checksum文本LF假设失败；549234核源三个CRLF，483815按270B/SHA逐字节通过，最终0/0/0/0。15截图逐张实看，范围见formal-v1.md。f2ef7e关闭浏览器；预览58665 Ctrl+C后y确认，c5677f退出，4191已关，无本批待poll。\n\n直接1703复现目标及条件，不重做1702或旧矩阵。17编其余/三综合项目/家族/原文/Datawhale/全书验收与完整公开均未缩；无依赖安装/新代理/模型权重/GPU/云费用/公开站。Goal active，持续私有commit/push；历史12558B保持，课程前缀与日志追加，旧1607不改。\n'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={'parent':parent,'scope':'formal1702/Lab116 and bounded site checks; original two-clip human feedback received; not whole-book acceptance',
 'previous_turn':'progress','current_turn':'progress','goal_status':'active','formal':static['checked'],'candidate':static['candidate'],
 'tests':181,'build':'research/research-evidence-build-v2/report.json','build_warning':'large chunks retained',
 'browser_reports':[f'output/playwright/research1702-formal/{name}.json' for name in reports],
 'retained_failures':['research/research-evidence-build-v1/report.json','output/playwright/research1702-formal/finish.json'],
 'screenshots_viewed':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())} for p in shots],
 'package_validation':'research/research-evidence-package-v1/validation.json','auditory_review':'labs/114-multimodal-evidence/material-b-v1/material-review-v2.json',
 'actual_model_execution':False,'new_primary_reading':False,'formal_content':250,'navigation':7,
 'runtime':{'browser_closed':True,'preview_4191_closed':True,'preview_session_58665_terminal':True,'pending_handles':[]},
 'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
 'pending':['1703 and all remaining approved book scope','B short-window/word alignment if adopted','TTS redistribution final audit'],
 'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'formal_content':250,'tests':181,'screenshots_viewed':len(shots),'goal':'active'}))
