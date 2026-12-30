"""Exercise 1609 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

from contextlib import contextmanager
from io import BytesIO
from zipfile import ZipFile
from part11_proof import git,sha

original=site.http.serve

@contextmanager
def serve(work,folder):
    data=site.read(Path(__file__).with_name(Path(__file__).name.replace('-site.py','-labs.json')))
    raw=git(data['pin'],data['archive']['path'])
    assert sha(raw)==data['archive']['sha256']
    with ZipFile(BytesIO(raw)) as z:
        for rel,expected in data['assets'].items():
            assert rel.startswith('docs/public/labs/') and rel.endswith(('.wav','/CREDITS.txt','/SOURCE-LICENSE.txt'))
            p=folder/rel.removeprefix('docs/public/')
            assert p.resolve().is_relative_to(folder.resolve()) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read('speech-clock/'+rel))
            assert site.digest(p)==expected
    with original(work,folder) as active:yield active


if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'serve',serve),patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1609],{1609:'word-edits'},[
            'docs/.vitepress/theme/utils/word-edits.mjs',
            'docs/.vitepress/theme/components/WordEdits.vue',
            'tests/word-edits.test.mjs',
            'docs/.vitepress/theme/data/transcript-units.json',
            'docs/.vitepress/theme/components/SpeechClockRun.vue',
            'docs/.vitepress/theme/data/catalog.json',
            'tests/speech-recognition.test.mjs',
            'docs/.vitepress/theme/components/SpeechRecognitionLab.vue',
            'docs/.vitepress/theme/utils/speech-recognition.mjs',
            'docs/.vitepress/theme/data/speech-recognition-examples.json',
            'research/first-edition-review/part16-audio-record/lesson.json',
            'research/first-edition-review/part16-speech-replay-20261230.py',
            'research/first-edition-review/part16-speech-replay-20261230-basic.json',
            'research/first-edition-review/part16-speech-replay-20261230-asr.json',
            'docs/.vitepress/theme/utils/signal-deltas.mjs',
            'docs/.vitepress/theme/components/SignalDeltas.vue',
            'tests/signal-deltas.test.mjs',
            'docs/.vitepress/theme/data/signal-deltas.json',
            'research/first-edition-review/part16i-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/zip-sizes.mjs',
        ],876,4)
