"""Exercise 1707 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1707],{1707:'pair-trace'},[
            'docs/.vitepress/theme/utils/small-lm-project.mjs',
            'docs/.vitepress/theme/components/SmallLmProjectLab.vue',
            'docs/.vitepress/theme/components/CpuPairTrace.vue',
            'labs/121-small-lm-project/prepare_v1.py',
            'labs/121-small-lm-project/run_cpu_pair.py',
            'labs/121-small-lm-project/verify_prepared_v1.py',
            'docs/.vitepress/theme/data/small-lm-project-examples.json',
            'docs/.vitepress/theme/data/cpu-pair.json',
            'tests/support/sparse-inputs.mjs',
            'research/first-edition-review/part17-small-model-20261230.json',
            'research/first-edition-review/part17-small-model-20261230.py',
            'research/first-edition-review/part17-pair-replay-20261230.json',
            'research/first-edition-review/part17-pair-replay-20261230.py',
            'tests/small-lm-project.test.mjs',
            'tests/cpu-pair.test.mjs',
            'research/first-edition-review/part17g-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1076,4)
