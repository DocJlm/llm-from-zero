"""Exercise the rendered readings, play all eight WAVs and verify the downloaded package."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import build_opener, ProxyHandler
from reader import HERE, LAB, PUBLIC, ROOT, verify

CLI = sys.argv[1]
DIST = Path(sys.argv[2]).resolve()
SCRATCH = ROOT / '.references/voxtral-understanding-v1'
SCRATCH.mkdir(parents=True, exist_ok=True)


def execute(label, code):
    run = subprocess.run(['node', CLI, '-s=voxtralpages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label + '.log')).write_bytes(log.encode())
    if run.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label + '.json')).write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode())
    return result


options = dict(pages=['models/voxtral', 'papers/voxtral', 'labs/chime-blocks'], widget='.chime-lab',
               clipping='.chime-lab,.chime-controls,.clip,.chime-result', scratch='.references/voxtral-understanding-v1',
               downloadLabel='下载提示音 CPU 实验包', firstCourse='course/16-multimodal/audio-inputs',
               secondCourse='course/16-multimodal/speech-recognition', labCourse='course/16-multimodal/audio-inputs',
               terms=['Voxtral 怎样听完一段录音', '哪几种语言算进了平均数', '提示音实验'])
code = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = execute('browser', 'async page => (' + code + ')(page,' + json.dumps(options) + ')')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['bookmarks']) == len(web['searches']) == 3 and web['download'] == 'chime-blocks.zip'
observed = execute('controls', (HERE / 'controls.js').read_text('utf8'))
ref = json.loads((LAB / 'reference.json').read_bytes())
recorded = json.loads((LAB / 'processor-results.json').read_bytes())['cases']
reader = json.loads((HERE / 'reader.json').read_bytes())
assert len(observed['rows']) == 16
for i, (layout, cpu) in enumerate(zip(ref, recorded, strict=True)):
    for mode, sample in zip(('chat', 'transcribe'), observed['rows'][i*2:i*2+2], strict=True):
        assert (sample['name'], sample['mode']) == (layout['case'], mode)
        assert sample['names'] == [d[:16] + '.wav' for d in cpu['wav_sha256']]
        title = '按原始波形核出的顺序：' + ' → '.join('低铃' if k == 'A' else '高铃' for k in layout['reference_order']) + '。'
        assert sample['results'][0] == title
        for j, (clip, caption) in enumerate(zip(layout['files'], sample['clips'], strict=True), 1):
            assert caption.strip() == f"附件 {j} · {clip['samples']} 个采样点 · 补齐后 {clip['chunks']} 块"
            play = observed['played'][sample['names'][j-1]]
            assert abs(play['duration'] - clip['samples']/16000) < .001
        requests = [cpu['chat']] if mode == 'chat' else cpu['transcription_per_file']
        for j, (item, txt) in enumerate(zip(requests, sample['results'][1:], strict=True), 1):
            chunks, bins, frames = item['shape']
            expected = (f"请求 {j} · {chunks} 个梅尔特征块，每块 {bins} 个频带、{frames} 帧。"
                        f"{item['audio_positions']} 个音频位置，加上 {len(item['non_audio_ids'])} 个其他标记，共 {item['input_length']} 个输入位置。")
            assert ''.join(txt.split()) == ''.join(expected.split()), (mode, txt)
assert set(observed['played']) == set(reader['wav'])
for name, digest in reader['wav'].items():
    assert observed['played'][name]['hash'] == digest == sha256((DIST / 'labs/chime-blocks' / name).read_bytes()).hexdigest()
source = PUBLIC / 'chime-blocks.zip'
client = build_opener(ProxyHandler({}))
with client.open('http://127.0.0.1:4267/llm-from-zero/labs/chime-blocks/chime-blocks.zip', timeout=15) as response:
    assert response.read() == source.read_bytes() == (DIST / 'labs/chime-blocks' / source.name).read_bytes()
assert verify(SCRATCH / 'browser.zip') == reader['zip_sha256']
visual = HERE / 'visual'
visual.mkdir(exist_ok=True)
shots = {}
for path in web['screenshots']:
    dst = visual / Path(path).name
    shutil.copyfile(ROOT / path, dst)
    shots[dst.name] = sha256(dst.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, links=6, exercises=9, bookmarks=3, searches=3, interactive_states=16,
              decoded_and_played_wavs=8, zip_sha256=reader['zip_sha256'], screenshots=shots)
(HERE / 'acceptance.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
print(result)
