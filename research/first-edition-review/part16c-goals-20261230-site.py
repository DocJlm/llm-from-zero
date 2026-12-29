"""Exercise 1603 in isolation with the book renderer and pinned reader packages."""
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
        site.preview(Path(__file__).resolve(),[1603],{1603:'study reverse-retrieval'},[
            'docs/.vitepress/theme/utils/text-image-ranks.mjs',
            'docs/.vitepress/theme/components/TextImageRanks.vue',
            'tests/text-image-ranks.test.mjs',
            'docs/.vitepress/theme/components/ImageTextAlignment.vue',
            'docs/.vitepress/theme/components/VisionPairScores.vue',
            'docs/.vitepress/theme/data/alignment-examples.json',
            'research/first-edition-review/part16-vision-record/alignment.json',
            'research/first-edition-review/part16-vision-replay-20261230.py',
            'research/first-edition-review/part16-vision-replay-20261230.json',
            'docs/public/labs/99-image-text-alignment/red_circle_center.png',
            'docs/public/labs/99-image-text-alignment/red_square_center.png',
            'docs/public/labs/99-image-text-alignment/green_circle_center.png',
            'docs/public/labs/99-image-text-alignment/green_square_center.png',
            'docs/public/labs/99-image-text-alignment/blue_circle_center.png',
            'docs/public/labs/99-image-text-alignment/blue_square_center.png',
            'docs/public/labs/vision-input-previews/original/red_circle_center.png',
            'docs/public/labs/vision-input-previews/clip/red_circle_center.png',
            'docs/public/labs/vision-input-previews/siglip/red_circle_center.png',
            'docs/public/labs/vision-input-previews/original/red_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/clip/red_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/siglip/red_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/original/red_square_center.png',
            'docs/public/labs/vision-input-previews/clip/red_square_center.png',
            'docs/public/labs/vision-input-previews/siglip/red_square_center.png',
            'docs/public/labs/vision-input-previews/original/red_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/clip/red_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/siglip/red_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/original/green_circle_center.png',
            'docs/public/labs/vision-input-previews/clip/green_circle_center.png',
            'docs/public/labs/vision-input-previews/siglip/green_circle_center.png',
            'docs/public/labs/vision-input-previews/original/green_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/clip/green_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/siglip/green_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/original/green_square_center.png',
            'docs/public/labs/vision-input-previews/clip/green_square_center.png',
            'docs/public/labs/vision-input-previews/siglip/green_square_center.png',
            'docs/public/labs/vision-input-previews/original/green_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/clip/green_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/siglip/green_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/original/blue_circle_center.png',
            'docs/public/labs/vision-input-previews/clip/blue_circle_center.png',
            'docs/public/labs/vision-input-previews/siglip/blue_circle_center.png',
            'docs/public/labs/vision-input-previews/original/blue_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/clip/blue_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/siglip/blue_circle_left_landscape.png',
            'docs/public/labs/vision-input-previews/original/blue_square_center.png',
            'docs/public/labs/vision-input-previews/clip/blue_square_center.png',
            'docs/public/labs/vision-input-previews/siglip/blue_square_center.png',
            'docs/public/labs/vision-input-previews/original/blue_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/clip/blue_square_left_landscape.png',
            'docs/public/labs/vision-input-previews/siglip/blue_square_left_landscape.png',
            'research/first-edition-review/part16c-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],676,8)
