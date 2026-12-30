"""Exercise 1611 in isolation with the book renderer and pinned reader packages."""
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
            assert rel.startswith('docs/public/labs/') and rel.endswith(('.json','.png','.mp4','.txt'))
            p=folder/rel.removeprefix('docs/public/')
            assert p.resolve().is_relative_to(folder.resolve()) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read('video-time-evidence/'+rel))
            assert site.digest(p)==expected
    with original(work,folder) as active:yield active


if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'serve',serve),patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1611],{1611:'video-frame-evidence'},[
            'docs/.vitepress/theme/utils/video-pairs.mjs',
            'docs/.vitepress/theme/components/VideoFrameEvidence.vue',
            'tests/video-pairs.test.mjs',
            'scripts/verify-video-export.mjs',
            'tests/video-time.test.mjs',
            'docs/.vitepress/theme/components/VideoTimeLab.vue',
            'docs/.vitepress/theme/utils/video-time.mjs',
            'docs/.vitepress/theme/data/video-time-examples.json',
            'research/first-edition-review/part16-time-replay-20261230.py',
            'research/first-edition-review/part16-time-replay-20261230.json',
            'research/first-edition-review/part16-video-record/lesson.json',
            'research/video-interaction-source-v1.json',
            'research/manifests/multimodal-video-qwen3vl-contract-v1.json',
            'scripts/build-video-time-examples.py',
            'research/first-edition-review/part16k-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1524,4)
