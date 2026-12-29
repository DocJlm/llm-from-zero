"""Exercise 1605 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

from contextlib import contextmanager
original=site.http.serve

@contextmanager
def serve(work,folder):
    data=site.read(Path(__file__).with_name(Path(__file__).name.replace('-site.py','-labs.json')))
    for rel,expected in data['assets'].items():
        assert rel.startswith(('docs/public/labs/vision-budget-previews/','docs/public/images/resolution/')) and rel.endswith('.png')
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
        site.preview(Path(__file__).resolve(),[1605],{1605:'budget-observations'},[
            'docs/.vitepress/theme/utils/budget-observations.mjs',
            'docs/.vitepress/theme/components/VisionBudgetAnswers.vue',
            'tests/budget-observations.test.mjs',
            'docs/.vitepress/theme/components/ImageResolutionExplorer.vue',
            'docs/.vitepress/theme/data/resolution-examples.json',
            'research/first-edition-review/part16-connector-record/budget-answers.json',
            'docs/public/labs/vision-budget-previews/index.json',
            'research/first-edition-review/part16-connector-replay-20261230.py',
            'research/first-edition-review/part16-connector-replay-20261230.json',
            'research/first-edition-review/part16-resolution-replay-20261230.py',
            'research/first-edition-review/part16-resolution-replay-20261230.json',
            'docs/public/images/resolution/card-a.png',
            'docs/public/images/resolution/card-a-fixed-budget.png',
            'docs/public/images/resolution/card-a-dynamic-budget.png',
            'docs/public/images/resolution/card-a-local-tile.png',
            'docs/public/images/resolution/card-a-original-detail.png',
            'docs/public/images/resolution/card-a-fixed-budget-detail.png',
            'docs/public/images/resolution/card-a-dynamic-budget-detail.png',
            'docs/public/images/resolution/card-a-local-tile-detail.png',
            'docs/public/images/resolution/card-b.png',
            'docs/public/images/resolution/card-b-fixed-budget.png',
            'docs/public/images/resolution/card-b-dynamic-budget.png',
            'docs/public/images/resolution/card-b-local-tile.png',
            'docs/public/images/resolution/card-b-original-detail.png',
            'docs/public/images/resolution/card-b-fixed-budget-detail.png',
            'docs/public/images/resolution/card-b-dynamic-budget-detail.png',
            'docs/public/images/resolution/card-b-local-tile-detail.png',
            'docs/public/images/resolution/coord-a.png',
            'docs/public/images/resolution/coord-b.png',
            'docs/public/images/resolution/card-a-detail-43.png',
            'docs/public/images/resolution/card-a-detail-81.png',
            'docs/public/images/resolution/card-a-left-crop.png',
            'docs/public/images/resolution/P1.png',
            'docs/public/images/resolution/P2.png',
            'docs/public/labs/vision-budget-previews/200704/card-a-detail-43.png',
            'docs/public/labs/vision-budget-previews/200704/card-a-detail-81.png',
            'docs/public/labs/vision-budget-previews/200704/card-a-left-crop.png',
            'docs/public/labs/vision-budget-previews/200704/card-a.png',
            'docs/public/labs/vision-budget-previews/200704/card-b.png',
            'docs/public/labs/vision-budget-previews/401408/card-a-detail-43.png',
            'docs/public/labs/vision-budget-previews/401408/card-a-detail-81.png',
            'docs/public/labs/vision-budget-previews/401408/card-a-left-crop.png',
            'docs/public/labs/vision-budget-previews/401408/card-a.png',
            'docs/public/labs/vision-budget-previews/401408/card-b.png',
            'docs/public/labs/vision-budget-previews/50176/card-a-detail-43.png',
            'docs/public/labs/vision-budget-previews/50176/card-a-detail-81.png',
            'docs/public/labs/vision-budget-previews/50176/card-a-left-crop.png',
            'docs/public/labs/vision-budget-previews/50176/card-a.png',
            'docs/public/labs/vision-budget-previews/50176/card-b.png',
            'research/first-edition-review/part16e-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],856,8)
