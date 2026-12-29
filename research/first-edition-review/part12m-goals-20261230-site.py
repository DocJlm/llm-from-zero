"""Exercise 1213 with the book renderer and the actual experiment download."""
from pathlib import Path
from unittest.mock import patch
import part12_preview as pipeline


def preview(*args):
    config=pipeline.FIGURES.replace('__FIGURES__','["labs/pipeline-schedules-reference-v1.html"]')
    config+=pipeline.site.CONFIG.replace('vite:{','vite:{plugins:[stageFigures],')
    with patch.object(pipeline.site,'CONFIG',config):
        pipeline.preview(*args)

if __name__=='__main__':
    preview(Path(__file__).resolve(),1213,'study pipeline-live',[
        'docs/.vitepress/theme/utils/pipeline-live.mjs',
        'docs/.vitepress/theme/components/PipelineLive.vue',
        'tests/pipeline-live.test.mjs',
        'docs/.vitepress/theme/data/pipeline-live.json',
        'docs/public/labs/pipeline-schedules-reference-v1.html',
        'research/first-edition-review/part12m-goals-20261230-labs.py',
        'research/first-edition-review/part12_parallel.py',
        'research/first-edition-review/part12-parallel-replay-20261230.py',
        'research/first-edition-review/part12-parallel-replay-20261230-75.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],748,4)
