"""Record this bounded writing/reading batch without marking the book complete."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / 'research/research-evidence-intake-acceptance-v1.json'
assert not RECEIPT.exists()

def raw(path):
    return (ROOT / path).read_bytes()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_json(path):
    return json.loads(raw(path))

parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
assert parent == 'd79b9b8e99c8edec154f0431164afcf0c1c5fada'
candidate = read_json('research/research-evidence-candidate-static-v2.json')
assert candidate['passed'] and sha(raw(candidate['file'])) == candidate['sha256']
assert candidate['headings'] == [1, 8, 34] and candidate['math'] == 37
assert not (ROOT / 'docs/zh-cn/course/17-independent-research/reading-research-evidence.md').exists()
first = read_json('research/research-evidence-candidate-static-v1.json')
assert sha(raw('research/research-evidence-intake-v1/candidate-first-draft.md')) == first['sha256']

run = read_json('labs/116-evidence-reading/results/reference-v1/validation.json')
assert run['passed'] and not run['actual_model_execution']
assert run['report']['actual_model_results'] is None
for item in run['sources']:
    assert sha(raw(item['path'])) == item['sha256']
    assert raw(item['path']) == raw('labs/116-evidence-reading/results/reference-v1/' + Path(item['path']).name)
assert raw('labs/116-evidence-reading/numeric-inputs-v1.json') == raw('labs/116-evidence-reading/results/reference-v1/arithmetic/input.json')
assert raw('labs/116-evidence-reading/check_arithmetic_v1.py') == raw('labs/116-evidence-reading/results/reference-v1/arithmetic/check_arithmetic_v1.py')
manifest = read_json('research/manifests/research-evidence-sources-v1.json')
for source in manifest['sources']:
    item = source['file']
    assert len(raw(item['path'])) == item['bytes'] and sha(raw(item['path'])) == item['sha256']
    for page in source.get('pages', []):
        for key in ['text', 'image']:
            item = page[key]
            assert len(raw(item['path'])) == item['bytes'] and sha(raw(item['path'])) == item['sha256']

worksheet = raw('labs/116-evidence-reading/my-reading-template.md').decode('utf-8')
assert worksheet.count('我的判断与理由：尚未判断') == 7
assert worksheet.count('我实际读到的位置和范围：未读') == 7
marker = '下方保留历史迁移记录。'.encode()
tail = raw('HANDOFF.md').split(marker, 1)[1]
assert len(tail) == 12558 and sha(tail) == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

prefix = '''> **最新续作定位（1702完整候选、Lab116与采用来源复核）**：2026-10-19，Goal active，父d79b9b8e。1702“从一句结论找到它真正的依据”八节34小节、六完整答案、37公式7显示、三来源；首稿与作者修改分开保存。eb24b3/b1fb47/da203d完整作者复读，补正rank/Dropout合并条件、S=2来源与p=1特殊情形，d26b51读回修改段，232da3严格静态v2通过。现候选26129B/SHA70ca9723c082bae358daa8c6c2a6bb8b495bc1faebaf0b846730bf40d370c7fc；正式仍248内容+7导航。
>
> **来源范围**：LoRA v2第1/4/5/10/23/24页文字与六原图；固定layers.py L12—31、90—153；Pineau第12—13页文字与第12页图，共八PDF文字页/七图/两源码段。63d43d核原件身份，旧已读记录不覆盖，不新增整篇通读或Datawhale信用。重点保留脚注分母、基座需求、固定预算rank、论文/注释/语句区别与附录G局部印刷等式；不扩成模型结果或分析程序已错。
>
> **Lab116真实结果**：daa8d8六算术检查、一次CLI与一次已有目录拒绝，共三命令；da203d核原输出，旧结果不变。吞吐106/325、逆吞吐时间106/431，选定表点差0与2/5个百分点，p=2两反例；无模型运行/新测速度或统计推断。七句人工待核目标、未填模板、参考判断、数字与源副本保留。详见research/reading/research-evidence-intake-v1.md与research-evidence-intake-acceptance-v1.json。
>
> **直接下一步**：1702制作两项针对性交互（速度分母、定义反例），接入正式课程/Lab116页及原创下载包、1701往返与导航，再生产站公式/答案/搜索/阅读状态/手机/实际下载验收。不能把静态候选检查当正式站验收；随后1703复现目标，不重做旧模型矩阵。1703—1710/三综合项目、家族、原文正式带读、Datawhale逐篇及全书验收/完整公开范围保持。B原听核问题pending、不重复问，TTS公开再分发审计待。
>
> **运行与同步**：本轮无主站build/browser、模型/权重/GPU/依赖安装/新代理/云费用/公开站，无待poll。上一轮本轮progress，持续私有commit/push。HANDOFF按首个LF加前缀，历史后缀12558B保持；课程只加前缀、日志追加，旧1607文件不改。
>

'''

def prepend(path, text):
    before = raw(path)
    boundary = before.index(b'\n') + 1
    (ROOT / path).write_bytes(before[:boundary] + b'\n' + text.encode('utf-8') + before[boundary:])

prepend('HANDOFF.md', prefix)
prepend('research/curriculum-independent-research.md', '''> **1702候选进展**：2026-10-19，父d79b9b8e。已完成八节/六题候选、采用范围复核、全章作者复读与Lab116六项有限算术检查；正式仍248+7。按reading/research-evidence-intake-v1.md接两互动、正式页/下载和站点检查，再1703。以下方案继续有效，其余单元未因本批而完成；家族/原文/Datawhale与全书验收公开范围不缩。

''')
assert raw('HANDOFF.md').split(marker, 1)[1] == tail

log = '''
## 2026-10-19 — 1702文献证据候选、采用范围复核与Lab116

父d79b9b8e，上一轮progress、本轮progress。1701已正式化，不重做旧矩阵。本轮按第17编既定范围写1702，从具体资源句沿正文/脚注/表格/附录/固定代码追证据；不以下载、摘要或记录条数代替原文阅读。6bd6aa/49c535/51c3fb实读LoRA选六页与两段代码、Pineau两页文字，七页原图实际查看；turn905复核版本入口，63d43d核原文件与采用页身份。旧Datawhale仅四条阅读记录定点回看，无新上游教程阅读信用。

a81a37首稿静态通过25741B，八节34小节36公式7显示六题三来源；eb24b3/b1fb47/da203d三段完整复读。c50517保留首稿和README，补rank、无随机Dropout的合并/舍入条件、相同基S=2、p=1恒相同与图上关联措辞；d26b51读回，232da3静态v2通过26129B/SHA70ca9723c082bae358daa8c6c2a6bb8b495bc1faebaf0b846730bf40d370c7fc，37公式7显示。无新独立代理审查，旧1503—1514授权不扩用。

Lab116七句为作者改写的阅读目标，非上游逐字引文。参考判断人工编写，未填模板保留未读/未判；4954ce由原任务生成七记录表。程序只计算作者报告数字的转录与本书构造的二维反例；daa8d8在Python3.13.7六测试、一次CLI与一次已有目录拒绝通过，da203d读原输出和预期拒绝栈。比例106/325与106/431、表差0与2/5个百分点、相似度定义1/0与印刷1/2/−1/2均只为有限算术；不是模型测量、显著性检验或论文自动裁决，actual_model_results=null。源副本、原stdout/stderr、报告和SHA不覆盖。

下一步两个针对性交互、正式1702/Lab116/原创下载包与生产站检查，再1703复现目标。正式仍248+7，本轮无主站build/browser、模型/权重/GPU/依赖安装/代理/云费用/公开站，无待poll。B音频原问题pending不重复问、TTS再分发审计待；17编其余/三项目/家族/原文/Datawhale/整书公开范围不缩。HANDOFF首LF前缀/历史后缀固定、课程前缀、日志追加，继续私有commit/push。
'''
with (ROOT / 'research/implementation-log.md').open('ab') as stream:
    stream.write(log.encode('utf-8'))

files = set()
for argv in [['git', 'diff', '--name-only', '-z'], ['git', 'ls-files', '--others', '--exclude-standard', '-z']]:
    files.update(p for p in subprocess.check_output(argv, cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/', 'node_modules/', '.venv')) for p in files)
receipt = {
    'parent': parent, 'scope': '1702 candidate, selected primary rereading and finite Lab116; not formal-site or whole-book acceptance',
    'previous_turn': 'progress', 'current_turn': 'progress', 'goal_status': 'active',
    'candidate': candidate, 'first_candidate_static': 'research/research-evidence-candidate-static-v1.json',
    'source_manifest': 'research/manifests/research-evidence-sources-v1.json',
    'reading_notes': 'research/reading/research-evidence-primary-v1.md',
    'lab_validation': 'labs/116-evidence-reading/results/reference-v1/validation.json',
    'reread_pdf_text_pages': 8, 'viewed_pdf_pages': 7, 'code_ranges': [[12, 31], [90, 153]],
    'new_full_paper_credit': False, 'new_datawhale_credit': False, 'actual_model_execution': False,
    'formal_content': 248, 'navigation': 7, 'site_build': False, 'browser': False,
    'history_suffix_bytes': len(tail), 'history_suffix_sha256': sha(tail),
    'pending': ['two targeted interactions', 'formal1702 and Lab116 with real downloads and site validation', '1703 and all remaining approved book scope', 'B existing listening reply and TTS redistribution audit'],
    'files': [{'path': path, 'bytes': len(raw(path)), 'sha256': sha(raw(path))} for path in sorted(files)]
}
RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'files_before_receipt': len(files), 'candidate_bytes': candidate['bytes'], 'lab_tests': 6, 'formal_content': 248, 'goal_status': 'active'}))
