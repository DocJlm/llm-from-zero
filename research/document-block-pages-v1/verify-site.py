"""Exercise the served production site and compare rendered geometry to Lab168 files."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import build_opener, ProxyHandler
from package import HERE, LAB, PUBLIC, ROOT, verify

CLI = sys.argv[1]
DIST = Path(sys.argv[2]).resolve()
SCRATCH = ROOT / '.references/document-block-pages-v1'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    result = subprocess.run(['node', CLI, '-s=ocrpages', 'run-code', code], cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = result.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label + '.log')).write_bytes(text.encode())
    if result.returncode or '### Error' in text or '### Result\n' not in text:
        raise RuntimeError(text[:2400])
    output, _ = json.JSONDecoder().raw_decode(text.split('### Result\n', 1)[1].lstrip())
    (HERE / (label + '.json')).write_bytes((json.dumps(output, indent=2, ensure_ascii=False) + '\n').encode())
    return output


options = dict(pages=['models/mistral-ocr', 'papers/mistral-ocr', 'labs/document-blocks'],
               widget='.document-blocks', clipping='.document-blocks,.controls,.board,.case-label',
               firstCourse='course/16-multimodal/image-resolution-and-documents',
               downloadLabel='下载预约牌 CPU 实验包', scratch='.references/document-block-pages-v1',
               terms=['Mistral OCR 怎样把文字指回原页', '胜率的分母是什么', '预约牌实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => (' + protocol + ')(page,' + json.dumps(options) + ')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['bookmarks']) == len(web['searches']) == 3 and web['download'] == PUBLIC.name

controls = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
annotations = json.loads((LAB / 'pages/annotations.json').read_bytes())
observations = json.loads((LAB / 'windows-observations.json').read_bytes())
scores = json.loads((LAB / 'windows-score.json').read_bytes())
names = dict(header='页眉', title='大厅名', day='星期', time='独立时间', table='开放时间表')
metrics = dict(coverage='覆盖', text='文字', role='类型', location='位置', table='表格结构', order='阅读顺序')
for image, page, obs in zip(controls['images'], annotations, observations['pages'], strict=True):
    assert [image['width'], image['height']] == page['dimensions'] and image['sha256'] == obs['image_sha256']
assert {(s['index'], s['key'], s['show']) for s in controls['samples']} == {
    (index, key, toggle) for index in (0, 1) for key in names for toggle in (True, False)}
assert len(controls['samples']) == 20
for sample in controls['samples']:
    i, key = sample['index'], sample['key']
    block = next(b for b in annotations[i]['blocks'] if b['key'] == key)
    assert sample['region'] == block['box'], sample
    words = [w['box'] for line in observations['pages'][i]['lines'] for w in line['words']]
    assert sample['words'] == (words if sample['show'] else [])
    score = next(b for b in scores['pages'][i]['blocks'] if b['key'] == key)
    expected = ('识别为 ' + score['observed'] + '，与参考文字相符。') if score['observed'] else '没有收到词框。'
    assert sample['transcription'] == names[key] + '印有 ' + score['reference'] + '。该区域' + expected
for sample, ref in zip(controls['cases'], json.loads((LAB / 'reference.json').read_bytes()), strict=True):
    assert sample['name'] == ref['case']
    errors = [metrics[k] + '有差异：' + '、'.join(ids) for k, ids in ref['errors'].items() if ids]
    assert sample['errors'] == errors
    expected = [f"提交 {ref['present']} / {ref['expected']} 块，{ref['missing_confidence']} 块缺少分数。"]
    if not errors:
        expected.append('六项结构和文字检查均通过。')
    assert sample['summary'] == expected
relative = PUBLIC.relative_to(ROOT / 'docs/public')
client = build_opener(ProxyHandler({}))
with client.open('http://127.0.0.1:4267/llm-from-zero/' + relative.as_posix(), timeout=15) as response:
    assert response.read() == (SCRATCH / 'browser.zip').read_bytes() == PUBLIC.read_bytes() == (DIST / relative).read_bytes()
replay = verify(SCRATCH / 'browser.zip')
assert replay['sha256'] == json.loads((HERE / 'reader.json').read_bytes())['sha256']
visual = HERE / 'visual'
visual.mkdir(exist_ok=True)
shots = {}
for path in web['screenshots']:
    dest = visual / Path(path).name
    shutil.copyfile(ROOT / path, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, bookmarks=3, links=6, searches=3, exercises=9,
              image_region_toggle_states=len(controls['samples']), structure_cases=len(controls['cases']),
              original_images=len(controls['images']), screenshots=shots, downloaded_archive=replay)
(HERE / 'acceptance.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
print(result)
