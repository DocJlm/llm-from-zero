"""Insert seven authored Vue examples without rewriting the reviewed prose."""
from pathlib import Path
import hashlib
import json
import re

root = Path(__file__).resolve().parents[1]
candidate = root / 'research/reading/multimodal-video-course-candidate.md'
before = candidate.read_bytes()
assert hashlib.sha256(before).hexdigest() == 'a6450ac81b1531f243fe8f45d3d21cdfbbc4b7929caac8e96a38f05da4c530de'
text = before.decode('utf-8')
placements = [('3.7', 'sampling'), ('4.4', 'alignment'), ('5.28', 'layout'),
              ('6.2', 'budget'), ('7.5', 'denominator'), ('7.10', 'metrics'), ('8.9', 'training')]
insertions = []
for section, mode in placements:
    start = re.search(r'^### ' + re.escape(section) + r' ', text, re.M).start()
    next_heading = re.search(r'^#{2,3} ', text[start + 4:], re.M)
    end = start + 4 + next_heading.start()
    ending = '\r\n' if '\r\n' in text[start:end] else '\n'
    insertions.append((end, f'<VideoTimeLab mode="{mode}" />{ending}{ending}'))
for end, insertion in sorted(insertions, reverse=True):
    text = text[:end] + insertion + text[end:]
stripped = re.sub(r'<VideoTimeLab mode="[a-z]+" />\r?\n\r?\n', '', text)
assert stripped.encode('utf-8') == before
candidate.write_bytes(text.encode('utf-8'))

theme = root / 'docs/.vitepress/theme/index.js'
t = theme.read_bytes()
eol = b'\r\n' if b'\r\n' in t else b'\n'
a = b"import SpeechGenerationLab from './components/SpeechGenerationLab.vue'"
b = b"    app.component('SpeechGenerationLab', SpeechGenerationLab)"
assert t.count(a) == t.count(b) == 1 and b'VideoTimeLab' not in t
t = t.replace(a, a + eol + b"import VideoTimeLab from './components/VideoTimeLab.vue'")
t = t.replace(b, b + eol + b"    app.component('VideoTimeLab', VideoTimeLab)")
theme.write_bytes(t)

files = [candidate, theme] + [root / p for p in [
    'docs/.vitepress/theme/components/VideoTimeLab.vue', 'docs/.vitepress/theme/utils/video-time.mjs',
    'docs/.vitepress/theme/data/video-time-examples.json', 'tests/video-time.test.mjs',
    'scripts/build-video-time-examples.py', 'research/video-interaction-source-v1.json']]
receipt = {'scope': 'Pre-browser: seven Vue placements, identical reviewed prose, finite JavaScript arithmetic only',
           'parent': 'cd3d19723523de7d353f7daa96fa45ea6d9cfea4', 'placements_after': dict(placements),
           'reviewed_candidate_before_sha256': hashlib.sha256(before).hexdigest(),
           'reviewed_prose_unchanged_after_removing_components': True,
           'unit_tests': {'tool': '476204', 'passed': 41, 'total': 41, 'exit_code': 0, 'duration_ms': 130.467},
           'SFC': {'tool': 'b170bc', 'parse_errors': [], 'template_errors': [], 'script_bindings': 90},
           'files': [{'path': p.relative_to(root).as_posix(), 'bytes': len(p.read_bytes()),
                      'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
out = root / 'research/video-interaction-prebrowser-v1.json'
assert not out.exists()
out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'inserted': len(placements), 'candidate_bytes': len(candidate.read_bytes()), 'receipt': str(out)}, ensure_ascii=False))
