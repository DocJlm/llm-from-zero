"""Exercise 1607 in isolation with the book renderer and pinned reader packages."""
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
        site.preview(Path(__file__).resolve(),[1607],{1607:'limit-comparison'},[
            'docs/.vitepress/theme/utils/generation-limits.mjs',
            'docs/.vitepress/theme/components/GenerationLimits.vue',
            'tests/generation-limits.test.mjs',
            'docs/.vitepress/theme/data/visual-output-ids.json',
            'docs/.vitepress/theme/components/VisualEvidenceLab.vue',
            'docs/.vitepress/theme/utils/visual-evidence.mjs',
            'docs/.vitepress/theme/data/visual-evidence-examples.json',
            'research/first-edition-review/part16-instruction-record/lesson-observations.json',
            'research/first-edition-review/part16-instruction-replay-20261230.py',
            'research/first-edition-review/part16-instruction-replay-20261230.json',
            'docs/public/labs/103-evidence/S01-base.png',
            'docs/public/labs/103-evidence/S01-change.png',
            'docs/public/labs/103-evidence/S01-side.png',
            'docs/public/labs/103-evidence/S01-witness.png',
            'docs/public/labs/103-evidence/S01-mask.png',
            'docs/public/labs/103-evidence/S01-mask-witness.png',
            'docs/public/labs/103-evidence/S01-bytes.png',
            'docs/public/labs/103-evidence/S02-base.png',
            'docs/public/labs/103-evidence/S02-change.png',
            'docs/public/labs/103-evidence/S02-side.png',
            'docs/public/labs/103-evidence/S02-witness.png',
            'docs/public/labs/103-evidence/S02-mask.png',
            'docs/public/labs/103-evidence/S02-mask-witness.png',
            'docs/public/labs/103-evidence/S03-base.png',
            'docs/public/labs/103-evidence/S03-change.png',
            'docs/public/labs/103-evidence/S03-side.png',
            'docs/public/labs/103-evidence/S03-mask.png',
            'docs/public/labs/103-evidence/S03-mask-witness.png',
            'docs/public/labs/103-evidence/S04-base.png',
            'docs/public/labs/103-evidence/S04-change.png',
            'docs/public/labs/103-evidence/S04-side.png',
            'docs/public/labs/103-evidence/S04-mask.png',
            'docs/public/labs/103-evidence/S04-mask-witness.png',
            'docs/public/labs/103-evidence/S05-base.png',
            'docs/public/labs/103-evidence/S05-change.png',
            'docs/public/labs/103-evidence/S05-side.png',
            'docs/public/labs/103-evidence/S05-witness.png',
            'docs/public/labs/103-evidence/S05-mask.png',
            'docs/public/labs/103-evidence/S05-mask-witness.png',
            'docs/public/labs/103-evidence/S06-A.png',
            'docs/public/labs/103-evidence/S06-B.png',
            'research/first-edition-review/part16g-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1456,4)
