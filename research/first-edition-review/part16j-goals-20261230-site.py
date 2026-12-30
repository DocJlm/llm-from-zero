"""Exercise 1610 in isolation with the book renderer and pinned reader packages."""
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
            assert rel.startswith('docs/public/labs/') and rel.endswith('/CREDITS.txt')
            p=folder/rel.removeprefix('docs/public/')
            assert p.resolve().is_relative_to(folder.resolve()) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read('speech-generation/'+rel))
            assert site.digest(p)==expected
    with original(work,folder) as active:yield active


if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'serve',serve),patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1610],{1610:'pipe-window'},[
            'docs/.vitepress/theme/utils/pipe-window.mjs',
            'docs/.vitepress/theme/components/PipeWindow.vue',
            'tests/pipe-window.test.mjs',
            'tests/speech-generation.test.mjs',
            'docs/.vitepress/theme/data/voice-trials.data.js',
            'docs/.vitepress/theme/components/VoiceTrialLookup.vue',
            'tests/voice-trials.test.mjs',
            'docs/.vitepress/theme/components/SpeechGenerationLab.vue',
            'docs/.vitepress/theme/components/KokoroPlayback.vue',
            'docs/.vitepress/theme/utils/speech-generation.mjs',
            'docs/.vitepress/theme/utils/speech-clock.mjs',
            'docs/.vitepress/theme/utils/lab-downloads.mjs',
            'docs/.vitepress/theme/data/speech-generation-examples.json',
            'research/first-edition-review/part16-voice-record/trials.json',
            'research/first-edition-review/part16-voice-record/roundtrip.json',
            'research/first-edition-review/part16-voice-record/lesson.json',
            'research/first-edition-review/part16-voice-record/asr-preview.json',
            'research/first-edition-review/part16-playback-replay-20261230.py',
            'research/first-edition-review/part16-playback-replay-20261230.json',
            'research/first-edition-review/part16-playback-replay-20261230-pipe.json',
            'labs/106-speech-generation/training_pipe.py',
            'labs/106-speech-generation/training_probe.py',
            'labs/106-speech-generation/training-inputs-v1.json',
            'research/first-edition-review/part16j-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],780,12)
