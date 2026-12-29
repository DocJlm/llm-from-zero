"""Exercise 1606 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

from contextlib import contextmanager
original=site.http.serve

@contextmanager
def serve(work,folder):
    data=site.read(Path(__file__).with_name(Path(__file__).name.replace('-site.py','-labs.json')))
    for rel,expected in data['assets'].items():
        assert rel.startswith('docs/public/labs/') and rel.endswith('.png')
        p=folder/rel.removeprefix('docs/public/')
        assert p.resolve().is_relative_to(folder.resolve()) and not p.exists()
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes((site.ROOT/rel).read_bytes())
        assert site.digest(p)==expected
    with original(work,folder) as active:yield active


if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'serve',serve),patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1606],{1606:'instruction-window'},[
            'docs/.vitepress/theme/utils/window-loss.mjs',
            'docs/.vitepress/theme/components/InstructionEvidenceRun.vue',
            'tests/window-loss.test.mjs',
            'docs/.vitepress/theme/components/MultimodalInstructionLab.vue',
            'docs/.vitepress/theme/data/instruction-examples.json',
            'research/first-edition-review/part16-instruction-record/lesson-observations.json',
            'research/first-edition-review/part16-instruction-replay-20261230.py',
            'research/first-edition-review/part16-instruction-replay-20261230.json',
            'docs/public/labs/102-instruction/G01-P1.png',
            'docs/public/labs/102-instruction/G03-P1-A.png',
            'docs/public/labs/102-instruction/G03-P1-B.png',
            'docs/public/labs/102-instruction/G03-CROP.png',
            'research/first-edition-review/part16f-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],644,4)
