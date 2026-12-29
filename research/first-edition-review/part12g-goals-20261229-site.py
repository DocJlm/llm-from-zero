"""Exercise 1207 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1207,'study tile-owner',[
        'docs/.vitepress/theme/utils/tile-owner.mjs',
        'docs/.vitepress/theme/components/TileOwner.vue',
        'tests/tile-owner.test.mjs',
        'docs/.vitepress/theme/components/FusionCuts.vue',
        'docs/public/notices/Triton-MIT.txt',
        'labs/69-kernel-tiles/fuse_chain.py',
        'labs/69-kernel-tiles/mechanisms.py',
        'research/first-edition-review/part12g-goals-20261229-labs.py',
        'research/first-edition-review/part12_bundle.py',
        'research/first-edition-review/part12-replay-67-70-20261229.py',
        'research/first-edition-review/part12-replay-67-70-20261229.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],260,4)
