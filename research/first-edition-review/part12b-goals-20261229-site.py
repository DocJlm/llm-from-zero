"""Use the local VitePress renderer with the verified training systems ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+12),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十二编')):
        site.preview(Path(__file__).resolve(),[1202],{1202:'storage-lab'},[
            'docs/.vitepress/theme/utils/storage-pair.mjs',
            'docs/.vitepress/theme/components/TrainingStorageLab.vue',
            'tests/storage-pair.test.mjs',
            'docs/.vitepress/theme/data/training-storage.json',
            'research/first-edition-review/part12b-goals-20261229-labs.py',
            'research/first-edition-review/part12-replay-66-20261229.py',
            'research/first-edition-review/part12-replay-66-20261229.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],48,4)
