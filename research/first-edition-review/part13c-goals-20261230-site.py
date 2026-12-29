"""Exercise 1303 in isolation with the book renderer and actual downloads."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十三编')
    with patch.object(site.http,'PORT',site.http.PORT+13),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1303],{1303:'study cache-positions'},[
            'docs/.vitepress/theme/utils/cache-positions.mjs',
            'docs/.vitepress/theme/components/CachePositions.vue',
            'tests/cache-positions.test.mjs',
            'research/first-edition-review/part13_attention.py',
            'research/first-edition-review/part13-generation-cpu-20261230.py',
            'research/first-edition-review/part13-cache-layers-20261230.py',
            'research/first-edition-review/part13-cache-layers-20261230.json',
            'research/reading/smollm-switches-20261227-trial.py',
            'research/reading/smollm-switches-20261227-trial.json',
            'research/reading/smollm-switches-20261227-inputs.py',
            'research/reading/inference-kv-cache-source-manifest.json',
            'research/first-edition-review/part13c-goals-20261230-labs.py',
            'research/first-edition-review/part13-reader-replay-20261230.py',
            'research/first-edition-review/part13-reader-replay-20261230.json',
            'research/first-edition-review/part13-bundle.json',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],116,4)
